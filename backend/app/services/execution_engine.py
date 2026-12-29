"""Deterministic Rule-Based Workflow Execution Engine (Phase 3 & 4).

Executes workflows synchronously behind a clean RunnerAdapter seam so an async
Redis + RQ worker can be plugged in later for Docker/VPS deployments without
changing API routes or business logic.
"""

from __future__ import annotations

import re
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Protocol

from app.schemas.automation import BusinessInfoSchema, PersonalitySchema

_STOP_WORDS: frozenset[str] = frozenset(
    {
        "the",
        "and",
        "for",
        "with",
        "that",
        "this",
        "what",
        "are",
        "your",
        "you",
        "can",
        "how",
        "please",
        "have",
        "from",
        "about",
        "want",
        "need",
        "tell",
        "give",
        "will",
        "our",
        "does",
        "when",
        "where",
        "which",
        "into",
        "hello",
        "hey",
        "ki",
        "er",
        "ami",
        "apnar",
        "ache",
    }
)

_COMPLAINT_WORDS = (
    "complaint",
    "refund",
    "broken",
    "damaged",
    "angry",
    "worst",
    "scam",
    "fraud",
    "terrible",
    "bad service",
    "late delivery",
    "wrong item",
    "অভিযোগ",
    "রিফান্ড",
    "নষ্ট",
    "খারাপ",
    "দেরি",
    "ফেরত",
)
_HUMAN_WORDS = (
    "human",
    "agent",
    "person",
    "manager",
    "staff",
    "support team",
    "call me",
    "representative",
    "মানুষ",
    "কথা বলতে",
    "টিম",
    "ম্যানেজার",
)
_ORDER_STATUS_WORDS = (
    "order status",
    "track",
    "where is my order",
    "tracking",
    "shipped",
    "my order",
    "অর্ডার স্ট্যাটাস",
    "অর্ডার কোথায়",
    "ট্র্যাক",
)
_ORDER_WORDS = (
    "order",
    "buy",
    "purchase",
    "book",
    "want to order",
    "i need",
    "send me",
    "অর্ডার",
    "কিনতে",
    "নিতে চাই",
    "বুক",
)
_LEAD_WORDS = (
    "quote",
    "call back",
    "callback",
    "contact me",
    "interested",
    "demo",
    "consultation",
    "appointment",
    "book a call",
    "যোগাযোগ",
    "কল",
    "অ্যাপয়েন্টমেন্ট",
)
_GREETING_WORDS = (
    "hi",
    "hello",
    "hey",
    "assalamu",
    "salam",
    "good morning",
    "good afternoon",
    "good evening",
    "হাই",
    "হ্যালো",
    "সালাম",
)
_PRICING_WORDS = (
    "price",
    "cost",
    "rate",
    "fee",
    "charge",
    "how much",
    "bdt",
    "tk",
    "taka",
    "দাম",
    "কত",
    "চার্জ",
    "টাকা",
)
_CANCEL_WORDS = ("cancel", "stop", "nevermind", "never mind", "বাতিল", "থামো")

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?:\+?\d[\d\s\-()]{6,16}\d)")
_QTY_RE = re.compile(r"\b(\d{1,3})\s*(?:x|pcs?|pieces?|lb|kg|box|item|টা|টি|পিস)?\b", re.I)
_BN_SCRIPT_RE = re.compile(r"[\u0980-\u09FF]")
_INVALID_GIBBERISH_RE = re.compile(r"^[^a-zA-Z0-9\u0980-\u09FF]+$")


@dataclass
class StepTrace:
    node_id: str
    node_type: str
    attempt: int
    status: str  # ok | retry | failed | skipped
    plain_explanation: str
    input_summary: dict[str, Any] = field(default_factory=dict)
    output_summary: dict[str, Any] = field(default_factory=dict)
    duration_ms: int = 0


@dataclass
class ExecutionResult:
    status: str  # completed | escalated | failed | timed_out
    reply: str
    matched_intent: str
    knowledge_hit: bool
    what_happened: str
    why_it_happened: str
    what_happens_next: str
    missing_configuration: list[str]
    conversation_state: dict[str, Any]
    step_logs: list[StepTrace]
    step_count: int
    error_summary: str | None = None
    lead_capture: dict[str, Any] | None = None
    order_capture: dict[str, Any] | None = None


@dataclass
class ExecutionContext:
    workflow: dict[str, Any]
    business_info: BusinessInfoSchema
    personality: PersonalitySchema
    message: str
    channel: str
    trigger_type: str
    customer_name: str = "Guest visitor"
    customer_type: str = "new"
    conversation_state: dict[str, Any] = field(default_factory=dict)
    is_simulation: bool = False
    order_code_lookup: str | None = None
    order_status_lookup: Callable[[str], str | None] | None = None
    node_override: Callable[[dict[str, Any], int], dict[str, Any] | None] | None = None
    now_utc: datetime | None = None


class RunnerAdapter(Protocol):
    def execute(self, ctx: ExecutionContext) -> ExecutionResult: ...


def _is_bangla_preferred(text: str, personality: PersonalitySchema) -> bool:
    if personality.language == "bn":
        return True
    if personality.language == "both" and _BN_SCRIPT_RE.search(text):
        return True
    return False


def _tokenize(text: str) -> set[str]:
    lowered = text.lower()
    raw = re.findall(r"[a-z0-9\u0980-\u09FF]+", lowered)
    return {t for t in raw if (len(t) >= 2 or _BN_SCRIPT_RE.search(t)) and t not in _STOP_WORDS}


