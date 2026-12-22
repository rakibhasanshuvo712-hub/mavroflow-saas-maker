# MavroFlow — System Architecture

## 1. Architectural Principles

1. **No-Code First, Complexity Hidden:** Complex backend orchestration (queues, embeddings, webhooks, retries) stays completely behind plain-language frontend abstractions.
2. **Separate Frontend & Backend:** Clean boundary between `frontend/` (Next.js App Router + TypeScript) and `backend/` (Python FastAPI) communicating over versioned JSON REST (`/api/v1`) and WebSockets (`/ws/v1` in later phases).
3. **Strict Multi-Tenant Isolation:** Every business resource belongs to a `workspace_id`. Isolation is enforced at three layers:
   - Authenticated session & workspace membership verification in FastAPI dependencies.
   - Mandatory `workspace_id` filtering in every repository/service query.
   - PostgreSQL Row-Level Security (RLS) policies for defense-in-depth on tenant tables.
4. **Zero Mandatory Paid AI APIs:** Execution cleanly separates **Rule Mode** (deterministic Python engine) from **Local AI Mode** (Ollama + pgvector), with optional customer-supplied provider adapters strictly isolated server-side.
5. **Safe-by-Default Execution:** Schema validation prior to publish, idempotency keys against duplicate webhook delivery, loop/step caps, bounded retries with backoff, and explicit human escalation fallbacks.

## 2. Target Full-Platform Architecture (Phases 1–10)

```mermaid
flowchart TB
    User["Non-Technical User (Browser / Mobile)"]
    Visitor["Website / Social Customer"]

    subgraph FE["Frontend (frontend/) - Next.js App Router"]
        UI["Guided Builder / Dashboard / Settings / Theme System"]
        Flow["Optional React Flow Editor (Phase 3+)"]
        Widget["Embeddable Chat Widget (Phase 5)"]
    end

    subgraph BE["Backend (backend/) - Python FastAPI"]
        API["REST API /api/v1 (Auth, Workspaces, Automations, Integrations)"]
        WS["WebSocket Gateway /ws/v1 (Phase 4-6)"]
        Engine["Custom Rule & Workflow Execution Engine (Phase 3)"]
        Validator["Workflow Schema & Permission Validator (Phase 3-4)"]
        RAG["Knowledge Ingestion & RAG Service (Phase 6)"]
        Crypto["Server-Side Secret Vault (Fernet / KMS)"]
    end

    subgraph Workers["Async Processing (Phases 3, 6-8)"]
        Redis[("Redis")]
        RQ["RQ Workers (Ingestion, Retries, Outbound Messages)"]
    end

    subgraph Data["Persistent Storage"]
        PG[("PostgreSQL 16 + pgvector\nMulti-tenant + RLS")]
    end

    subgraph AI["Local AI Runtime (Optional, Phase 6)"]
        Ollama["Ollama (Open-Source LLM + Embeddings)"]
    end

    subgraph Channels["External Channels (Phases 7-8)"]
        Meta["Meta APIs (Messenger / Instagram)"]
        WA["WhatsApp Business Platform"]
        Email["Email (OAuth / IMAP-SMTP)"]
    end

    User --> UI
    User --> Flow
    Visitor --> Widget
    UI --> API
    Flow --> API
    Widget --> API
    API --> WS
    API --> PG
    API --> Validator
    API --> Crypto
    API --> Redis
    Redis --> RQ
    RQ --> Engine
    RQ --> RAG
    Engine --> PG
    Engine --> Channels
    RAG --> PG
    RAG --> Ollama
    Engine -. "Only if Local AI enabled" .-> Ollama
    Channels --> API
```

## 3. Phase 1 Implemented Architecture

In Phase 1, only the foundational slice is built and active—no unused mock services or fake queues pretending to run:

```mermaid
flowchart LR
    Browser["Browser (Next.js Frontend :3000)"]
    API["FastAPI Backend :8000\n/api/v1"]
    DB[("PostgreSQL 16 (Docker/Prod)\nor SQLite Dev/Test Fallback")]

    Browser -- "REST JSON + HttpOnly Cookies\n(or Bearer JWT)" --> API
    API -- "SQLAlchemy 2.0 ORM\n+ Alembic Migrations" --> DB
```

### Phase 1 Backend Layers (`backend/app/`)
- `core/` — Environment configuration (`pydantic-settings`), security utilities (Argon2id hashing, HS256 JWT access tokens, opaque SHA-256-hashed rotating refresh tokens), UUIDv7 generator, structured error envelope helpers.
- `db/` — SQLAlchemy 2.0 engine/session factory, declarative `Base`, Postgres RLS context helper (`set_config('app.current_user_id', ...)` / `app.current_workspace_id`), dialect-safe column helpers.
- `models/` — `User`, `RefreshSession`, `Workspace`, `WorkspaceMember`, `AuditLog`.
- `schemas/` — Strict Pydantic v2 request/response DTOs with user-friendly validation messages.
- `api/` — Versioned routes under `/api/v1` (`health`, `auth`, `users`, `workspaces`) + dependency injectors (`get_current_user`, `require_workspace_membership`).
- `services/` — Business logic separated from HTTP layer (`auth_service`, `workspace_service`, `audit_service`).

