"""End-to-end QA smoke suite against a live MavroFlow deployment (default: Vercel + Neon).

Usage:
  uv run python tests/qa_live_smoke.py
  QA_BASE_URL=http://127.0.0.1:8000 uv run python tests/qa_live_smoke.py
"""

from __future__ import annotations

import json
import os
import sys
import uuid
from pathlib import Path

import httpx


def _cleanup_neon(emails: tuple[str, str], workspace_names: tuple[str, ...]) -> int | None:
    secret_file = Path(__file__).resolve().parent.parent / ".env.neon.prod.local"
    if not secret_file.exists():
        return None
    import psycopg

    data = json.loads(secret_file.read_text(encoding="utf-8"))
    direct_url = data["database_url"].replace("-pooler.", ".")
    with psycopg.connect(direct_url) as con:
        for ws_name in workspace_names:
            con.execute("DELETE FROM workspaces WHERE name = %s", (ws_name,))
        con.execute(
            "DELETE FROM audit_logs WHERE actor_user_id IN "
            "(SELECT id FROM users WHERE email = ANY(%s))",
            (list(emails),),
        )
        con.execute("DELETE FROM users WHERE email = ANY(%s)", (list(emails),))
        con.commit()
        return int(con.execute("SELECT COUNT(*) FROM users").fetchone()[0])