def detect_intent(message: str, state: dict[str, Any]) -> str:
    cleaned = message.strip().lower()
    if not cleaned or _INVALID_GIBBERISH_RE.match(cleaned):
        return "invalid_input"
    if any(w in cleaned for w in _CANCEL_WORDS) and state.get("collecting"):
        return "cancel"
    if any(w in cleaned for w in _COMPLAINT_WORDS):
        return "complaint"
    if any(w in cleaned for w in _HUMAN_WORDS):
        return "human_request"
    if any(w in cleaned for w in _ORDER_STATUS_WORDS):
        return "order_status"
    if state.get("collecting") == "order":
        return "order"
    if state.get("collecting") == "lead":
        return "lead"
    if any(w in cleaned for w in _ORDER_WORDS):
        return "order"
    if any(w in cleaned for w in _LEAD_WORDS):
        return "lead"
    if any(w in cleaned for w in _PRICING_WORDS):
        return "pricing"
    if len(cleaned) <= 28 and any(cleaned.startswith(g) or cleaned == g for g in _GREETING_WORDS):
        return "greeting"
    return "faq"


def _build_knowledge_chunks(info: BusinessInfoSchema) -> list[tuple[str, str]]:
    chunks: list[tuple[str, str]] = []
    if info.faqs.strip():
        # Split FAQ lines pairing Q:/A: when present
        lines = [line.strip() for line in info.faqs.splitlines() if line.strip()]
        chunks.extend(("FAQs", line) for line in lines)
    if info.pricing.strip():
        chunks.append(("Pricing", info.pricing.strip()))
    if info.products_services.strip():
        chunks.append(("Products & Services", info.products_services.strip()))
    if info.policies.strip():
        chunks.append(("Policies", info.policies.strip()))
    if info.contact_info.strip():
        chunks.append(("Contact Info", info.contact_info.strip()))
    if info.business_description.strip():
        chunks.append(("About", info.business_description.strip()))
    return chunks


def search_business_knowledge(
    query: str,
    info: BusinessInfoSchema,
    min_confidence: float = 0.25,
) -> tuple[bool, str, float, str]:
    """Keyword/token overlap search over business_info (zero AI, never fabricates facts)."""
    chunks = _build_knowledge_chunks(info)
    if not chunks:
        return False, "", 0.0, ""

    q_lower = query.lower()
    raw_tokens = _tokenize(query)
    if not raw_tokens:
        return False, "", 0.0, ""

    synonym_tokens: set[str] = set()
    # Gentle bilingual synonym mapping (does not let one word hijack unrelated questions)
    if any(k in q_lower for k in ("hour", "open", "close", "time", "সময়", "খোলা")):
        synonym_tokens.update({"hour", "hours", "open", "opening", "time", "daily", "am", "pm"})
    if any(k in q_lower for k in ("price", "cost", "how much", "rate", "দাম", "কত")):
        synonym_tokens.update({"price", "pricing", "bdt", "tk", "rate", "fee", "cost"})
    if any(k in q_lower for k in ("return", "refund", "policy", "পলিসি", "রিফান্ড")):
        synonym_tokens.update({"return", "refund", "policy", "policies", "cancel"})
    if any(k in q_lower for k in ("phone", "contact", "email", "address", "location", "ঠিকানা")):
        synonym_tokens.update({"phone", "whatsapp", "email", "address", "contact"})

    is_bn_query = bool(_BN_SCRIPT_RE.search(query))
    best_score = 0.0
    best_section = ""
    best_text = ""

    for section, text in chunks:
        t_tokens = _tokenize(text)
        t_lower = text.lower()
        if not t_tokens:
            continue
        raw_overlap = len(raw_tokens & t_tokens)
        syn_overlap = len(synonym_tokens & t_tokens)
        raw_ratio = raw_overlap / max(1, len(raw_tokens))

        # Avoid matching long unrelated questions on just one generic word (e.g. "delivery")
        if not is_bn_query and raw_overlap == 0 and syn_overlap == 0:
            continue
        if not is_bn_query and len(raw_tokens) >= 3 and raw_ratio < 0.45 and syn_overlap < 2:
            continue

        score = raw_ratio * 0.8 + min(1.0, syn_overlap / 1.5) * 0.45
        if section == "Pricing" and any(w in q_lower for w in _PRICING_WORDS):
            score += 0.35 if (raw_overlap >= 1 or is_bn_query) else 0.0
        if section == "FAQs" and (
            ("a:" in t_lower and (raw_overlap >= 1 or syn_overlap >= 2))
            or (syn_overlap >= 1 and len(raw_tokens) <= 2)
        ):
            score += 0.25
        if section == "Contact Info" and any(
            k in q_lower for k in ("phone", "contact", "email", "address", "where", "ঠিকানা")
        ):
            score += 0.3
        if score > best_score:
            best_score = score
            best_section = section
            best_text = text

    if best_score < max(min_confidence, 0.35) or not best_text:
        return False, "", round(min(best_score, 1.0), 2), ""

    # Clean leading Q: ... A: ... formatting for natural replies
    if " A:" in best_text or " a:" in best_text:
        parts = re.split(r"\b[Aa]:\s*", best_text, maxsplit=1)
        if len(parts) == 2 and parts[1].strip():
            best_text = parts[1].strip()

    return True, best_text, round(min(best_score, 1.0), 2), best_section


def _extract_contact_details(message: str) -> dict[str, str]:
    extracted: dict[str, str] = {}
    email_match = _EMAIL_RE.search(message)
    if email_match:
        extracted["email"] = email_match.group(0).strip()
    phone_match = _PHONE_RE.search(message)
    if phone_match:
        digits = re.sub(r"\D", "", phone_match.group(0))
        if 7 <= len(digits) <= 15:
            extracted["phone"] = phone_match.group(0).strip()
    name_match = re.search(
        r"(?:my name is|i am|name[:\s]+)\s*([A-Za-z\u0980-\u09FF][A-Za-z\u0980-\u09FF\s'.-]{1,40})",
        message,
        re.I,
    )
    if name_match:
        extracted["name"] = " ".join(name_match.group(1).strip().split()[:3])
    qty_match = _QTY_RE.search(message)
    if qty_match:
        extracted["quantity"] = qty_match.group(1)
    return extracted


