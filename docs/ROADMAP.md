# MavroFlow — Development Roadmap

Development proceeds strictly one phase at a time. Each phase follows the gate:
**Explain → Identify Dependencies → Implement → Test → Fix Errors → Update Docs → Verify Existing Features.**

| Phase | Title | Scope Summary | Dependencies | Status |
| --- | --- | --- | --- | --- |
| **1** | **Foundation, Auth, Workspaces & Design System** | Repo layout (`frontend/`, `backend/`, `docs/`, `docker-compose.yml`), architecture docs, PostgreSQL-first schema + Alembic + RLS, FastAPI auth (Argon2id + rotating refresh sessions), multi-tenant workspace CRUD, audit logs, Next.js + Tailwind + Framer Motion design system, light/dark themes, live `/design-system` showcase, landing/auth/dashboard/workspaces/settings UI, automated test suites. | Node.js, Python 3.12 (`uv`), PostgreSQL (Docker/Prod) or SQLite dev/test fallback | **Complete** |
| **2** | **Onboarding, Guided Builder & Templates** | Interactive first-run tutorial, 12 automation templates, Mode A 8-step Guided Builder wizard with auto-save draft & undo/redo, Mode B plain-language template matcher draft generator. | Phase 1 | **Complete** |
| **3** | **Workflow Schema & Rule-Based Execution Engine** | Python DAG runtime (sync serverless adapter, Redis/RQ seam), sequential & conditional execution, retries, timeouts, idempotency, loop prevention, immutable workflow versioning, pause/resume, leads & orders capture. Optional Mode C React Flow visual editor deferred. | Phases 1–2 | **Complete** |
| **4** | **Interactive Testing & Validation** | Static pre-publish validator (`workflow.schema.json` + permissions + cycle checks), Step 7 interactive sandbox chat explaining *what happened*, *why*, *next step*, and *missing setup*. | Phase 3 | **Complete** |
| **5** | **Website Chatbot & Publishing** | Customizable widget studio (colors, logo, welcome copy, position, Bangla/English), unique `public_widget_key`, visual installation guide, WebSocket realtime chat. | Phases 3–4 | Planned |
| **6** | **Local AI, Knowledge Base & RAG** | Ollama discovery & health checks, local embeddings, document ingestion (PDF/CSV/XLSX/Web), `pgvector` tenant-isolated retrieval, Bangla/English support, graceful Rule Mode fallback, optional encrypted external provider adapter. | Phases 1–5, Ollama, `pgvector` | Planned |
| **7** | **Integration Center, Messenger & Instagram** | Beginner-friendly Integration Center with permission explanations, Meta OAuth, webhook verification, token vault, clearly labeled simulated local-dev connectors. | Phases 3–6, Meta App credentials (or simulator) | Planned |
| **8** | **WhatsApp Business & Email** | Official WhatsApp Business Platform templates & cost disclosure, Email OAuth/IMAP+SMTP, consent & unsubscribe enforcement. | Phase 7 | Planned |
| **9** | **Analytics, Team Management & Admin** | Execution analytics, team invitations & role UI, subscription-ready usage metering (no fake payments), platform owner monitoring dashboard (AI/DB/queue/error health). | Phases 1–8 | Planned |
| **10** | **Security, Performance & Production Readiness** | Full penetration/isolation audit, CSRF double-submit hardening, rate limiting, load testing, automated backups, runbooks, CI/CD & Docker production hardening. | Phases 1–9 | Planned |

## Phase 1 Acceptance Checklist

- [x] Product identity confirmed as no-code AI automation & agent builder SaaS.
- [x] Complete initial documentation authored in `docs/`.
- [x] Backend runs cleanly with FastAPI + SQLAlchemy 2.0 + Alembic + PostgreSQL-ready RLS migration.
- [x] Auth endpoints implemented & tested (register, login, refresh rotation + reuse detection, logout revocation, me, profile update, change password).
- [x] Multi-tenant workspace endpoints implemented & tested (list, create, get, update, delete with name confirmation, paginated audit activity).
- [x] Strict cross-tenant isolation verified via automated tests.
- [x] Next.js frontend compiles cleanly with light/dark themes, Bangla-ready fonts, Framer Motion, and `/design-system` showcase.
- [x] Zero fake buttons, zero mock automation counts, zero premature Phase 2–10 features.
- [x] Backend pytest suite, frontend lint/typecheck/build/unit tests, and live browser smoke verification pass.
