"""Unit tests for the deterministic Rule-Based Execution Engine (Phase 3 & 4)."""

from __future__ import annotations

from app.schemas.automation import BusinessInfoSchema, PersonalitySchema
from app.services.execution_engine import ExecutionContext, SyncRuleRunner
from app.services.template_catalog import build_default_workflow_dict


def _bakery_info() -> BusinessInfoSchema:
    return BusinessInfoSchema(
        business_name="Sunrise Bakery",
        business_description="Fresh breads and custom cakes.",
        products_services="Sourdough Loaf, Chocolate Fudge Cake, Butter Croissant Box",
        pricing="Sourdough 350 BDT, Chocolate Cake 1200 BDT, Delivery fee 80 BDT.",
        faqs="Q: What are your opening hours? A: Open 9 AM – 8 PM every day.",
        policies="Custom cakes need 24 hours notice.",
        contact_info="Phone: +880 1700-000000",
    )


def _bakery_wf() -> dict:
    return build_default_workflow_dict(
        workflow_id="wf_bakery",
        name="Bakery Helper",
        description="Handles FAQs and orders",
        channels=["website"],
        capabilities=[
            "answer_questions",
            "collect_customer_details",
            "create_orders",
            "escalate_complaints",
            "notify_human",
        ],
        personality=PersonalitySchema(
            tone="friendly", language="both", response_length="balanced"
        ),
        business_name="Sunrise Bakery",
    )


def test_faq_question_matches_saved_info_in_english_and_bangla() -> None:
    runner = SyncRuleRunner()
    res_en = runner.execute(
        ExecutionContext(
            workflow=_bakery_wf(),
            business_info=_bakery_info(),
            personality=PersonalitySchema(
                tone="friendly", language="both", response_length="balanced"
            ),
            message="What are your opening hours?",
            channel="website",
            trigger_type="trigger.website_chat_message",
            is_simulation=True,
        )
    )
    assert res_en.status == "completed"
    assert res_en.knowledge_hit is True
    assert "9 AM" in res_en.reply

    res_bn = runner.execute(
        ExecutionContext(
            workflow=_bakery_wf(),
            business_info=_bakery_info(),
            personality=PersonalitySchema(
                tone="friendly", language="both", response_length="balanced"
            ),
            message="আপনাদের দাম কত?",
            channel="website",
            trigger_type="trigger.website_chat_message",
            is_simulation=True,
        )
    )
    assert res_bn.status == "completed"
    assert res_bn.knowledge_hit is True
    assert "1200" in res_bn.reply or "350" in res_bn.reply

    # Terse beginner FAQ format ("Open 9-8") must also match "What are your opening hours?"
    terse = runner.execute(
        ExecutionContext(
            workflow=_bakery_wf(),
            business_info=BusinessInfoSchema(business_name="Quick Shop", faqs="Open 9-8"),
            personality=PersonalitySchema(tone="friendly", language="en", response_length="short"),
            message="What are your opening hours?",
            channel="website",
            trigger_type="trigger.website_chat_message",
            is_simulation=True,
        )
    )
    assert terse.status == "completed"
    assert terse.knowledge_hit is True
    assert "9-8" in terse.reply


def test_unknown_question_escalates_instead_of_fabricating() -> None:
    runner = SyncRuleRunner()
    res = runner.execute(
        ExecutionContext(
            workflow=_bakery_wf(),
            business_info=_bakery_info(),
            personality=PersonalitySchema(
                tone="professional", language="en", response_length="balanced"
            ),
            message="Do you offer helicopter delivery to Mars?",
            channel="website",
            trigger_type="trigger.website_chat_message",
            is_simulation=True,
        )
    )
    assert res.status == "escalated"
    assert res.knowledge_hit is False
    assert "team" in res.reply.lower()