### Phase 1 Frontend Layers (`frontend/src/`)
- `app/` — Next.js App Router pages:
  - `/` — Beginner-friendly landing page explaining MavroFlow clearly with Sign Up / Sign In CTAs.
  - `/login`, `/signup` — Calm, accessible authentication flows with plain-language error feedback.
  - `/dashboard` — Authenticated workspace home (real active workspace info, live backend health status, real recent audit activity, honest phase status overview).
  - `/workspaces` — Full workspace management (create, edit business info, switch active workspace, safely delete with confirmation modal).
  - `/settings` — Account profile, preferred language (English/Bangla/Both), password change, theme toggle (Light/Dark/System).
  - `/design-system` — Interactive component & design-token gallery verifying the MavroFlow UI system.
- `components/` — Reusable shadcn/ui-inspired accessible primitives (`button`, `card`, `input`, `label`, `badge`, `alert`, `dialog`, `separator`, `skeleton`, `tooltip`, `tabs`, `theme-toggle`) and layout shell (`app-shell`, `workspace-switcher`).
- `lib/` — Typed API client (`api-client.ts` with automatic single-flight access-token refresh & cookie credentials), auth/workspace React context, validation helpers, `cn` class utility.

## 4. Security & Authentication Design

| Mechanism | Implementation | Why |
| --- | --- | --- |
| Password hashing | Argon2id (`argon2-cffi`) | Memory-hard, OWASP-recommended resistance to brute-force attacks. |
| Access token | Short-lived JWT (15 min), stored in `HttpOnly`, `SameSite=Lax` cookie (`mavroflow_access`) and also accepted via `Authorization: Bearer` header for API clients | Blocks XSS token theft while supporting clean automated API testing. |
| Refresh token | Cryptographically random opaque token (7 days), stored **only as SHA-256 hash** in `refresh_sessions`, rotated on every refresh with reuse detection | Enables real logout, revocation, and stolen-token detection. |
| Tenant isolation | Server derives `user_id` exclusively from verified access token; every workspace operation checks `workspace_members` row for `(workspace_id, user_id)` and role (`owner`, `admin`, `member`, `viewer`). Unauthorized workspace IDs return `404` or `403` without leaking existence. | Prevents cross-tenant data access (IDOR). |
| Postgres RLS | Alembic migration creates and forces RLS policies on `workspaces`, `workspace_members`, and `audit_logs` when executed against PostgreSQL. | Defense-in-depth even if an application query omits a filter. |
| CSRF posture | `SameSite=Lax` cookies + JSON `Content-Type` requirement + strict CORS allowlist (never `*` with credentials) + `X-Requested-With`/origin check helper ready for production hardening (Phase 10 adds double-submit CSRF token for cross-origin cookie scenarios). | Mitigates cross-site request forgery. |
| Input validation | Pydantic v2 validation + safe slug generation + length limits + plain-language error payloads (`code`, `message`, `details`). | Clean, non-technical error display on the frontend. |
| Error privacy | Unhandled exceptions return generic safe message + request ID; no stack traces or SQL leaks. | Security hygiene. |

## 5. Planned Execution Engine & Reliability Architecture (Phases 3–4)

- **Deterministic Directed Graph Runtime:** Walks JSON workflow definitions conforming to [workflow.schema.json](./workflow.schema.json).
- **Idempotency:** Inbound events compute a deterministic `dedupe_key` (`workspace_id + channel + external_event_id`) with unique index to prevent double replies.
- **Loop Prevention:** Every run enforces `max_steps` (default `25`, hard cap `100`), `max_duration_seconds`, and per-node visit counters.
- **Retries & Backoff:** Transient channel/AI errors retry with exponential backoff + jitter up to the node's `max_retries` (default `3`), then route to `on_error` / human escalation.
- **Timeout Management:** Per-node timeout cancels stuck steps cleanly and transitions to safe failure state.
- **Versioning:** Published automations are immutable snapshots (`automation_versions`). Draft edits never break live customer conversations.

## 6. Local AI & Fallback Strategy (Phase 6)

- **Health Probe:** Backend checks Ollama reachability (`/api/tags`) and installed embedding/chat models with short timeout and cached status.
- **Automatic Graceful Degradation:** If Ollama is unavailable, **Rule Mode** flows keep running 100% normally; Mode B (*Describe What You Want*) falls back to deterministic template/keyword matching and clearly notifies the user that Local AI is offline rather than pretending AI ran.
- **RAG Pipeline:** Workspace-isolated document extraction (PDF/CSV/XLSX/Web) -> chunking -> local embeddings -> `pgvector` HNSW/IVFFlat index scoped by `workspace_id` -> grounded citations with "I don't know, let me connect you with the team" threshold to prevent hallucinated business facts.

## 7. Local Development vs. Docker / Production

| Component | Production / Docker Compose | Local Windows Dev (Without Docker) |
| --- | --- | --- |
| Frontend | Next.js container (`:3000`) | `npm run dev` on Node 24 (`:3000`) |
| Backend | FastAPI container (`:8000`) | `uv` Python 3.12 venv + `uvicorn` (`:8000`) |
| Database | PostgreSQL 16 + `pgvector` (`:5432`) | SQLite file (`mavroflow_dev.db`) explicitly configured via `DATABASE_URL` when local Postgres is unavailable; Alembic & ORM stay 100% Postgres-primary |
| Redis + RQ | Redis 7 container (`:6379`) + RQ worker (Phases 3+) | Not required in Phase 1 |
| Ollama | Optional Docker profile (`ollama`, Phase 6+) | Not required in Phase 1 |
