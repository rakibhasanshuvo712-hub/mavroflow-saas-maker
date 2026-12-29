"""Static workflow validator matching docs/workflow.schema.json and docs/WORKFLOW_SCHEMA.md."""

from __future__ import annotations

from collections import defaultdict, deque
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.schemas.automation import BusinessInfoSchema, CapabilityKey, ChannelKey
from app.schemas.execution import (
    ValidationCheck,
    ValidationIssue,
    WorkflowValidationResponse,
)

ALLOWED_NODE_TYPES: frozenset[str] = frozenset(
    {
        "trigger.incoming_message",
        "trigger.new_email",
        "trigger.website_chat_message",
        "trigger.keyword_detected",
        "trigger.new_lead",
        "trigger.scheduled_event",
        "trigger.customer_action",
        "condition.contains_keyword",
        "condition.customer_intent",
        "condition.business_hours",
        "condition.customer_type",
        "condition.order_status",
        "condition.conversation_state",
        "action.send_reply",
        "action.search_knowledge",
        "action.collect_info",
        "action.create_order",
        "action.notify_owner",
        "action.assign_human",
        "action.update_customer",
        "action.wait",
        "ai.generate_reply",
        "approval.human_confirm",
        "integration.channel_action",
    }
)

TRIGGER_TYPES: frozenset[str] = frozenset(t for t in ALLOWED_NODE_TYPES if t.startswith("trigger."))
PAUSE_NODE_TYPES: frozenset[str] = frozenset(
    {"action.wait", "action.collect_info", "approval.human_confirm"}
)

_CHANNEL_PHASE_NOTE: dict[str, str] = {
    "website": "Website Chat Widget connects in Phase 5.",
    "messenger": "Facebook Messenger connects via Meta OAuth in Phase 7.",
    "instagram": "Instagram Messaging connects via Meta OAuth in Phase 7.",
    "whatsapp": "WhatsApp Business connects in Phase 8.",
    "email": "Email OAuth / IMAP+SMTP connects in Phase 8.",
}


class _RetryModel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    max_retries: int = Field(default=0, ge=0, le=5)
    backoff_seconds: float = Field(default=0, ge=0, le=60)


class _PositionModel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    x: float
    y: float


class _NodeModel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, max_length=100)
    type: str
    label: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=600)
    config: dict[str, Any]
    fallback_node_id: str | None = Field(default=None, min_length=1)
    retry: _RetryModel | None = None
    timeout_seconds: int | None = Field(default=None, ge=1, le=120)
    position: _PositionModel | None = None


class _EdgeModel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1)
    source: str = Field(min_length=1)
    target: str = Field(min_length=1)
    branch: str | None = Field(default=None, max_length=64)
    label: str | None = Field(default=None, max_length=120)


class _PersonalityModel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tone: Literal["friendly", "professional", "helpful", "casual"]
    language: Literal["en", "bn", "both"]
    response_length: Literal["short", "balanced", "detailed"]
    instructions: str | None = Field(default=None, max_length=2000)


class _GuardsModel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    max_steps: int = Field(ge=1, le=100)
    max_duration_seconds: int = Field(ge=5, le=300)
    duplicate_window_seconds: int = Field(ge=0, le=3600)
    on_error_node_id: str = Field(min_length=1)


