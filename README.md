# MavroFlow

**Build Your AI. Automate Your World.**

> *"Tell us what you want to automate. We will guide you through building it."*

MavroFlow is a **web-based, multi-tenant, no-code AI automation and AI agent builder SaaS** built so anyone—even with zero technical knowledge—can create, configure, review, and manage business automations step by step.

---

## Live Links (Ready Right Now)

| What | URL |
| --- | --- |
| **Live Web App** | https://mavroflow-frontend.vercel.app |
| **Sign Up (1-Step)** | https://mavroflow-frontend.vercel.app/signup |
| **12 Templates Library** | https://mavroflow-frontend.vercel.app/templates |
| **Guided Builder (Mode A)** | https://mavroflow-frontend.vercel.app/automations/new |
| **Describe Mode (Mode B)** | https://mavroflow-frontend.vercel.app/automations/describe |
| **Design System Gallery** | https://mavroflow-frontend.vercel.app/design-system |
| **Live API & Swagger Docs** | https://mavroflow-backend.vercel.app/docs |
| **API Database Health** | https://mavroflow-backend.vercel.app/api/v1/health/ready |
| **GitHub Repository** | https://github.com/rakibhasanshuvo712-hub/mavroflow-saas-maker |

---

## Easiest 3-Minute Start (Zero Coding!)

```mermaid
flowchart LR
    A["1. Sign Up\n(+ business name)"] --> B["2. Tap 1-Click Starter\n(or describe in EN/বাংলা)"]
    B --> C["3. Edit Plain Details\n(or insert sample)"]
    C --> D["4. Click Step 6 Review\n& Save Auto-Draft"]
```

1. Open **https://mavroflow-frontend.vercel.app/signup**.
2. Enter your name, email, password, **and optional business name** (this creates your private workspace in the same step!).
3. On Home (`/dashboard`), tap any **Start in 1 click** card (*Order Collector*, *FAQ Helper*, or *Social DM Reply*).
4. In Step 3, add your real shop details — or tap **Insert sample example** to test in seconds.
5. Click any step pill at the top to jump straight between steps, review your plain-language plan in **Step 6**, and click **Mark Ready for Testing**. Everything auto-saves automatically.

### 1-Minute Cheat Sheet

| I want to... | Go here |
| --- | --- |
| Try it right now | https://mavroflow-frontend.vercel.app/signup |
| Browse all 12 ready-made ideas | https://mavroflow-frontend.vercel.app/templates |
| Type what I want in English or বাংলা | https://mavroflow-frontend.vercel.app/automations/describe |
| Check database health | https://mavroflow-backend.vercel.app/api/v1/health/ready |
| View API documentation | https://mavroflow-backend.vercel.app/docs |
| See colors, Bangla fonts & buttons | https://mavroflow-frontend.vercel.app/design-system |

---

## Current Status: Phase 4 Complete (Live on Vercel + Permanent Neon PostgreSQL)

- **Phase 1 (Complete):** Multi-tenant FastAPI backend, Argon2id auth + rotating refresh sessions, business workspaces, RBAC, audit logs, PostgreSQL Alembic migrations with `FORCE ROW LEVEL SECURITY`, Next.js 15 + Tailwind v4 + Framer Motion UI, Light/Dark/System themes, Bangla & English fonts.
- **Phase 2 (Complete):** 1-step optional workspace signup, beginner quick-start checklist, **1-click starter cards**, **12 ready-made templates**, **Mode B *Describe What You Want*** (honest English/Bangla rule & template matcher — zero paid AI APIs), **Mode A *Guided Builder*** (Steps 1–6 with auto-save, Undo/Redo, smooth scroll, *"Insert sample example"* helper, and plain-language summary review).
- **Phase 3 (Complete):** Alembic `0003` (`automation_versions`, `workflow_runs`, `workflow_step_logs`, `leads`, `orders` + `FORCE RLS`), deterministic Python **Rule-Based Execution Engine** (sync serverless adapter with Redis/RQ seam, EN & বাংলা replies, retries, timeouts, `dedupe_key` idempotency, `max_steps` loop prevention, escalation fallback), immutable version snapshots, pause/resume controls, run history & captured leads/orders viewer.
- **Phase 4 (Complete):** Static pre-publish validator matching `workflow.schema.json` + **Step 7 Interactive Test Simulator** (one-click FAQ, unknown question, order flow, invalid input, complaint & বাংলা samples; shows *What happened*, *Why*, *Next step*, *Missing setup*, and step-by-step trace).
- **Next Phases (Planned in [docs/ROADMAP.md](./docs/ROADMAP.md)):** Optional Mode C React Flow visual editor, Phase 5 (Website Chat Widget), Phase 6 (Local AI / Ollama + RAG / PDF-CSV-Excel uploads), Phases 7–8 (Meta, WhatsApp & Email), Phase 9 (Analytics, Team Invites & Admin), Phase 10 (Security & Production Hardening).