def _apply_tone(
    core_text: str,
    personality: PersonalitySchema,
    *,
    is_bn: bool,
    business_name: str,
) -> str:
    biz = business_name.strip() or ("আমাদের ব্যবসা" if is_bn else "our team")
    if personality.response_length == "short":
        return core_text

    if is_bn:
        prefix = {
            "friendly": "হ্যালো! ",
            "professional": "নমস্কার / আসসালামু আলাইকুম। ",
            "helpful": "অবশ্যই সাহায্য করছি—",
            "casual": "হাই! ",
        }[personality.tone]
        suffix = (
            f" আর কিছু জানতে চাইলে {biz}-এ মেসেজ করুন।"
            if personality.response_length == "detailed"
            else ""
        )
    else:
        prefix = {
            "friendly": "Hi there! ",
            "professional": "Thank you for reaching out. ",
            "helpful": "Happy to help with that — ",
            "casual": "Hey! ",
        }[personality.tone]
        suffix = (
            f" Feel free to ask if you need anything else from {biz}."
            if personality.response_length == "detailed"
            else ""
        )
    return f"{prefix}{core_text}{suffix}"


def _pick_edge(
    edges_by_source: dict[str, list[dict[str, Any]]],
    node_id: str,
    *,
    branch: str | None = None,
) -> str | None:
    outgoing = edges_by_source.get(node_id, [])
    if not outgoing:
        return None
    if branch is not None:
        for edge in outgoing:
            if edge.get("branch") == branch:
                return str(edge["target"])
    # Prefer unlabeled default edge
    for edge in outgoing:
        if not edge.get("branch"):
            return str(edge["target"])
    return None


def _is_within_business_hours(config: dict[str, Any], now_utc: datetime) -> bool:
    start_hour = int(config.get("start_hour", 9))
    end_hour = int(config.get("end_hour", 21))
    current_hour = now_utc.hour
    return start_hour <= current_hour < end_hour