class _WorkflowContract(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["1.0.0"]
    id: str = Field(min_length=1, max_length=120)
    name: str = Field(min_length=1, max_length=140)
    description: str | None = Field(default=None, max_length=1000)
    mode: Literal["rule", "local_ai", "custom_ai"]
    version: int = Field(ge=1)
    channels: list[ChannelKey] = Field(min_length=1)
    entry_node_id: str = Field(min_length=1)
    personality: _PersonalityModel | None = None
    guards: _GuardsModel
    nodes: list[_NodeModel] = Field(min_length=1)
    edges: list[_EdgeModel]


def _find_cycles(node_ids: list[str], adjacency: dict[str, list[str]]) -> list[list[str]]:
    """Return simple directed cycles discovered via 3-color DFS."""
    state: dict[str, int] = {nid: 0 for nid in node_ids}  # 0=unvisited,1=visiting,2=done
    stack: list[str] = []
    cycles: list[list[str]] = []

    def dfs(u: str) -> None:
        state[u] = 1
        stack.append(u)
        for v in adjacency.get(u, []):
            if v not in state:
                continue
            if state[v] == 1:
                idx = stack.index(v)
                cycles.append(stack[idx:].copy())
            elif state[v] == 0:
                dfs(v)
        stack.pop()
        state[u] = 2

    for nid in node_ids:
        if state[nid] == 0:
            dfs(nid)
    return cycles


def validate_workflow(
    workflow: dict[str, Any],
    *,
    business_info: BusinessInfoSchema | None = None,
    channels: list[ChannelKey] | None = None,
    capabilities: list[CapabilityKey] | None = None,
) -> WorkflowValidationResponse:
    """Validate a workflow definition and return plain-language checks, errors, and warnings."""
    errors: list[ValidationIssue] = []
    warnings: list[ValidationIssue] = []
    checks: list[ValidationCheck] = []
    missing_items: list[str] = []

    # 1. Business info / draft completeness checks (when supplied)
    if channels is not None and not channels:
        missing_items.append("Choose at least one channel where this automation should work.")
    if business_info is not None:
        if not business_info.business_name.strip():
            missing_items.append("Add your business name in Step 3.")
        if not (
            business_info.business_description.strip()
            or business_info.products_services.strip()
            or business_info.faqs.strip()
            or business_info.pricing.strip()
        ):
            missing_items.append(
                "Add at least a short description, product list, pricing, or FAQ in Step 3."
            )
    if capabilities is not None and not capabilities:
        missing_items.append("Choose at least one capability in Step 4.")

    # 2. Structural JSON Schema contract validation
    try:
        contract = _WorkflowContract.model_validate(workflow)
        checks.append(
            ValidationCheck(
                key="schema",
                label="Workflow structure",
                status="pass",
                detail="All required workflow fields match MavroFlow schema v1.0.0.",
            )
        )
    except ValidationError as exc:
        first_issues = exc.errors()[:5]
        for err in first_issues:
            loc = ".".join(str(p) for p in err.get("loc", ()))
            errors.append(
                ValidationIssue(
                    code="SCHEMA_INVALID",
                    severity="error",
                    message=f"Workflow setup has an invalid value at '{loc}': {err.get('msg')}.",
                )
            )
        checks.append(
            ValidationCheck(
                key="schema",
                label="Workflow structure",
                status="fail",
                detail="One or more workflow fields are missing or formatted incorrectly.",
            )
        )
        return WorkflowValidationResponse(
            valid=False,
            errors=errors,
            warnings=warnings,
            checks=checks,
            missing_items=missing_items,
            can_save_version=False,
        )

    # Unique channels check (schema requires uniqueItems)
    if len(set(contract.channels)) != len(contract.channels):
        errors.append(
            ValidationIssue(
                code="DUPLICATE_CHANNELS",
                severity="error",
                message="Each channel can only be listed once in the workflow.",
            )
        )

    # 3. Node IDs and allowed node types
    nodes_by_id: dict[str, _NodeModel] = {}
    for node in contract.nodes:
        if node.id in nodes_by_id:
            errors.append(
                ValidationIssue(
                    code="DUPLICATE_NODE_ID",
                    severity="error",
                    node_id=node.id,
                    message=f"Two steps share the same internal ID ('{node.id}').",
                )
            )
        else:
            nodes_by_id[node.id] = node

        if node.type not in ALLOWED_NODE_TYPES:
            errors.append(
                ValidationIssue(
                    code="UNKNOWN_NODE_TYPE",
                    severity="error",
                    node_id=node.id,
                    message=f"Step '{node.label}' uses an unsupported step type ('{node.type}').",
                )
            )

    # 4. Entry trigger check
    entry_node = nodes_by_id.get(contract.entry_node_id)
    if entry_node is None:
        errors.append(
            ValidationIssue(
                code="MISSING_ENTRY_NODE",
                severity="error",
                node_id=contract.entry_node_id,
                message="The starting step could not be found in this workflow.",
            )
        )
        checks.append(
            ValidationCheck(
                key="entry",
                label="Starting trigger",
                status="fail",
                detail="Missing valid starting trigger step.",
            )
        )
    elif entry_node.type not in TRIGGER_TYPES:
        errors.append(
            ValidationIssue(
                code="ENTRY_NOT_TRIGGER",
                severity="error",
                node_id=entry_node.id,
                message=f"The starting step ('{entry_node.label}') must be a trigger.",
            )
        )
        checks.append(
            ValidationCheck(
                key="entry",
                label="Starting trigger",
                status="fail",
                detail="Starting step is not a trigger.",
            )
        )
    else:
        checks.append(
            ValidationCheck(
                key="entry",
                label="Starting trigger",
                status="pass",
                detail=f"Starts cleanly at “{entry_node.label}”.",
            )
        )

    # 5. Error handler check
    if contract.guards.on_error_node_id not in nodes_by_id:
        errors.append(
            ValidationIssue(
                code="MISSING_ERROR_NODE",
                severity="error",
                node_id=contract.guards.on_error_node_id,
                message="The safety fallback step (used when an error happens) is missing.",
            )
        )

    # 6. Edges & duplicate edge IDs
    edge_ids: set[str] = set()
    adjacency: dict[str, list[str]] = defaultdict(list)
    for edge in contract.edges:
        if edge.id in edge_ids:
            errors.append(
                ValidationIssue(
                    code="DUPLICATE_EDGE_ID",
                    severity="error",
                    message=f"Two connections share the same ID ('{edge.id}').",
                )
            )
        edge_ids.add(edge.id)

        if edge.source not in nodes_by_id:
            errors.append(
                ValidationIssue(
                    code="BROKEN_EDGE_SOURCE",
                    severity="error",
                    node_id=edge.source,
                    message=f"A connection starts from a missing step ('{edge.source}').",
                )
            )
        if edge.target not in nodes_by_id:
            errors.append(
                ValidationIssue(
                    code="BROKEN_EDGE_TARGET",
                    severity="error",
                    node_id=edge.target,
                    message=f"A connection points to a missing step ('{edge.target}').",
                )
            )
        if edge.source in nodes_by_id and edge.target in nodes_by_id:
            adjacency[edge.source].append(edge.target)

    # 7. AI fallback requirement
    for node in contract.nodes:
        if node.type == "ai.generate_reply":
            if not node.fallback_node_id or node.fallback_node_id not in nodes_by_id:
                errors.append(
                    ValidationIssue(
                        code="AI_MISSING_FALLBACK",
                        severity="error",
                        node_id=node.id,
                        message=(
                            f"AI step '{node.label}' needs a safe fallback step in case "
                            "Local AI is unavailable."
                        ),
                    )
                )
            else:
                warnings.append(
                    ValidationIssue(
                        code="LOCAL_AI_OFFLINE",
                        severity="warning",
                        node_id=node.id,
                        message=(
                            "Local AI (Ollama) arrives in Phase 6 — this step will safely "
                            "use its fallback Rule Mode step for now."
                        ),
                    )
                )
        if node.fallback_node_id and node.fallback_node_id not in nodes_by_id:
            errors.append(
                ValidationIssue(
                    code="BROKEN_FALLBACK_NODE",
                    severity="error",
                    node_id=node.id,
                    message=f"Step '{node.label}' points to a missing fallback step.",
                )
            )

    # 8. Reachability (no orphaned action nodes)
    reachable: set[str] = set()
    if entry_node is not None:
        queue: deque[str] = deque([entry_node.id])
        reachable.add(entry_node.id)
        if contract.guards.on_error_node_id in nodes_by_id:
            reachable.add(contract.guards.on_error_node_id)
        while queue:
            curr = queue.popleft()
            next_targets = list(adjacency.get(curr, []))
            node_obj = nodes_by_id.get(curr)
            if node_obj and node_obj.fallback_node_id in nodes_by_id:
                next_targets.append(node_obj.fallback_node_id)
            for nxt in next_targets:
                if nxt not in reachable:
                    reachable.add(nxt)
                    queue.append(nxt)

        orphan_nodes = [
            node
            for node in contract.nodes
            if node.id not in reachable and node.type not in TRIGGER_TYPES
        ]
        for orphan in orphan_nodes:
            errors.append(
                ValidationIssue(
                    code="ORPHAN_NODE",
                    severity="error",
                    node_id=orphan.id,
                    message=(
                        f"Step '{orphan.label}' is disconnected and can never run. "
                        "Connect it to the flow or remove it."
                    ),
                )
            )
        checks.append(
            ValidationCheck(
                key="connections",
                label="Connected steps",
                status="fail" if orphan_nodes else "pass",
                detail=(
                    "Every step is properly connected with no dead links."
                    if not orphan_nodes
                    else f"{len(orphan_nodes)} step(s) are disconnected from the trigger."
                ),
            )
        )

    # 9. Cycle / infinite loop check
    cycles = _find_cycles(list(nodes_by_id.keys()), adjacency)
    unsafe_cycles = [
        cyc
        for cyc in cycles
        if not any(nodes_by_id[nid].type in PAUSE_NODE_TYPES for nid in cyc)
    ]
    for cyc in unsafe_cycles:
        errors.append(
            ValidationIssue(
                code="INFINITE_LOOP_RISK",
                severity="error",
                node_id=cyc[0],
                message=(
                    "These steps loop back onto themselves without waiting for a customer reply "
                    "or delay, which could cause an infinite loop."
                ),
            )
        )
    checks.append(
        ValidationCheck(
            key="loops",
            label="Loop safety",
            status="fail" if unsafe_cycles else "pass",
            detail=(
                f"Protected with max {contract.guards.max_steps} steps and no tight loops."
                if not unsafe_cycles
                else "Detected a loop without a pause or customer-input wait."
            ),
        )
    )

    # 10. High-impact action confirmation check (orders)
    has_collect_info = any(n.type == "action.collect_info" for n in contract.nodes)
    order_issues = 0
    for node in contract.nodes:
        if node.type == "action.create_order":
            require_confirm = bool(node.config.get("require_confirmation", False))
            if not require_confirm and not has_collect_info:
                order_issues += 1
                warnings.append(
                    ValidationIssue(
                        code="ORDER_WITHOUT_CONFIRMATION",
                        severity="warning",
                        node_id=node.id,
                        message=(
                            "Order creation should ask for confirmation or collect customer "
                            "details first so you don't save incomplete orders."
                        ),
                    )
                )
    if any(n.type == "action.create_order" for n in contract.nodes):
        checks.append(
            ValidationCheck(
                key="orders",
                label="Order safety",
                status="warning" if order_issues else "pass",
                detail=(
                    "Collects details and checks confirmation before creating orders."
                    if not order_issues
                    else "Add a confirmation step before saving orders."
                ),
            )
        )

    # 11. Business info check
    if business_info is not None:
        checks.append(
            ValidationCheck(
                key="business_info",
                label="Business info",
                status="warning" if missing_items else "pass",
                detail=(
                    "Your business name and details are ready for FAQ & reply checks."
                    if not missing_items
                    else missing_items[0]
                ),
            )
        )

    # 12. Honest channel integration warnings
    active_channels = list(channels) if channels is not None else list(contract.channels)
    for ch in active_channels:
        note = _CHANNEL_PHASE_NOTE.get(ch, f"{ch} is not connected yet.")
        warnings.append(
            ValidationIssue(
                code="CHANNEL_NOT_CONNECTED",
                severity="warning",
                message=f"{ch.title()} is not live-connected yet. {note}",
            )
        )
    checks.append(
        ValidationCheck(
            key="channels",
            label="Channel connections",
            status="warning",
            detail=(
                "Sandbox testing works now. Real channel authorizations arrive in Phases 5, 7–8."
            ),
        )
    )

    is_valid = len(errors) == 0
    return WorkflowValidationResponse(
        valid=is_valid,
        errors=errors,
        warnings=warnings,
        checks=checks,
        missing_items=missing_items,
        can_save_version=is_valid and len(missing_items) == 0,
        can_live_publish=False,
    )