---

## Documentation

- [Product Requirements Document](./docs/PRD.md)
- [System Architecture](./docs/SYSTEM_ARCHITECTURE.md)
- [Database ER Diagram](./docs/DATABASE_ER.md)
- [Workflow JSON Schema Spec](./docs/WORKFLOW_SCHEMA.md) & [workflow.schema.json](./docs/workflow.schema.json)
- [Beginner-First User Journey](./docs/USER_JOURNEY.md)
- [API Specification](./docs/API_SPEC.md)
- [UI Design System](./docs/DESIGN_SYSTEM.md)
- [Development Roadmap](./docs/ROADMAP.md)
- [QA Test Report](./docs/QA_REPORT.md)

---

## Quick Local Run (For Developers)

### Option A — Docker Compose (PostgreSQL 16 + pgvector + Redis)
```bash
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend Docs: `http://localhost:8000/docs`

### Option B — Without Docker
```bash
# Backend
cd backend
uv venv --python 3.12
uv pip install -e ".[dev]"
copy .env.example .env
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000

# Frontend (second terminal)
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

---

## QA & Automated Test Commands

```bash
# Backend lint + unit/integration/RBAC/isolation/Alembic tests
cd backend && uv run ruff check app tests && uv run pytest -v

# Frontend typecheck + lint + component tests + production build
cd frontend && npm run typecheck && npm run lint && npm run test && npm run build

