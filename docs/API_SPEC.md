# MavroFlow — API Specification

Base URL: `/api/v1`  
Content-Type: `application/json`

## 1. Authentication & Error Envelope

- **Authentication:** Access token (`15m` JWT) supplied via `HttpOnly` cookie `mavroflow_access` (default for web browsers) **or** `Authorization: Bearer <access_token>` header (for API clients/tests). Refresh token (`7d` opaque token) lives in `HttpOnly` cookie `mavroflow_refresh` and rotates on every `/auth/refresh` call.
- **Standard Error Shape:**
  ```json
  {
    "error": {
      "code": "VALIDATION_ERROR",
      "message": "Please enter a valid email address.",
      "details": [{ "field": "email", "message": "Email format looks incomplete." }]
    }
  }
  ```

## 2. Implemented Endpoints — Phase 1

### Health & System Status

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/api/v1/health` | Public | Liveness check returning service name, version, and phase. |
| `GET` | `/api/v1/health/ready` | Public | Readiness check actively probing database connectivity (`SELECT 1`) and reporting dialect honestly (`postgresql` or `sqlite`). |

### Authentication (`/api/v1/auth`)

| Method | Path | Auth | Body | Success | Description |
| --- | --- | --- | --- | --- | --- |
| `POST` | `/api/v1/auth/register` | Public | `{ full_name, email, password, preferred_language? }` | `201` | Creates a user account, logs audit event, sets auth cookies, returns `{ user, access_token }`. Rejects duplicate emails with `409 EMAIL_TAKEN`. |
| `POST` | `/api/v1/auth/login` | Public | `{ email, password }` | `200` | Verifies Argon2id password, issues access + refresh cookies, returns `{ user, access_token }`. Generic `401 INVALID_CREDENTIALS` on failure. |
| `POST` | `/api/v1/auth/refresh` | Refresh cookie | none | `200` | Validates SHA-256 hashed refresh token, detects reuse (revokes entire token family on reuse), rotates token, issues new cookies & `{ user, access_token }`. |
| `POST` | `/api/v1/auth/logout` | Optional | none | `200` | Revokes current refresh session in DB, clears auth cookies, logs audit event if authenticated. |
| `GET` | `/api/v1/auth/me` | Required | none | `200` | Returns authenticated user profile (`id`, `email`, `full_name`, `preferred_language`, `theme_preference`, `is_platform_admin`, `created_at`). |
| `PATCH` | `/api/v1/auth/me` | Required | `{ full_name?, preferred_language?, theme_preference? }` | `200` | Updates user profile preferences and records audit event. |
| `POST` | `/api/v1/auth/change-password` | Required | `{ current_password, new_password }` | `200` | Verifies current password, updates Argon2id hash, revokes all *other* refresh sessions for safety, logs audit event. |

### Business Workspaces (`/api/v1/workspaces`)

All workspace routes derive identity strictly from the authenticated user and verify membership on every request. Attempting to access another tenant's workspace returns `404 WORKSPACE_NOT_FOUND` (no existence leak).

| Method | Path | Auth & Role | Body / Params | Success | Description |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/v1/workspaces` | Required | none | `200` | Lists workspaces where the current user is a member, including `role` and `member_count`. |
| `POST` | `/api/v1/workspaces` | Required | `{ name, business_category?, description?, default_language?, timezone?, website_url? }` | `201` | Creates a new isolated workspace, assigns creator as `owner`, writes audit event. |
| `GET` | `/api/v1/workspaces/{workspace_id}` | Member+ | path `workspace_id` | `200` | Returns full workspace details + caller's role + real member count. |
| `PATCH` | `/api/v1/workspaces/{workspace_id}` | Owner or Admin | `{ name?, business_category?, description?, default_language?, timezone?, website_url? }` | `200` | Updates workspace business profile; writes audit event. Viewers/members receive `403 INSUFFICIENT_ROLE`. |
| `DELETE` | `/api/v1/workspaces/{workspace_id}` | Owner only | `{ confirm_name }` | `200` | Requires exact workspace name confirmation (`400 CONFIRMATION_MISMATCH` otherwise), cascades workspace-owned records safely, logs non-workspace audit event. |
| `GET` | `/api/v1/workspaces/{workspace_id}/activity` | Member+ | `?limit=20&offset=0` | `200` | Returns paginated real `audit_logs` scoped strictly to that workspace. |

## 3. Implemented Endpoints — Phase 2

### Onboarding & Templates

| Method | Path | Auth | Body / Params | Success | Description |
| --- | --- | --- | --- | --- | --- |
| `POST` | `/api/v1/auth/onboarding` | Required | `{ action: "complete" \| "dismiss" \| "reset" }` | `200` | Updates user onboarding checklist timestamps and logs audit event. |
| `GET` | `/api/v1/templates` | Public | `?goal=&q=` | `200` | Lists all 12 beginner-friendly automation templates with plain-language descriptions, required integrations, and publishing guides. |
| `GET` | `/api/v1/templates/{template_key}` | Public | path `template_key` | `200` | Full template details including `default_workflow` matching `workflow.schema.json`. |

