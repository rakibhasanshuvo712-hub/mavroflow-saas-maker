# MavroFlow — QA Test Report (Phases 1 & 2)

**Date:** 2026-12-23  
**Commit Tested:** `7cad92b` (`main`) — includes simplicity polish pass  
**Environments Verified:** Local automated suite + Live Vercel Production (`https://mavroflow-frontend.vercel.app` & `https://mavroflow-backend.vercel.app`) + Neon Lakebase PostgreSQL (`aws-ap-southeast-1`, `FORCE RLS` enabled).

## Summary

| Test Layer | Tool / Suite | Result |
| --- | --- | --- |
| Backend Lint | `ruff check app tests` | **PASS** (0 errors) |
| Backend Unit & Integration | `pytest -v` | **PASS** (**19/19 passed**, including Alembic `0001 -> 0002` round-trip, Argon2id, rotating refresh reuse revocation, optional `business_name` signup, RBAC, tenant isolation, 12 templates, Mode B EN/BN, validation gates) |
| Frontend Typecheck | `tsc --noEmit` | **PASS** (0 errors) |
| Frontend Lint | `eslint .` | **PASS** (0 errors, 0 warnings) |
| Frontend Component Tests | `vitest run` | **PASS** (**6/6 passed**) |
| Frontend Production Build | `next build` | **PASS** (all 12 app routes compiled cleanly) |
| Live Production API & Route QA | `backend/tests/qa_live_smoke.py` | **PASS** (**40/40 checks passed** against Neon Postgres + Vercel) |
| Live Production Browser E2E QA | Headless Chromium walkthrough | **PASS** (**8/8 steps passed**, 0 console errors, 0 API errors) |

## Live API & Security Checks Verified (`qa_live_smoke.py`)

- Liveness (`/api/v1/health`, `phase: 2`) & Readiness (`/api/v1/health/ready`, `database: connected`, `dialect: postgresql`).
- Security headers: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`.
- CORS preflight: allows `https://mavroflow-frontend.vercel.app` with `Access-Control-Allow-Credentials: true`.
- Unauthenticated protection: `/api/v1/auth/me` → `401`.
- 1-step signup with optional `business_name` auto-creates workspace under PostgreSQL `FORCE RLS` (`owner` role verified).
- Backward-compatible signup without `business_name` creates 0 workspaces.
- Duplicate email registration rejected (`409 EMAIL_TAKEN`).
- Cross-tenant isolation: Tenant B receives `404` on Tenant A's workspace `GET`, `PATCH`, automations `GET`, and automation `DELETE`.
- Template catalog: 12 templates returned and filtered cleanly (`?goal=sales`).
- Mode B *Describe What You Want*: English & Bangla inputs match `order_collection` and honestly disclose `engine_used: "template_rule_matcher"`, `ai_available: false`.
- Guided Builder validation gate: incomplete draft cannot be marked `ready_for_testing` (`422 DRAFT_INCOMPLETE`); complete draft transitions to `ready_for_testing` (`200`).
- Draft duplicate (`201`), delete (`200`), onboarding completion (`200`), real audit activity (`total >= 3`), workspace delete confirmation mismatch (`400`) & exact match (`200`).
- Logout revokes session (`refresh` after `logout` → `401`).
- All 9 public frontend routes return HTTP `200`.

## Live Browser E2E Checks Verified

1. Landing page (`/`) renders *"How it works in 3 tiny steps"* and *"Popular ready-made ideas"* cleanly.
2. 1-step Signup (`/signup`) creates account **and** `"QA Leaf Bakery"` workspace in one submission (`POST /api/v1/auth/register` → `201`).
3. Dashboard (`/dashboard`) shows `"QA Leaf Bakery"` active, Quick Start step 1 `"Done"`, 1-click starter cards, and `System Health: Ready / connected (postgresql)`.
4. Clicking `"Start this draft"` on *Order Collector* opens Guided Builder directly at Step 3 with business name prefilled.
5. Clicking `"Insert sample example"` populates labeled sample data and auto-saves (`All changes saved`).
6. Continuing to Step 6 (*Review*) renders plain-language summary naming `"QA Leaf Bakery"` and `"Mark Ready for Testing"` updates status badge to `"Ready for Testing"`.
7. Settings (`/settings`) Dark ↔ Light theme toggle persists cleanly.
8. Sign out (`POST /api/v1/auth/logout` → `200`) redirects cleanly to `/`.

## UX Polish Verification (Commit `7cad92b` — All Resolved)

All three minor polish observations from the previous QA pass have been **fixed and re-verified live** on `https://mavroflow-frontend.vercel.app`:

1. **No empty-workspace flash** — `workspacesReady` guard renders calm skeletons until `listWorkspaces()` completes (`"Final QA Shop"` rendered immediately after signup).
2. **Directly clickable step pills** — Removed the redundant second `Jump to 1..6` row; clicking the `StepProgress` buttons directly navigates smoothly and updates the contextual `Simple tip:` line.
3. **Landing symmetry & Bangla hero** — Added the Bangla subtitle directly under the hero promise and verified both *"How it works in 3 tiny steps"* and *"Popular ready-made ideas"* render as clean 3-column rows.

Re-run results: `tsc --noEmit` (0 errors), `eslint .` (0 errors/warnings), `vitest run` (6/6 passed), `next build` (12 routes clean), `qa_live_smoke.py` (**40/40 passed**), and live browser QA (**5/5 passed**, 0 console/API errors).

## Test Data Hygiene

All smoke-test and browser-QA accounts and workspaces were deleted after testing (`users=0, workspaces=0, automations=0`).