def run_qa() -> None:
    base_url = os.getenv("QA_BASE_URL", "https://mavroflow-backend.vercel.app").rstrip("/")
    frontend_origin = os.getenv("QA_FRONTEND_ORIGIN", "https://mavroflow-frontend.vercel.app")
    run_id = uuid.uuid4().hex[:8]
    email_a = f"qa-a-{run_id}@example.com"
    email_b = f"qa-b-{run_id}@example.com"
    ws_name_a = f"QA Bakery {run_id}"
    ws_name_b = f"QA Shop {run_id}"

    passed: list[str] = []

    def check(label: str, condition: bool, detail: str = "") -> None:
        if not condition:
            raise AssertionError(f"FAIL [{label}] {detail}")
        passed.append(label)
        print(f"PASS: {label}")

    c_a = httpx.Client(base_url=base_url, timeout=30.0)
    c_b = httpx.Client(base_url=base_url, timeout=30.0)
    try:
        # 1. Health, security headers, HSTS & timing
        r = c_a.get("/api/v1/health")
        check("health liveness", r.status_code == 200 and r.json()["phase"] == 4)
        check("security header nosniff", r.headers.get("x-content-type-options") == "nosniff")
        check("security header frame DENY", r.headers.get("x-frame-options") == "DENY")
        check(
            "security header referrer-policy",
            r.headers.get("referrer-policy") == "strict-origin-when-cross-origin",
        )
        check(
            "security header permissions-policy",
            "camera=()" in r.headers.get("permissions-policy", ""),
        )
        check("timing header X-Process-Time-Ms", "x-process-time-ms" in r.headers)
        if base_url.startswith("https://"):
            check(
                "backend HSTS header",
                "max-age=31536000" in r.headers.get("strict-transport-security", ""),
            )

        r_ready = c_a.get("/api/v1/health/ready")
        check(
            "health ready + DB connected",
            r_ready.status_code == 200 and r_ready.json().get("database") == "connected",
            r_ready.text,
        )

        # 2. CORS preflight
        r_cors = c_a.options(
            "/api/v1/auth/register",
            headers={
                "Origin": frontend_origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )
        check(
            "CORS allows frontend with credentials",
            r_cors.status_code == 200
            and r_cors.headers.get("access-control-allow-origin") == frontend_origin
            and r_cors.headers.get("access-control-allow-credentials") == "true",
        )

        # 3. 12 templates catalog + public cache + gzip + search/filter
        r_tpl = c_a.get("/api/v1/templates", headers={"Accept-Encoding": "gzip"})
        check("12 templates returned", r_tpl.status_code == 200 and len(r_tpl.json()) == 12)
        check("templates public cache-control", "public" in r_tpl.headers.get("cache-control", ""))
        check("templates gzip enabled", r_tpl.headers.get("content-encoding") == "gzip")
        check(
            "templates server time < 2000ms",
            float(r_tpl.headers.get("x-process-time-ms", "9999")) < 2000.0,
            r_tpl.headers.get("x-process-time-ms", ""),
        )
        r_tpl_sales = c_a.get("/api/v1/templates?goal=sales")
        check(
            "templates goal filter",
            r_tpl_sales.status_code == 200
            and len(r_tpl_sales.json()) >= 1
            and all(t["goal"] == "sales" for t in r_tpl_sales.json()),
        )

        # 4. Unauthenticated access rejected & private no-store cache
        r_me = c_a.get("/api/v1/auth/me")
        check("unauthenticated /auth/me -> 401", r_me.status_code == 401)
        check(
            "private /auth/me cache-control no-store",
            r_me.headers.get("cache-control") == "no-store",
        )

        # 5. 1-step signup WITH optional business_name auto-creates workspace (RLS test!)
        reg_a = c_a.post(
            "/api/v1/auth/register",
            json={
                "full_name": "QA User A",
                "email": email_a,
                "password": "QaPassword123",
                "preferred_language": "both",
                "business_name": ws_name_a,
            },
        )
        check("signup A + auto-workspace", reg_a.status_code == 201, reg_a.text)

        ws_list_a = c_a.get("/api/v1/workspaces")
        check(
            "auto-workspace exists with owner role",
            ws_list_a.status_code == 200
            and len(ws_list_a.json()) == 1
            and ws_list_a.json()[0]["name"] == ws_name_a
            and ws_list_a.json()[0]["role"] == "owner",
            ws_list_a.text,
        )
        ws_id_a = ws_list_a.json()[0]["id"]

        # 6. Duplicate email rejected
        dup_reg = c_a.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Dup",
                "email": email_a,
                "password": "QaPassword123",
            },
        )
        check("duplicate email -> 409", dup_reg.status_code == 409)

        # 7. Tenant B signup without business_name (backward compatibility)
        reg_b = c_b.post(
            "/api/v1/auth/register",
            json={
                "full_name": "QA User B",
                "email": email_b,
                "password": "QaPassword123",
                "preferred_language": "en",
            },
        )
        check("signup B (no business_name)", reg_b.status_code == 201)
        check("tenant B has 0 workspaces initially", c_b.get("/api/v1/workspaces").json() == [])

        ws_b = c_b.post("/api/v1/workspaces", json={"name": ws_name_b}).json()
        ws_id_b = ws_b["id"]

        # 8. Strict cross-tenant isolation
        check(
            "cross-tenant GET workspace -> 404",
            c_b.get(f"/api/v1/workspaces/{ws_id_a}").status_code == 404,
        )
        check(
            "cross-tenant PATCH workspace -> 404",
            c_b.patch(f"/api/v1/workspaces/{ws_id_a}", json={"name": "Hijack"}).status_code == 404,
        )
        check(
            "cross-tenant GET automations -> 404",
            c_b.get(f"/api/v1/workspaces/{ws_id_a}/automations").status_code == 404,
        )

        # 9. Mode B Describe (English + Bangla honest rule matcher)
        desc_en = c_a.post(
            f"/api/v1/workspaces/{ws_id_a}/automations/describe",
            json={
                "description": "Answer customer questions on my website and collect orders.",
                "preferred_language": "en",
            },
        )
        check(
            "Mode B EN matches order_collection honestly",
            desc_en.status_code == 200
            and desc_en.json()["engine_used"] == "template_rule_matcher"
            and desc_en.json()["ai_available"] is False
            and desc_en.json()["matched_template"]["key"] == "order_collection",
        )
        desc_bn = c_a.post(
            f"/api/v1/workspaces/{ws_id_a}/automations/describe",
            json={
                "description": "আমি আমার ওয়েবসাইটে অর্ডার নিতে চাই।",
                "preferred_language": "bn",
            },
        )
        check(
            "Mode B Bangla detection",
            desc_bn.status_code == 200
            and desc_bn.json()["matched_template"]["key"] == "order_collection"
            and desc_bn.json()["recommended_personality"]["language"] == "bn",
        )

        # 10. Create draft, block premature ready status, fill info, mark ready, duplicate, delete
        auto = c_a.post(
            f"/api/v1/workspaces/{ws_id_a}/automations",
            json={"name": "QA Order Helper", "template_key": "order_collection"},
        )
        check("create automation draft -> 201", auto.status_code == 201)
        auto_id = auto.json()["id"]

        premature = c_a.patch(
            f"/api/v1/workspaces/{ws_id_a}/automations/{auto_id}",
            json={"mark_ready_for_testing": True},
        )
        check("incomplete draft blocked -> 422", premature.status_code == 422)

        ready = c_a.patch(
            f"/api/v1/workspaces/{ws_id_a}/automations/{auto_id}",
            json={
                "draft_step": 6,
                "business_info": {
                    "business_name": ws_name_a,
                    "business_description": "QA test bakery.",
                    "products_services": "Bread, cake",
                    "faqs": "Open 9-8",
                },
                "mark_ready_for_testing": True,
            },
        )
        check(
            "complete draft -> ready_for_testing",
            ready.status_code == 200 and ready.json()["status"] == "ready_for_testing",
        )

        # 10b. Phase 3 & 4: Validate, simulate FAQ/order, save version, idempotency, pause/resume
        val = c_a.post(f"/api/v1/workspaces/{ws_id_a}/automations/{auto_id}/validate")
        check(
            "Phase 4 validate passes safely",
            val.status_code == 200
            and val.json()["valid"] is True
            and val.json()["can_save_version"] is True
            and val.json()["can_live_publish"] is False,
        )
        sim_faq = c_a.post(
            f"/api/v1/workspaces/{ws_id_a}/automations/{auto_id}/simulate",
            json={"message": "What are your opening hours?"},
        )
        check(
            "Phase 4 simulate FAQ returns grounded reply",
            sim_faq.status_code == 200
            and sim_faq.json()["knowledge_hit"] is True
            and "9-8" in sim_faq.json()["reply"],
            sim_faq.text,
        )
        sim_unknown = c_a.post(
            f"/api/v1/workspaces/{ws_id_a}/automations/{auto_id}/simulate",
            json={"message": "Do you fly rockets to Jupiter?"},
        )
        check(
            "Phase 4 unknown question escalates cleanly",
            sim_unknown.status_code == 200 and sim_unknown.json()["status"] == "escalated",
        )
        ver = c_a.post(
            f"/api/v1/workspaces/{ws_id_a}/automations/{auto_id}/versions",
            json={"change_summary": "QA verified v1"},
        )
        check(
            "Phase 3 save version v1 (not live)",
            ver.status_code == 201
            and ver.json()["version_number"] == 1
            and ver.json()["is_live_published"] is False,
        )
        r1 = c_a.post(
            f"/api/v1/workspaces/{ws_id_a}/automations/{auto_id}/runs",
            json={"message": "Open?", "dedupe_key": f"qa-{run_id}", "is_simulation": False},
        )
        r2 = c_a.post(
            f"/api/v1/workspaces/{ws_id_a}/automations/{auto_id}/runs",
            json={"message": "Open?", "dedupe_key": f"qa-{run_id}", "is_simulation": False},
        )
        check(
            "Phase 3 dedupe_key idempotency",
            r1.status_code == 201 and r2.status_code == 201 and r1.json()["id"] == r2.json()["id"],
        )
        p_res = c_a.post(f"/api/v1/workspaces/{ws_id_a}/automations/{auto_id}/pause")
        check(
            "Phase 3 pause automation",
            p_res.status_code == 200 and p_res.json()["status"] == "paused",
        )
        blk = c_a.post(
            f"/api/v1/workspaces/{ws_id_a}/automations/{auto_id}/runs",
            json={"message": "hi", "is_simulation": False},
        )
        check("Phase 3 paused blocks non-sim run -> 409", blk.status_code == 409)
        r_res = c_a.post(f"/api/v1/workspaces/{ws_id_a}/automations/{auto_id}/resume")
        check("Phase 3 resume automation", r_res.status_code == 200)
        check(
            "cross-tenant simulate -> 404",
            c_b.post(
                f"/api/v1/workspaces/{ws_id_a}/automations/{auto_id}/simulate",
                json={"message": "probe"},
            ).status_code
            == 404,
        )
        check(
            "cross-tenant orders -> 404",
            c_b.get(f"/api/v1/workspaces/{ws_id_a}/orders").status_code == 404,
        )

        dup = c_a.post(f"/api/v1/workspaces/{ws_id_a}/automations/{auto_id}/duplicate")
        check("duplicate draft -> 201", dup.status_code == 201 and dup.json()["status"] == "draft")
        check(
            "delete duplicate -> 200",
            c_a.delete(f"/api/v1/workspaces/{ws_id_a}/automations/{dup.json()['id']}").status_code
            == 200,
        )

        # 11. Onboarding + activity + logout revocation
        ob = c_a.post("/api/v1/auth/onboarding", json={"action": "complete"})
        check("onboarding complete", ob.status_code == 200 and ob.json()["onboarding_completed_at"])

        act = c_a.get(f"/api/v1/workspaces/{ws_id_a}/activity")
        check(
            "workspace audit activity non-empty",
            act.status_code == 200 and act.json()["total"] >= 3,
        )

        check(
            "cross-tenant delete automation -> 404",
            c_b.delete(f"/api/v1/workspaces/{ws_id_a}/automations/{auto_id}").status_code == 404,
        )

        # Clean via API where possible, verify delete confirmation guard
        bad_del = c_b.request(
            "DELETE", f"/api/v1/workspaces/{ws_id_b}", json={"confirm_name": "Wrong"}
        )
        check("workspace delete wrong name -> 400", bad_del.status_code == 400)
        ok_del_b = c_b.request(
            "DELETE", f"/api/v1/workspaces/{ws_id_b}", json={"confirm_name": ws_name_b}
        )
        check("workspace B delete -> 200", ok_del_b.status_code == 200)

        check("logout A -> 200", c_a.post("/api/v1/auth/logout").status_code == 200)
        check("refresh after logout -> 401", c_a.post("/api/v1/auth/refresh").status_code == 401)
        check("logout B -> 200", c_b.post("/api/v1/auth/logout").status_code == 200)

        # 12. Frontend production routes + security headers
        if base_url.startswith("https://"):
            routes = (
                "/",
                "/signup",
                "/login",
                "/dashboard",
                "/templates",
                "/automations",
                "/automations/new",
                "/automations/describe",
                "/design-system",
            )
            for route in routes:
                rf = httpx.get(f"{frontend_origin}{route}", timeout=20.0)
                check(f"frontend route {route} -> 200", rf.status_code == 200)
                if route == "/":
                    check("frontend X-Powered-By removed", "x-powered-by" not in rf.headers)
                    check("frontend frame DENY", rf.headers.get("x-frame-options") == "DENY")
                    check("frontend nosniff", rf.headers.get("x-content-type-options") == "nosniff")
                    check(
                        "frontend HSTS header",
                        "max-age=31536000" in rf.headers.get("strict-transport-security", ""),
                    )
    finally:
        c_a.close()
        c_b.close()
        if "neon" in base_url or base_url == "https://mavroflow-backend.vercel.app":
            left = _cleanup_neon((email_a, email_b), (ws_name_a, ws_name_b))
            if left is not None:
                print(f"CLEANUP DONE: production users left = {left}")

    print(f"\nQA SUMMARY: {len(passed)}/{len(passed)} checks PASSED")


if __name__ == "__main__":
    try:
        run_qa()
    except AssertionError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