class SyncRuleRunner:
    """Synchronous deterministic Rule Mode DAG runner."""

    def execute(self, ctx: ExecutionContext) -> ExecutionResult:
        workflow = ctx.workflow
        guards = workflow.get("guards") or {}
        max_steps = min(max(int(guards.get("max_steps", 20)), 1), 100)
        max_duration = min(max(int(guards.get("max_duration_seconds", 30)), 5), 300)
        on_error_node_id = str(guards.get("on_error_node_id") or "")

        nodes_by_id: dict[str, dict[str, Any]] = {
            str(n["id"]): n for n in workflow.get("nodes", [])
        }
        edges_by_source: dict[str, list[dict[str, Any]]] = {}
        for edge in workflow.get("edges", []):
            src = str(edge.get("source"))
            edges_by_source.setdefault(src, []).append(edge)

        entry_id = str(workflow.get("entry_node_id") or "")
        if entry_id not in nodes_by_id:
            return ExecutionResult(
                status="failed",
                reply="This workflow is missing a valid starting trigger.",
                matched_intent="unknown",
                knowledge_hit=False,
                what_happened="Execution could not start.",
                why_it_happened="The workflow entry trigger step does not exist.",
                what_happens_next="Fix the workflow structure and test again.",
                missing_configuration=["Missing valid entry trigger node."],
                conversation_state=dict(ctx.conversation_state),
                step_logs=[],
                step_count=0,
                error_summary="Missing entry_node_id",
            )

        state: dict[str, Any] = {
            "collecting": ctx.conversation_state.get("collecting"),
            "awaiting_field": ctx.conversation_state.get("awaiting_field"),
            "collected_fields": dict(ctx.conversation_state.get("collected_fields") or {}),
            "turn_count": int(ctx.conversation_state.get("turn_count", 0)) + 1,
        }
        is_bn = _is_bangla_preferred(ctx.message, ctx.personality)
        intent = detect_intent(ctx.message, state)
        extracted = _extract_contact_details(ctx.message)
        if extracted:
            state["collected_fields"].update(extracted)
        awaiting = state.get("awaiting_field")
        if (
            awaiting
            and awaiting not in state["collected_fields"]
            and intent not in {"cancel", "complaint", "human_request", "invalid_input"}
        ):
            raw_reply = ctx.message.strip()
            if awaiting == "name" and 2 <= len(raw_reply) <= 60 and not _EMAIL_RE.search(raw_reply):
                state["collected_fields"]["name"] = raw_reply
            elif awaiting == "item" and 2 <= len(raw_reply) <= 100:
                state["collected_fields"]["item"] = raw_reply
            elif awaiting == "phone" and (extracted.get("phone") or extracted.get("email")):
                state["collected_fields"]["phone"] = (
                    extracted.get("phone") or extracted.get("email")
                )
        state["awaiting_field"] = None
        if (
            intent == "order"
            and "item" not in state["collected_fields"]
            and ctx.business_info.products_services.strip()
        ):
            for part in re.split(r"[,;\n]+", ctx.business_info.products_services):
                token = part.strip()
                if token and any(w in ctx.message.lower() for w in _tokenize(token)):
                    state["collected_fields"]["item"] = token[:80]
                    break

        missing_config: list[str] = []
        if not ctx.business_info.business_name.strip():
            missing_config.append("Add your business name in Step 3.")
        if not (
            ctx.business_info.faqs.strip()
            or ctx.business_info.products_services.strip()
            or ctx.business_info.pricing.strip()
            or ctx.business_info.business_description.strip()
        ):
            missing_config.append("Add FAQs, products, or pricing in Step 3 for better answers.")

        traces: list[StepTrace] = []
        started = time.monotonic()
        current_id: str | None = entry_id
        steps_executed = 0

        knowledge_hit = False
        knowledge_answer = ""
        reply = ""
        status = "completed"
        why_parts: list[str] = []
        next_step_note = "Ready for the next customer message."
        lead_capture: dict[str, Any] | None = None
        order_capture: dict[str, Any] | None = None
        error_summary: str | None = None
        escalated = False
        error_redirect_used = False

        now_utc = ctx.now_utc or datetime.now(UTC)

        while current_id is not None:
            elapsed = time.monotonic() - started
            if steps_executed >= max_steps:
                status = "timed_out"
                error_summary = f"Stopped safely after reaching max_steps ({max_steps})."
                traces.append(
                    StepTrace(
                        node_id=current_id,
                        node_type="guard.max_steps",
                        attempt=1,
                        status="failed",
                        plain_explanation=error_summary,
                    )
                )
                why_parts.append("Safety loop guard stopped execution at max_steps.")
                break

            if elapsed >= max_duration:
                status = "timed_out"
                error_summary = (
                    f"Stopped safely after reaching max_duration_seconds ({max_duration}s)."
                )
                traces.append(
                    StepTrace(
                        node_id=current_id,
                        node_type="guard.timeout",
                        attempt=1,
                        status="failed",
                        plain_explanation=error_summary,
                    )
                )
                why_parts.append("Execution timed out safely.")
                break

            node = nodes_by_id.get(current_id)
            if node is None:
                status = "failed"
                error_summary = f"Missing step '{current_id}'."
                break

            node_type = str(node.get("type", ""))
            node_cfg = dict(node.get("config") or {})
            retry_cfg = dict(node.get("retry") or {})
            max_retries = min(max(int(retry_cfg.get("max_retries", 0)), 0), 5)
            backoff_s = min(max(float(retry_cfg.get("backoff_seconds", 0)), 0.0), 0.05)

            steps_executed += 1
            next_id: str | None = None
            attempt = 0

            while attempt <= max_retries:
                attempt += 1
                step_t0 = time.monotonic()
                try:
                    if ctx.node_override is not None:
                        override = ctx.node_override(node, attempt)
                        if override is not None:
                            if override.get("raise"):
                                raise RuntimeError(str(override["raise"]))
                            if override.get("sleep_seconds"):
                                time.sleep(float(override["sleep_seconds"]))

                    dur_ms = max(0, int((time.monotonic() - step_t0) * 1000))

                    # --- TRIGGERS ---
                    if node_type.startswith("trigger."):
                        traces.append(
                            StepTrace(
                                node_id=current_id,
                                node_type=node_type,
                                attempt=attempt,
                                status="ok",
                                plain_explanation=(
                                    f"Received message on {ctx.channel} "
                                    f"(detected topic: {intent.replace('_', ' ')})."
                                ),
                                input_summary={
                                    "channel": ctx.channel,
                                    "message": ctx.message[:180],
                                },
                                output_summary={"intent": intent},
                                duration_ms=dur_ms,
                            )
                        )
                        if intent == "cancel":
                            state["collecting"] = None
                            state["collected_fields"] = {}
                            reply = (
                                "ঠিক আছে, প্রক্রিয়াটি বাতিল করা হয়েছে। আর কীভাবে সাহায্য করতে পারি?"
                                if is_bn
                                else (
                                    "No problem—I have cancelled that request. "
                                    "How else can I help?"
                                )
                            )
                            why_parts.append("Customer asked to cancel the active request.")
                            next_id = None
                        elif (
                            intent in {"complaint", "human_request"}
                            and on_error_node_id in nodes_by_id
                        ):
                            why_parts.append(
                                "Customer shared a complaint or asked for a human teammate."
                                if intent == "complaint"
                                else "Customer asked to speak with a human team member."
                            )
                            next_id = on_error_node_id
                        elif intent == "invalid_input":
                            reply = (
                                "দুঃখিত, বার্তাটি বুঝতে পারিনি। অনুগ্রহ করে প্রশ্ন বা প্রোডাক্টের নাম লিখুন।"
                                if is_bn
                                else (
                                    "Sorry, I didn't catch that. Could you type your question "
                                    "or tell me which product/service you need?"
                                )
                            )
                            why_parts.append("Input looked blank or contained only symbols.")
                            next_step_note = "Waiting for a clear question from the customer."
                            next_id = None
                        else:
                            next_id = _pick_edge(edges_by_source, current_id)

                    # --- CONDITIONS ---
                    elif node_type == "condition.contains_keyword":
                        kws = [str(k).lower() for k in node_cfg.get("keywords", [])]
                        mode = str(node_cfg.get("match_mode", "any"))
                        msg_l = ctx.message.lower()
                        matched = (
                            all(k in msg_l for k in kws)
                            if mode == "all" and kws
                            else any(k in msg_l for k in kws)
                        )
                        branch = "true" if matched else "false"
                        traces.append(
                            StepTrace(
                                node_id=current_id,
                                node_type=node_type,
                                attempt=attempt,
                                status="ok",
                                plain_explanation=(
                                    f"Keyword check returned {branch.upper()} "
                                    f"for {', '.join(kws[:5]) or 'configured keywords'}."
                                ),
                                output_summary={"matched": matched, "branch": branch},
                                duration_ms=dur_ms,
                            )
                        )
                        why_parts.append(f"Keyword check chose the '{branch}' path.")
                        next_id = _pick_edge(edges_by_source, current_id, branch=branch)

                    elif node_type == "condition.customer_intent":
                        branch = intent
                        traces.append(
                            StepTrace(
                                node_id=current_id,
                                node_type=node_type,
                                attempt=attempt,
                                status="ok",
                                plain_explanation=f"Classified customer intent as '{intent}'.",
                                output_summary={"intent": intent},
                                duration_ms=dur_ms,
                            )
                        )
                        why_parts.append(f"Intent rule matched '{intent}'.")
                        next_id = _pick_edge(edges_by_source, current_id, branch=branch)

                    elif node_type == "condition.business_hours":
                        is_open = _is_within_business_hours(node_cfg, now_utc)
                        branch = "true" if is_open else "false"
                        traces.append(
                            StepTrace(
                                node_id=current_id,
                                node_type=node_type,
                                attempt=attempt,
                                status="ok",
                                plain_explanation=(
                                    "Business appears open right now."
                                    if is_open
                                    else "Outside configured business hours."
                                ),
                                output_summary={"is_open": is_open},
                                duration_ms=dur_ms,
                            )
                        )
                        next_id = _pick_edge(edges_by_source, current_id, branch=branch)

                    elif node_type == "condition.customer_type":
                        branch = ctx.customer_type
                        traces.append(
                            StepTrace(
                                node_id=current_id,
                                node_type=node_type,
                                attempt=attempt,
                                status="ok",
                                plain_explanation=f"Customer type is '{branch}'.",
                                output_summary={"customer_type": branch},
                                duration_ms=dur_ms,
                            )
                        )
                        next_id = _pick_edge(edges_by_source, current_id, branch=branch)

                    elif node_type == "condition.order_status":
                        found_status = None
                        if ctx.order_code_lookup and ctx.order_status_lookup:
                            found_status = ctx.order_status_lookup(ctx.order_code_lookup)
                        branch = found_status or "not_found"
                        traces.append(
                            StepTrace(
                                node_id=current_id,
                                node_type=node_type,
                                attempt=attempt,
                                status="ok",
                                plain_explanation=(
                                    f"Order lookup status: {branch}."
                                    if found_status
                                    else "No matching order code was supplied."
                                ),
                                output_summary={"order_status": branch},
                                duration_ms=dur_ms,
                            )
                        )
                        if found_status:
                            reply = (
                                f"আপনার অর্ডার ({ctx.order_code_lookup})-এর "
                                f"বর্তমান অবস্থা: {found_status}."
                                if is_bn
                                else (
                                    f"Your order {ctx.order_code_lookup} is currently "
                                    f"**{found_status}**."
                                )
                            )
                            why_parts.append(f"Found order {ctx.order_code_lookup} in workspace.")
                        next_id = _pick_edge(edges_by_source, current_id, branch=branch)

                    elif node_type == "condition.conversation_state":
                        active_state = str(state.get("collecting") or "idle")
                        traces.append(
                            StepTrace(
                                node_id=current_id,
                                node_type=node_type,
                                attempt=attempt,
                                status="ok",
                                plain_explanation=f"Current conversation step is '{active_state}'.",
                                output_summary={"collecting": active_state},
                                duration_ms=dur_ms,
                            )
                        )
                        next_id = _pick_edge(edges_by_source, current_id, branch=active_state)

                    # --- ACTIONS ---
                    elif node_type == "action.search_knowledge":
                        min_conf = float(node_cfg.get("min_confidence", 0.25))
                        # Scale down strict schema defaults (0.4) slightly for short keyword queries
                        effective_conf = min(min_conf, 0.25)
                        hit, answer, score, section = search_business_knowledge(
                            ctx.message, ctx.business_info, min_confidence=effective_conf
                        )
                        knowledge_hit = hit
                        knowledge_answer = answer
                        traces.append(
                            StepTrace(
                                node_id=current_id,
                                node_type=node_type,
                                attempt=attempt,
                                status="ok",
                                plain_explanation=(
                                    f"Found a relevant answer in {section} "
                                    f"(match {int(score * 100)}%)."
                                    if hit
                                    else (
                                        "No confident match found in your saved FAQs "
                                        "or business info."
                                    )
                                ),
                                output_summary={
                                    "found": hit,
                                    "section": section or None,
                                    "confidence": score,
                                },
                                duration_ms=dur_ms,
                            )
                        )
                        if hit:
                            why_parts.append(f"Matched your saved {section} information.")
                        next_id = _pick_edge(
                            edges_by_source,
                            current_id,
                            branch="found" if hit else "not_found",
                        )

                    elif node_type == "action.collect_info":
                        should_collect = intent in {"order", "lead"} or bool(
                            state.get("collecting")
                        )
                        if not should_collect:
                            traces.append(
                                StepTrace(
                                    node_id=current_id,
                                    node_type=node_type,
                                    attempt=attempt,
                                    status="skipped",
                                    plain_explanation=(
                                        "Skipped detail collection because this message is not "
                                        "an order or lead request."
                                    ),
                                    duration_ms=dur_ms,
                                )
                            )
                            next_id = _pick_edge(edges_by_source, current_id)
                        else:
                            state["collecting"] = "order" if intent == "order" else "lead"
                            raw_fields = node_cfg.get("fields") or [
                                {
                                    "key": "name",
                                    "prompt": "May I have your name?",
                                    "required": True,
                                },
                                {
                                    "key": "phone",
                                    "prompt": "What phone number works best?",
                                    "required": True,
                                },
                            ]
                            missing_field: dict[str, Any] | None = None
                            for field_def in raw_fields:
                                fkey = str(field_def.get("key", ""))
                                if not field_def.get("required", True):
                                    continue
                                if not state["collected_fields"].get(fkey):
                                    missing_field = field_def
                                    break
                            if missing_field is not None:
                                fkey = str(missing_field.get("key"))
                                default_prompt_bn = {
                                    "item": "আপনি কোন প্রোডাক্ট বা সার্ভিসটি নিতে চান?",
                                    "quantity": "কতটি নিতে চান?",
                                    "name": "অনুগ্রহ করে আপনার নামটি বলবেন?",
                                    "phone": "কোন ফোন নম্বর বা ইমেইলে আপনার সাথে যোগাযোগ করব?",
                                }.get(fkey, "আরও একটু তথ্য দিতে পারবেন?")
                                reply = _apply_tone(
                                    default_prompt_bn
                                    if is_bn
                                    else str(
                                        missing_field.get("prompt")
                                        or f"Could you share your {fkey}?"
                                    ),
                                    ctx.personality,
                                    is_bn=is_bn,
                                    business_name=ctx.business_info.business_name,
                                )
                                state["awaiting_field"] = fkey
                                next_step_note = f"Waiting for customer to share: {fkey}."
                                why_parts.append(
                                    f"Started {state['collecting']} flow and asked for '{fkey}'."
                                )
                                traces.append(
                                    StepTrace(
                                        node_id=current_id,
                                        node_type=node_type,
                                        attempt=attempt,
                                        status="ok",
                                        plain_explanation=f"Asked customer for missing '{fkey}'.",
                                        output_summary={
                                            "collecting": state["collecting"],
                                            "asking_for": fkey,
                                            "collected": list(state["collected_fields"].keys()),
                                        },
                                        duration_ms=dur_ms,
                                    )
                                )
                                next_id = None  # Pause waiting for next customer turn
                            else:
                                # All details gathered! Record lead capture too
                                lead_capture = {
                                    "full_name": str(
                                        state["collected_fields"].get("name") or ctx.customer_name
                                    ),
                                    "phone": state["collected_fields"].get("phone"),
                                    "email": state["collected_fields"].get("email"),
                                    "custom_fields": dict(state["collected_fields"]),
                                }
                                traces.append(
                                    StepTrace(
                                        node_id=current_id,
                                        node_type=node_type,
                                        attempt=attempt,
                                        status="ok",
                                        plain_explanation=(
                                            "Collected all required customer details."
                                        ),
                                        output_summary={
                                            "collected": state["collected_fields"],
                                        },
                                        duration_ms=dur_ms,
                                    )
                                )
                                next_id = _pick_edge(edges_by_source, current_id)

                    elif node_type == "action.create_order":
                        if intent != "order" and state.get("collecting") != "order":
                            traces.append(
                                StepTrace(
                                    node_id=current_id,
                                    node_type=node_type,
                                    attempt=attempt,
                                    status="skipped",
                                    plain_explanation=(
                                        "Skipped order creation because no order was requested."
                                    ),
                                    duration_ms=dur_ms,
                                )
                            )
                            next_id = _pick_edge(edges_by_source, current_id)
                        else:
                            fields = state["collected_fields"]
                            contact = fields.get("phone") or fields.get("email") or ""
                            item_name = str(fields.get("item") or "Requested item")
                            qty = int(fields.get("quantity") or 1)
                            if not contact:
                                reply = _apply_tone(
                                    "অর্ডার নিশ্চিত করতে আপনার ফোন নম্বর বা ইমেইল দিন।"
                                    if is_bn
                                    else (
                                        "Before I save this order, please share your phone "
                                        "number or email so our team can confirm it."
                                    ),
                                    ctx.personality,
                                    is_bn=is_bn,
                                    business_name=ctx.business_info.business_name,
                                )
                                state["collecting"] = "order"
                                next_step_note = "Waiting for customer phone or email."
                                traces.append(
                                    StepTrace(
                                        node_id=current_id,
                                        node_type=node_type,
                                        attempt=attempt,
                                        status="skipped",
                                        plain_explanation=(
                                            "Paused before saving order — missing contact info."
                                        ),
                                        duration_ms=dur_ms,
                                    )
                                )
                                next_id = None
                            else:
                                order_code = f"MF-{uuid.uuid4().hex[:6].upper()}"
                                order_capture = {
                                    "order_code": order_code,
                                    "customer_name": str(fields.get("name") or ctx.customer_name),
                                    "customer_contact": str(contact),
                                    "line_items": [{"item": item_name, "quantity": qty}],
                                    "total_amount": Decimal("0.00"),
                                    "currency": "BDT",
                                }
                                state["collecting"] = None
                                reply = _apply_tone(
                                    f"ধন্যবাদ! আপনার অর্ডার অনুরোধ ({order_code}) সংরক্ষণ করা হয়েছে "
                                    f"({item_name} × {qty})। আমাদের টিম দ্রুত নিশ্চিত করবে।"
                                    if is_bn
                                    else (
                                        f"Your order request ({order_code}) for "
                                        f"{item_name} × {qty} "
                                        "has been recorded! Our team will confirm the total and "
                                        "delivery shortly."
                                    ),
                                    ctx.personality,
                                    is_bn=is_bn,
                                    business_name=ctx.business_info.business_name,
                                )
                                if ctx.is_simulation:
                                    reply += (
                                        " [টেস্ট সিমুলেশন]"
                                        if is_bn
                                        else " [Test simulation — no real charge]"
                                    )
                                why_parts.append(
                                    f"All required order fields were ready; saved {order_code}."
                                )
                                next_step_note = "Order saved; team can follow up to confirm price."
                                traces.append(
                                    StepTrace(
                                        node_id=current_id,
                                        node_type=node_type,
                                        attempt=attempt,
                                        status="ok",
                                        plain_explanation=(
                                            f"Created order request {order_code}"
                                            + (" (simulated)." if ctx.is_simulation else ".")
                                        ),
                                        output_summary={"order_code": order_code},
                                        duration_ms=dur_ms,
                                    )
                                )
                                next_id = _pick_edge(edges_by_source, current_id)

                    elif node_type == "action.update_customer":
                        fields = state["collected_fields"]
                        if fields.get("phone") or fields.get("email"):
                            lead_capture = {
                                "full_name": str(fields.get("name") or ctx.customer_name),
                                "phone": fields.get("phone"),
                                "email": fields.get("email"),
                                "custom_fields": dict(fields),
                            }
                            traces.append(
                                StepTrace(
                                    node_id=current_id,
                                    node_type=node_type,
                                    attempt=attempt,
                                    status="ok",
                                    plain_explanation="Saved customer contact details as a lead.",
                                    duration_ms=dur_ms,
                                )
                            )
                        else:
                            traces.append(
                                StepTrace(
                                    node_id=current_id,
                                    node_type=node_type,
                                    attempt=attempt,
                                    status="skipped",
                                    plain_explanation="No contact details to update yet.",
                                    duration_ms=dur_ms,
                                )
                            )
                        next_id = _pick_edge(edges_by_source, current_id)

                    elif node_type == "action.wait":
                        wait_s = int(node_cfg.get("seconds", 0))
                        traces.append(
                            StepTrace(
                                node_id=current_id,
                                node_type=node_type,
                                attempt=attempt,
                                status="ok",
                                plain_explanation=(
                                    f"Recorded delay step ({wait_s}s; skipped sleeping in "
                                    "instant rule preview)."
                                ),
                                output_summary={"wait_seconds": wait_s},
                                duration_ms=dur_ms,
                            )
                        )
                        next_id = _pick_edge(edges_by_source, current_id)

                    elif node_type == "action.send_reply":
                        if not reply:
                            if knowledge_hit:
                                reply = _apply_tone(
                                    knowledge_answer,
                                    ctx.personality,
                                    is_bn=is_bn,
                                    business_name=ctx.business_info.business_name,
                                )
                                next_step_note = "Answered directly from your saved business info."
                            elif intent == "greeting":
                                biz = ctx.business_info.business_name.strip() or "our business"
                                greeting = (
                                    f"{biz}-এ স্বাগতম! প্রোডাক্ট, দাম বা অর্ডার নিয়ে কিছু জানতে চান?"
                                    if is_bn
                                    else (
                                        f"Welcome to {biz}! Ask me about our products, pricing, "
                                        "hours, or placing an order."
                                    )
                                )
                                reply = _apply_tone(
                                    greeting,
                                    ctx.personality,
                                    is_bn=is_bn,
                                    business_name=ctx.business_info.business_name,
                                )
                                why_parts.append("Recognized a friendly greeting.")
                                next_step_note = "Waiting for the customer's question."
                            elif intent == "order_status":
                                reply = (
                                    "আপনার অর্ডার কোডটি (যেমন MF-XXXXXX) লিখে পাঠালে স্ট্যাটাস চেক করব।"
                                    if is_bn
                                    else (
                                        "Please share your order code (for example MF-XXXXXX) "
                                        "and I will check its latest status."
                                    )
                                )
                                why_parts.append("Customer asked about order status without code.")
                            elif state.get("collecting") == "lead" and lead_capture:
                                state["collecting"] = None
                                reply = _apply_tone(
                                    "ধন্যবাদ! আপনার তথ্য সংরক্ষণ করা হয়েছে। আমাদের টিম শীঘ্রই যোগাযোগ করবে।"
                                    if is_bn
                                    else (
                                        "Thanks! I have saved your contact details and our team "
                                        "will reach out shortly."
                                    ),
                                    ctx.personality,
                                    is_bn=is_bn,
                                    business_name=ctx.business_info.business_name,
                                )
                                why_parts.append("All lead fields were collected and saved.")
                            else:
                                fallback_edge = _pick_edge(
                                    edges_by_source, current_id, branch="fallback"
                                )
                                if fallback_edge:
                                    why_parts.append(
                                        "No confident FAQ answer matched, so we routed to your "
                                        "team fallback instead of guessing."
                                    )
                                    traces.append(
                                        StepTrace(
                                            node_id=current_id,
                                            node_type=node_type,
                                            attempt=attempt,
                                            status="skipped",
                                            plain_explanation=(
                                                "Did not guess an unknown answer — routed to "
                                                "fallback escalation."
                                            ),
                                            duration_ms=dur_ms,
                                        )
                                    )
                                    next_id = fallback_edge
                                    break
                                reply = (
                                    "দুঃখিত, আমার কাছে এই প্রশ্নের নিশ্চিত উত্তর নেই। "
                                    "আমি টিমকে জানিয়ে দিচ্ছি।"
                                    if is_bn
                                    else (
                                        "I don't have a confirmed answer for that yet, so I'd "
                                        "rather not guess. Please reach out to our team directly."
                                    )
                                )
                                why_parts.append("No matching FAQ found in saved business info.")

                        traces.append(
                            StepTrace(
                                node_id=current_id,
                                node_type=node_type,
                                attempt=attempt,
                                status="ok",
                                plain_explanation=(
                                    f"Prepared {ctx.personality.tone}, "
                                    f"{ctx.personality.response_length} reply "
                                    f"({'Bangla' if is_bn else 'English'})."
                                ),
                                output_summary={"reply_preview": reply[:120]},
                                duration_ms=dur_ms,
                            )
                        )
                        next_id = _pick_edge(edges_by_source, current_id)
                        # Avoid double-triggering fallback edge after a valid reply
                        if next_id and any(
                            e.get("branch") == "fallback" and str(e.get("target")) == next_id
                            for e in edges_by_source.get(current_id, [])
                        ):
                            next_id = None

                    elif node_type in {"action.assign_human", "action.notify_owner"}:
                        escalated = True
                        status = "escalated"
                        msg = str(
                            node_cfg.get("message")
                            or (
                                "দুঃখিত, বিষয়টি আমাদের টিমের কাছে পাঠিয়ে দিচ্ছি যাতে সঠিক সমাধান পান।"
                                if is_bn
                                else (
                                    "I want to make sure you get accurate help — passing your "
                                    "message to our team now."
                                )
                            )
                        )
                        if intent == "complaint":
                            msg = (
                                "আপনার অসুবিধার জন্য আমরা আন্তরিকভাবে দুঃখিত। "
                                "আমি এখনই বিষয়টি আমাদের টিমকে জানাচ্ছি।"
                                if is_bn
                                else (
                                    "I am really sorry for the trouble! I am escalating your "
                                    "message to our team right away so a human can help you."
                                )
                            )
                        reply = msg
                        next_step_note = "Escalated — a human teammate should reply next."
                        traces.append(
                            StepTrace(
                                node_id=current_id,
                                node_type=node_type,
                                attempt=attempt,
                                status="ok",
                                plain_explanation=(
                                    "Flagged conversation for human follow-up / owner alert."
                                ),
                                output_summary={"escalated": True},
                                duration_ms=dur_ms,
                            )
                        )
                        next_id = None

                    elif node_type == "ai.generate_reply":
                        fb = str(node.get("fallback_node_id") or "")
                        traces.append(
                            StepTrace(
                                node_id=current_id,
                                node_type=node_type,
                                attempt=attempt,
                                status="skipped",
                                plain_explanation=(
                                    "Local AI (Ollama) is not connected yet (Phase 6), "
                                    "so switched safely to Rule Mode fallback."
                                ),
                                duration_ms=dur_ms,
                            )
                        )
                        why_parts.append("Used safe Rule Mode fallback instead of Local AI.")
                        next_id = fb if fb in nodes_by_id else None

                    elif node_type == "approval.human_confirm":
                        escalated = True
                        status = "escalated"
                        reply = (
                            "এই অনুরোধটি টিমের অনুমোদনের জন্য অপেক্ষায় আছে।"
                            if is_bn
                            else "This request is paused waiting for a team member's approval."
                        )
                        next_step_note = "Waiting for human approval."
                        traces.append(
                            StepTrace(
                                node_id=current_id,
                                node_type=node_type,
                                attempt=attempt,
                                status="ok",
                                plain_explanation="Paused for human approval before continuing.",
                                duration_ms=dur_ms,
                            )
                        )
                        next_id = None

                    else:
                        traces.append(
                            StepTrace(
                                node_id=current_id,
                                node_type=node_type,
                                attempt=attempt,
                                status="skipped",
                                plain_explanation=(
                                    f"Integration step '{node.get('label', node_type)}' requires "
                                    "a live channel connection (Phases 5, 7–8)."
                                ),
                                duration_ms=dur_ms,
                            )
                        )
                        next_id = _pick_edge(edges_by_source, current_id)

                    break  # Step succeeded (or skipped cleanly)

                except Exception as exc:  # noqa: BLE001
                    dur_ms = max(0, int((time.monotonic() - step_t0) * 1000))
                    if attempt <= max_retries:
                        traces.append(
                            StepTrace(
                                node_id=current_id,
                                node_type=node_type,
                                attempt=attempt,
                                status="retry",
                                plain_explanation=(
                                    f"Step hiccuped ({exc}); retrying "
                                    f"(attempt {attempt} of {max_retries + 1})."
                                ),
                                duration_ms=dur_ms,
                            )
                        )
                        if backoff_s > 0:
                            time.sleep(backoff_s)
                        continue
                    traces.append(
                        StepTrace(
                            node_id=current_id,
                            node_type=node_type,
                            attempt=attempt,
                            status="failed",
                            plain_explanation=f"Step failed after {attempt} attempt(s): {exc}",
                            duration_ms=dur_ms,
                        )
                    )
                    error_summary = str(exc)
                    if (
                        on_error_node_id
                        and on_error_node_id in nodes_by_id
                        and not error_redirect_used
                        and current_id != on_error_node_id
                    ):
                        error_redirect_used = True
                        why_parts.append(
                            "A step hit an error, so the safety fallback step took over."
                        )
                        next_id = on_error_node_id
                    else:
                        status = "failed"
                        next_id = None
                    break

            current_id = next_id

        if not reply:
            reply = (
                "আপনার বার্তাটি পেয়েছি।"
                if is_bn
                else "Thanks for your message—our workflow finished running."
            )

        what_happened = (
            f"Ran {steps_executed} workflow step(s) in Rule Mode "
            + ("and escalated to your team." if escalated else f"(status: {status}).")
        )
        why_it_happened = (
            " ".join(dict.fromkeys(why_parts))
            if why_parts
            else f"Processed '{intent.replace('_', ' ')}' message using your saved rules."
        )
        if error_summary and status == "failed":
            next_step_note = "Review the failed step log below and re-test."

        return ExecutionResult(
            status=status,
            reply=reply,
            matched_intent=intent,
            knowledge_hit=knowledge_hit,
            what_happened=what_happened,
            why_it_happened=why_it_happened,
            what_happens_next=next_step_note,
            missing_configuration=missing_config,
            conversation_state=state,
            step_logs=traces,
            step_count=steps_executed,
            error_summary=error_summary,
            lead_capture=lead_capture,
            order_capture=order_capture,
        )


DEFAULT_RUNNER: RunnerAdapter = SyncRuleRunner()