def test_multi_turn_order_flow_collects_fields_and_saves_order() -> None:
    runner = SyncRuleRunner()
    wf = _bakery_wf()
    info = _bakery_info()
    p = PersonalitySchema(tone="friendly", language="en", response_length="balanced")

    t1 = runner.execute(
        ExecutionContext(
            workflow=wf,
            business_info=info,
            personality=p,
            message="I want to order 2 Chocolate Fudge Cake",
            channel="website",
            trigger_type="trigger.website_chat_message",
            is_simulation=True,
        )
    )
    assert t1.status == "completed"
    assert t1.conversation_state["collecting"] == "order"
    assert t1.order_capture is None

    t2 = runner.execute(
        ExecutionContext(
            workflow=wf,
            business_info=info,
            personality=p,
            message="Rakib",
            channel="website",
            trigger_type="trigger.website_chat_message",
            conversation_state=t1.conversation_state,
            is_simulation=True,
        )
    )
    assert "phone" in t2.reply.lower() or "email" in t2.reply.lower()

    t3 = runner.execute(
        ExecutionContext(
            workflow=wf,
            business_info=info,
            personality=p,
            message="01712345678",
            channel="website",
            trigger_type="trigger.website_chat_message",
            conversation_state=t2.conversation_state,
            is_simulation=True,
        )
    )
    assert t3.order_capture is not None
    assert t3.lead_capture is not None
    assert t3.order_capture["order_code"].startswith("MF-")
    assert "simulation" in t3.reply.lower()


def test_retry_recovery_and_max_steps_loop_guard() -> None:
    runner = SyncRuleRunner()
    wf = _bakery_wf()
    wf["nodes"][1]["retry"] = {"max_retries": 2, "backoff_seconds": 0}
    attempts = {"count": 0}

    def flaky(node: dict, attempt: int) -> dict | None:
        if node["id"] == "n_knowledge" and attempt == 1:
            attempts["count"] += 1
            return {"raise": "temporary hiccup"}
        return None

    recovered = runner.execute(
        ExecutionContext(
            workflow=wf,
            business_info=_bakery_info(),
            personality=PersonalitySchema(tone="friendly", language="en", response_length="short"),
            message="What are your opening hours?",
            channel="website",
            trigger_type="trigger.website_chat_message",
            node_override=flaky,
        )
    )
    assert recovered.status == "completed"
    assert attempts["count"] == 1
    assert any(log.status == "retry" for log in recovered.step_logs)

    loop_wf = {
        "schema_version": "1.0.0",
        "id": "wf_loop",
        "name": "Loop Test",
        "mode": "rule",
        "version": 1,
        "channels": ["website"],
        "entry_node_id": "t",
        "guards": {
            "max_steps": 5,
            "max_duration_seconds": 10,
            "duplicate_window_seconds": 0,
            "on_error_node_id": "e",
        },
        "nodes": [
            {"id": "t", "type": "trigger.incoming_message", "label": "Start", "config": {}},
            {"id": "a", "type": "action.wait", "label": "Wait A", "config": {"seconds": 0}},
            {"id": "e", "type": "action.assign_human", "label": "Escalate", "config": {}},
        ],
        "edges": [
            {"id": "e1", "source": "t", "target": "a"},
            {"id": "e2", "source": "a", "target": "a"},
        ],
    }
    stopped = runner.execute(
        ExecutionContext(
            workflow=loop_wf,
            business_info=_bakery_info(),
            personality=PersonalitySchema(tone="friendly", language="en", response_length="short"),
            message="hi",
            channel="website",
            trigger_type="trigger.incoming_message",
        )
    )
    assert stopped.status == "timed_out"
    assert stopped.step_count == 5


def test_ai_node_honestly_uses_fallback_when_offline() -> None:
    runner = SyncRuleRunner()
    wf = {
        "schema_version": "1.0.0",
        "id": "wf_ai_fb",
        "name": "AI Fallback",
        "mode": "local_ai",
        "version": 1,
        "channels": ["website"],
        "entry_node_id": "t",
        "guards": {
            "max_steps": 10,
            "max_duration_seconds": 15,
            "duplicate_window_seconds": 0,
            "on_error_node_id": "fb",
        },
        "nodes": [
            {"id": "t", "type": "trigger.incoming_message", "label": "Start", "config": {}},
            {
                "id": "ai",
                "type": "ai.generate_reply",
                "label": "AI reply",
                "config": {},
                "fallback_node_id": "fb",
            },
            {"id": "fb", "type": "action.assign_human", "label": "Fallback", "config": {}},
        ],
        "edges": [{"id": "e1", "source": "t", "target": "ai"}],
    }
    res = runner.execute(
        ExecutionContext(
            workflow=wf,
            business_info=_bakery_info(),
            personality=PersonalitySchema(tone="friendly", language="en", response_length="short"),
            message="hello",
            channel="website",
            trigger_type="trigger.incoming_message",
        )
    )
    assert res.status == "escalated"
    assert any("Phase 6" in log.plain_explanation for log in res.step_logs)
