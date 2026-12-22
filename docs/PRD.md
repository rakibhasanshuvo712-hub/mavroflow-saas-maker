# MavroFlow — Product Requirements Document (PRD)

> **Product Confirmation:** MavroFlow is a **web-based, multi-tenant, no-code AI automation and AI agent builder SaaS** designed for non-technical people. It is **not** a developer IDE, **not** a programming framework, **not** a code-generation tool, **not** a generic chatbot, and **not** a single-business customer support app.

## 1. Product Vision

- **Product Name:** MavroFlow
- **Tagline:** *Build Your AI. Automate Your World.*
- **Core Promise:** *"Tell us what you want to automate. We will guide you through building it."*

MavroFlow turns complex automation and AI agent orchestration into a calm, step-by-step experience that a beginner—or even a child—can understand through plain language, examples, visual cards, sensible defaults, and live testing before publishing.

### Core Journey (8 Steps)
1. Choose what you want to accomplish.
2. Choose where the automation should work.
3. Provide business information.
4. Select what the agent can do.
5. Configure its personality and language.
6. Review the automation in plain English (or Bangla).
7. Test it in an interactive simulation sandbox.
8. Connect required accounts and explicitly publish.

### Two Automation Modes (No Mandatory Paid AI APIs)
1. **Rule Mode (Zero AI Required):** Deterministic keyword, intent, business-hours, and guided-flow automation that works completely without any AI model or external API.
2. **Local AI Mode (Open-Source Local Models):** Powered by locally hosted open-source models (e.g., Ollama), local embedding models, local document processing, and PostgreSQL with `pgvector` for RAG. Supports **English, Bangla, and bilingual** operation.
3. **Optional External Provider (Advanced):** Advanced users may optionally configure their own AI provider key. External credentials are never mandatory, never exposed to browsers, and no customer data leaves the platform without explicit configuration and consent.

## 2. Target Users & Accessibility Principles

Designed for:
- Small business owners & local shops
- Online shop owners & e-commerce sellers
- Entrepreneurs & freelancers
- Marketing agencies & content creators
- Restaurants & service providers
- Anyone without programming knowledge

**Assumed technical knowledge: Zero.** Never assume users know APIs, webhooks, JSON, programming, LLMs, embeddings, workflow orchestration, or server setup. Whenever a technical concept is unavoidable (for example, website installation), explain it in plain language with visual steps.

## 3. Three Creation Modes

| Mode | Default | Description | Planned Phase |
| --- | --- | --- | --- |
| **Mode A: Guided Builder** | Yes | Primary step-by-step wizard. One clear question per step, examples, defaults, validation, Back/Continue, progress indicator, and contextual help. Never opens to a blank canvas. | Phase 2 |
| **Mode B: Describe What You Want** | Optional | Conversational draft builder that turns plain-language goals into a validated workflow draft, asks for missing details, and lets users approve before saving. Uses Local AI when available, with a template/rule-based matcher fallback. Never claims success if validation fails. | Phases 2 & 6 |
| **Mode C: Visual Workflow Builder** | Optional (Advanced) | React Flow drag-and-drop canvas with beginner-friendly node sidebars (Trigger, Action, Condition, Delay, Message, AI, Human Approval, Integration). | Phase 3+ |

## 4. Initial Automation Template Library (Phase 2+)

1. AI Customer Support Agent
2. AI Sales Assistant
3. AI Lead Generation Agent
4. AI FAQ Assistant
5. AI Product Recommendation Agent
6. AI Order Collection Assistant
7. AI Appointment Booking Assistant
8. AI Email Assistant
9. AI Social Media Reply Assistant
10. AI Website Chatbot
11. AI Customer Feedback Collector
12. Custom Automation

Every template must ship with: description, example use case, required integrations, required business info, default workflow definition, guided configuration wizard, testing examples, and plain-language publishing instructions.

## 5. Guided Automation Creation Journey (Summary)

Full diagrams and plain-language copy standards live in [USER_JOURNEY.md](./USER_JOURNEY.md).

1. **Choose Your Goal** — visual cards for support, sales, leads, appointments, email, social media, or custom.
2. **Choose Your Channels** — Website, Facebook Messenger, Instagram, WhatsApp, Email (never claim connected until authorized).
3. **Provide Business Information** — name, description, URL, products/services, pricing, FAQs, policies, contacts via manual entry, website ingestion, PDF, CSV, or Excel uploads.
4. **Choose Agent Capabilities** — only actions with real implementations and granted permissions may be enabled.
5. **Configure Personality** — tone (Friendly, Professional, Helpful, Casual), language (English, Bangla, Both), response length (Short, Balanced, Detailed), plain-language extra instructions.
6. **Review Automation** — human-readable numbered summary where every step can be edited.
7. **Test Your Automation** — interactive simulation (FAQs, unknown questions, orders, invalid input, escalation) explaining *what happened*, *why*, *what comes next*, and *missing setup*.
8. **Connect & Publish** — plain-language permission disclosure, test connection, explicit confirmation to publish, pause/resume/edit/version history.