# Live production API QA smoke test (creates temp test users, verifies everything, cleans up)
cd backend && uv run python tests/qa_live_smoke.py
```

---

## সবচেয়ে সহজ বাংলা গাইড: MavroFlow ব্যবহার ও নিজের SaaS বানানোর নিয়ম

এটি একদম সহজ ভাষায় লেখা—কোনো টেকনিক্যাল জ্ঞান ছাড়াই **MavroFlow** ব্যবহার করতে, টেস্ট করতে ও নিজের **No-Code AI Automation SaaS** হিসেবে চালাতে নিচের ধাপগুলো অনুসরণ করুন।

### ১. এখনই ব্যবহার করুন (মাত্র ৩ ক্লিক, কোনো কোডিং নেই!)
```text
১. সাইন আপ (+ ব্যবসার নাম) → ২. ১-ক্লিক স্টার্টার বাছাই → ৩. তথ্য লিখুন / নমুনা বসান → ৪. রিভিউ করে সেভ
```
1. **https://mavroflow-frontend.vercel.app/signup** লিংকটি খুলুন।
2. আপনার নাম, ইমেইল, পাসওয়ার্ড এবং **ব্যবসার নাম** (ঐচ্ছিক—লিখলে সাথে সাথে আপনার ওয়ার্কস্পেস তৈরি হয়ে যাবে!) দিন।
3. ড্যাশবোর্ডে ঢুকে **"Start in 1 click"** কার্ড থেকে যেকোনো একটিতে ক্লিক করুন (*Order Collector*, *FAQ Helper*, বা *Social DM Reply*)।
4. Step 3-এ নিজের ব্যবসার তথ্য লিখুন—চাইলে **Insert sample example** বাটনে ক্লিক করে নমুনা দেখে নিতে পারেন।
5. উপরের যেকোনো স্টেপ বাটনে ক্লিক করে সরাসরি সেই ধাপে যান, Step 6-এ সহজ ভাষায় পুরো প্ল্যান রিভিউ করে **Mark Ready for Testing** বাটনে ক্লিক করুন। সবকিছু নিজে থেকেই সেভ হয়!

> **সততার নোট:** বর্তমানে **Phase 4** লাইভ আছে। এখানে আপনি বাস্তব অ্যাকাউন্ট, প্রাইভেট ওয়ার্কস্পেস, ১২টি টেমপ্লেট, Guided Builder (Steps 1–7), Describe Mode, **Rule-Based Execution Engine**, ভার্সন হিস্ট্রি এবং **Step 7 Interactive Test Simulator** (ইংরেজি ও বাংলায় টেস্ট চ্যাট!) ব্যবহার করতে পারবেন। ওয়েবসাইট চ্যাট উইজেট **Phase 5**-এ, লোকাল AI (Ollama + PDF/CSV/Excel) **Phase 6**-এ, এবং Facebook/Instagram/WhatsApp/Email ইন্টিগ্রেশন **Phase 7–8**-এ আসবে। কোনো পেইড AI API বাধ্যতামূলক নয়।

### ২. লাইভ প্রোডাকশন কীভাবে চলছে (বিনামূল্যের সহজ আর্কিটেকচার)
- **ওয়েবসাইট (Frontend):** Vercel (`https://mavroflow-frontend.vercel.app`)
- **API সার্ভার (Backend):** Vercel FastAPI (`https://mavroflow-backend.vercel.app`)
- **ডাটাবেস (Database):** স্থায়ী (Claimed) Neon Lakebase PostgreSQL (`FORCE Row-Level Security` চালু)
- **সোর্স কোড:** GitHub (`https://github.com/rakibhasanshuvo712-hub/mavroflow-saas-maker`)

### ৩. নিজের কম্পিউটারে চালানোর সবচেয়ে সহজ নিয়ম
- **Docker থাকলে:** `docker compose up --build` (এক কমান্ডেই PostgreSQL + Redis + Backend + Frontend চালু!)
- **Docker না থাকলে:** উপরের **Option B** কমান্ডগুলো চালান (`backend/.env`-এ লোকাল SQLite স্বয়ংক্রিয়ভাবে কাজ করবে)।

### ৪. কোড আপডেট, টেস্ট ও ডিপ্লয় করার সহজ চেকলিস্ট
প্রতিবার নতুন কোনো ফিচার যোগ করার পর:
1. **Backend টেস্ট:** `cd backend && uv run ruff check app tests && uv run pytest -v`
2. **Frontend টেস্ট:** `cd frontend && npm run typecheck && npm run lint && npm run test && npm run build`
3. **GitHub-এ পুশ:**
   ```bash
   git add .
   git commit -m "Describe your change"
   git push origin main
   ```
4. **Vercel ডিপ্লয়:**
   - Backend: `cd backend && vercel --prod --yes`
   - Frontend: `cd frontend && vercel --prod --yes`
5. **লাইভ QA টেস্ট:** `cd backend && uv run python tests/qa_live_smoke.py`

### ৫. MavroFlow দিয়ে কীভাবে ব্যবসা / SaaS প্ল্যান করবেন
- **Free / Starter প্ল্যান:** সীমিত ওয়ার্কস্পেস ও **Rule Mode** অটোমেশন (AI খরচ ০)।
- **Growth / Pro প্ল্যান:** **Local AI Mode (Ollama + RAG)**, Website Chat Widget, এবং Messenger/Instagram/WhatsApp ইন্টিগ্রেশন।
- **Agency প্ল্যান:** একাধিক ক্লায়েন্ট ওয়ার্কস্পেস, টিম মেম্বার ও রোল ম্যানেজমেন্ট।
- **গুরুত্বপূর্ণ:** Phase 9-এ **আসল পেমেন্ট গেটওয়ে** (Stripe / SSLCommerz / bKash) যুক্ত না করা পর্যন্ত কোনো ফেক পেমেন্ট পেজ চালু করবেন না।
