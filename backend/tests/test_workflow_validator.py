"""Unit tests for the Phase 4 static workflow validator."""

from __future__ import annotations

from copy import deepcopy

from app.schemas.automation import BusinessInfoSchema, PersonalitySchema
from app.services.template_catalog import build_default_workflow_dict
from app.services.workflow_validator import validate_workflow


def _valid_workflow() -> dict:
    return build_default_workflow_dict(
        workflow_id="wf_test_valid",
        name="Test Workflow",
        description="Checks validator",
        channels=["website"],
        capabilities=[
            "answer_questions",
            "collect_customer_details",
            "create_orders",
            "escalate_complaints",
        ],
        personality=PersonalitySchema(tone="friendly", language="both", response_length="balanced"),
        business_name="Sunrise Bakery",
    )


def test_default_generated_workflow_passes_validation() -> None:
    wf = _valid_workflow()
    res = validate_workflow(
        wf,
        business_info=BusinessInfoSchema(
            business_name="Sunrise Bakery",
            faqs="Q: Open hours? A: 9 AM to 8 PM daily.",
        ),
        channels=["website"],
        capabilities=["answer_questions", "create_orders", "escalate_complaints"],
    )
    assert res.valid is True
    assert res.can_save_version is True
    assert res.can_live_publish is False  # Honest: channels connect in Phases 5, 7-8
    assert res.errors == []
    assert any(w.code == "CHANNEL_NOT_CONNECTED" for w in res.warnings)


def test_missing_edge_target_and_orphan_node_rejected() -> None:
    wf = deepcopy(_valid_workflow())
    wf["edges"].append({"id": "e_bad", "source": "n_trigger", "target": "n_ghost"})
    wf["nodes"].append(
        {
            "id": "n_orphan",
            "type": "action.notify_owner",
            "label": "Disconnected alert",
            "config": {},
        }
    )
    res = validate_workflow(wf)
    codes = {e.code for e in res.errors}
    assert res.valid is False
    assert "BROKEN_EDGE_TARGET" in codes
    assert "ORPHAN_NODE" in codes


def test_ai_node_requires_fallback_node() -> None:
    wf = deepcopy(_valid_workflow())
    wf["nodes"].append(
        {
            "id": "n_ai",
            "type": "ai.generate_reply",
            "label": "AI reply",
            "config": {},
        }
    )
    wf["edges"].append({"id": "e_ai", "source": "n_trigger", "target": "n_ai"})
    res = validate_workflow(wf)
    assert res.valid is False
    assert any(e.code == "AI_MISSING_FALLBACK" for e in res.errors)


def test_tight_infinite_loop_rejected_but_wait_cycle_allowed() -> None:
    wf = deepcopy(_valid_workflow())
    # Tight spin loop bypassing n_collect (no pause/wait node inside cycle)
    wf["edges"].append({"id": "e_loop", "source": "n_reply", "target": "n_order"})
    bad = validate_workflow(wf)
    assert bad.valid is False
    assert any(e.code == "INFINITE_LOOP_RISK" for e in bad.errors)

    wf_paused = deepcopy(wf)
    wf_paused["nodes"].append(
        {"id": "n_wait", "type": "action.wait", "label": "Wait", "config": {"seconds": 60}}
    )
    wf_paused["edges"] = [e for e in wf_paused["edges"] if e["id"] != "e_loop"]
    wf_paused["edges"].extend(
        [
            {"id": "e_w1", "source": "n_reply", "target": "n_wait"},
            {"id": "e_w2", "source": "n_wait", "target": "n_order"},
        ]
    )
    ok = validate_workflow(wf_paused)
    assert not any(e.code == "INFINITE_LOOP_RISK" for e in ok.errors)