## 6. Functional Areas Overview

- **Multi-Tenant SaaS Foundation (Phase 1 — Implemented Now):** User accounts, authentication with rotating sessions, isolated business workspaces, workspace creation/editing/switching/deletion, role-aware membership foundation (`owner`, `admin`, `member`, `viewer`), account profile management, audit log of real workspace/account events, light/dark accessible design system, and honest health checks.
- **Execution Engine (Phase 3):** Custom Python runtime with sequential steps, conditional branching, retries, timeouts, idempotency/duplicate protection, loop prevention, versioning, and execution logs.
- **Testing & Validation (Phase 4):** Pre-publish validation rules and interactive sandbox simulator.
- **Website Chat Widget (Phase 5):** Customizable embeddable widget (colors, logo, welcome message, position, language, branding) with unique workspace/widget identifier and visual install guide.
- **Local AI & RAG (Phase 6):** Ollama discovery, health checks, streaming, embeddings, pgvector retrieval, document parsing, Bangla/English support, graceful fallback to Rule Mode.
- **Integration Center (Phases 7–8):** Official Meta OAuth/webhooks (Messenger & Instagram), WhatsApp Business Platform (templates & cost disclosure), Email (OAuth / IMAP+SMTP + unsubscribe handling), plus clearly labeled **simulated local-dev integrations**.
- **Analytics, Team Management & Platform Admin (Phase 9):** Execution metrics, team invitations & RBAC UI, subscription-ready usage tracking (no fake payments), platform owner dashboard (users, workspaces, AI health, queue/worker health, DB health, logs, errors).
- **Security, Performance & Production Readiness (Phase 10):** Hardening, load testing, backups, observability, full production runbooks.

## 7. Non-Functional Requirements

- **Usability:** Progressive disclosure, friendly empty states, clear human error messages, undo/redo in builders, automatic draft saving, mobile-friendly responsive design, WCAG AA contrast.
- **Security & Privacy:** Strict multi-tenant isolation (application scoping + PostgreSQL RLS policies), Argon2id password hashing, hashed rotating refresh tokens, encrypted integration/provider secrets (never returned to clients), safe webhook signature verification, explicit confirmation for high-impact actions.
- **Reliability:** Every published automation must pass validation, have a safe failure state, log every execution step, prevent infinite loops, and escalate to a human when unsure rather than fabricating business facts.
- **Honesty Policy:** No fake buttons, no nonfunctional placeholder screens pretending to work, no fabricated "connected" statuses, and no simulated data presented as live production data. Demo mode must always be explicitly labeled.

## 8. Phase 1 Scope Boundary (Active Release)

**Included in Phase 1:**
- Architecture & product documentation (`docs/`).
- Separate `frontend/` (Next.js App Router, TypeScript, Tailwind CSS, shadcn/ui patterns, Framer Motion) and `backend/` (Python FastAPI, SQLAlchemy 2.0, Alembic).
- Design system with light & dark themes, responsive layout, Bangla-ready font stack, accessible UI components, and a live `/design-system` component showcase.
- Multi-tenant authentication (Sign up, Sign in, Sign out, Token refresh, Session revocation, Me, Profile update, Password change).
- Business workspace management (List, Create, Update business profile, Switch active workspace, Delete with explicit confirmation).
- Honest Workspace Overview dashboard showing real workspace details, live system health badge, real recent audit activity, and clear status of upcoming phases (no fake buttons or mock automation counts).
- Automated backend tests (auth, workspace CRUD, RBAC, tenant isolation, health) and frontend lint/typecheck/build/component tests.

**Explicitly Deferred (NOT Built in Phase 1):**
- Guided Automation Builder wizard & template library (Phase 2).
- React Flow canvas & Python workflow execution engine (Phase 3).
- Interactive test simulator (Phase 4).
- Website chat widget (Phase 5).
- Ollama / pgvector RAG ingestion (Phase 6).
- Meta / WhatsApp / Email integrations (Phases 7–8).
- Team invitations, analytics charts, platform admin dashboard (Phase 9).
- Production deployment hardening & load tests (Phase 10).

## 9. Definition of Success

A non-technical business owner can sign up, choose a template, follow plain-language steps, add business info, connect an authorized channel, configure either a Rule Mode or Local AI assistant, test it safely, publish with explicit confirmation, monitor real activity, and edit or pause without writing a single line of code.