### Workspace Automations & Mode B Describe (`/api/v1/workspaces/{workspace_id}/automations`)

| Method | Path | Auth & Role | Body | Success | Description |
| --- | --- | --- | --- | --- | --- |
| `GET` | `` | Member+ | none | `200` | Lists saved automation drafts inside the workspace. |
| `POST` | `` | Member+ | `{ name, template_key?, goal?, creation_mode?, channels?, business_info?, capabilities?, personality?, draft_step? }` | `201` | Creates a new draft automation with computed `draft_summary` and `workflow_draft`. |
| `POST` | `/describe` | Member+ | `{ description, preferred_language? }` | `200` | Mode B English/Bangla rule & template matcher (`engine_used: "template_rule_matcher"`, `ai_available: false`) returning matched template, missing info, summary, and draft workflow without saving until approved. |
| `GET` | `/{automation_id}` | Member+ | none | `200` | Returns single automation draft + `missing_items` + `is_complete_for_testing`. |
| `PATCH` | `/{automation_id}` | Member+ | partial draft fields + `mark_ready_for_testing?` | `200` | Auto-saves draft, increments `revision`, recomputes plain summary & workflow draft; rejects `mark_ready_for_testing: true` with `422 DRAFT_INCOMPLETE` if details are missing. |
| `POST` | `/{automation_id}/duplicate` | Member+ | none | `201` | Duplicates draft as a fresh draft at `revision: 1`. |
| `DELETE` | `/{automation_id}` | Owner or Admin | none | `200` | Deletes draft and logs audit event. |

## 4. Implemented Endpoints — Phases 3 & 4

| Method | Path | Auth & Role | Description |
| --- | --- | --- | --- |
| `POST` | `/api/v1/workspaces/{id}/automations/{aid}/validate` | Member+ | Runs static schema/graph/loop/safety validator matching `workflow.schema.json`. |
| `POST` | `/api/v1/workspaces/{id}/automations/{aid}/versions` | Member+ | Validates & creates an immutable `automation_versions` snapshot (`is_live_published: false`). |
| `GET` | `/api/v1/workspaces/{id}/automations/{aid}/versions` | Member+ | Lists saved version history. |
| `POST` | `/api/v1/workspaces/{id}/automations/{aid}/pause` | Member+ | Pauses automation (blocks non-simulation runs). |
| `POST` | `/api/v1/workspaces/{id}/automations/{aid}/resume` | Member+ | Resumes paused automation. |
| `POST` | `/api/v1/workspaces/{id}/automations/{aid}/runs` | Member+ | Executes Rule Mode run synchronously with tenant-scoped `dedupe_key` idempotency. |
| `GET` | `/api/v1/workspaces/{id}/automations/{aid}/runs` | Member+ | Lists recent execution & simulation runs. |
| `GET` | `/api/v1/workspaces/{id}/automations/{aid}/runs/{rid}` | Member+ | Full run details + ordered `workflow_step_logs`. |
| `POST` | `/api/v1/workspaces/{id}/automations/{aid}/simulate` | Member+ | Step 7 safe sandbox chat returning `reply`, `what_happened`, `why_it_happened`, `what_happens_next`, `missing_configuration`, and `validation`. |
| `GET` | `/api/v1/workspaces/{id}/leads` | Member+ | Lists captured leads (badged `is_simulation`). |
| `GET` | `/api/v1/workspaces/{id}/orders` | Member+ | Lists captured orders (badged `is_simulation`). |

## 5. Planned Endpoints (NOT Implemented Yet)

| Phase | Prefix | Purpose |
| --- | --- | --- |
| Phase 5 | `/api/v1/workspaces/{id}/widgets`, `/public/widget/{key}` | Website chatbot configuration, branding, public chat WebSocket/REST. |
| Phase 6 | `/api/v1/ai/health`, `/api/v1/workspaces/{id}/knowledge` | Ollama model discovery, document ingestion, pgvector RAG search. |
| Phase 7 | `/api/v1/workspaces/{id}/integrations`, `/webhooks/meta` | Integration Center, Meta OAuth/webhooks (Messenger & Instagram), simulated adapters. |
| Phase 8 | `/webhooks/whatsapp`, `/api/v1/workspaces/{id}/email` | WhatsApp Business templates & Email OAuth/IMAP+SMTP. |
| Phase 9 | `/api/v1/workspaces/{id}/members`, `/analytics`, `/api/v1/admin/*` | Team invites, RBAC management, analytics, usage metering, owner dashboard. |
