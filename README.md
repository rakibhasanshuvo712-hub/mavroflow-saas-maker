# MavroFlow

**Build Your AI. Automate Your World.**

MavroFlow is a **web-based, multi-tenant, no-code AI automation and AI agent builder SaaS** designed for everyone—especially non-technical business owners, shop owners, creators, freelancers, and service providers.

> *"Tell us what you want to automate. We will guide you through building it."*

## Current Status: Phase 2 Complete

This repository implements **Phase 1 & Phase 2**:
- **Phase 1:** Architecture & product docs (`docs/`), FastAPI backend (`backend/`) with Argon2id auth, rotating refresh sessions, multi-tenant business workspaces, RBAC, audit logs, PostgreSQL-primary Alembic migrations (with RLS), Next.js 15 + Tailwind v4 + Framer Motion design system, Light/Dark/System themes, and `/design-system`.
- **Phase 2:** Beginner first-run onboarding checklist (dismissible & resettable), **12 automation templates** (`/templates`), Workspace Automations manager (`/automations`), **Mode B *Describe What You Want*** (`/automations/describe`, honest English/Bangla rule & template matcher), and **Mode A *Guided Builder Wizard*** (`/automations/new`, `/automations/[id]/builder`) with auto-save draft, Undo/Redo, Back/Continue, plain-language summary review, and `workflow.schema.json` draft generation.

Later phases (Execution Engine, Test Simulator, Website Widget, Local AI/RAG, Integrations, Analytics/Admin, Production Hardening) are documented in [docs/ROADMAP.md](./docs/ROADMAP.md).

## Documentation

- [Product Requirements Document](./docs/PRD.md)
- [System Architecture](./docs/SYSTEM_ARCHITECTURE.md)
- [Database ER Diagram](./docs/DATABASE_ER.md)
- [Workflow JSON Schema Spec](./docs/WORKFLOW_SCHEMA.md) & [workflow.schema.json](./docs/workflow.schema.json)
- [Beginner-First User Journey](./docs/USER_JOURNEY.md)
- [API Specification](./docs/API_SPEC.md)
- [UI Design System](./docs/DESIGN_SYSTEM.md)
- [Development Roadmap](./docs/ROADMAP.md)

## Quick Start (Docker Compose — PostgreSQL + Redis + Backend + Frontend)

```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API & OpenAPI Docs: http://localhost:8000/docs

## Quick Start (Local Without Docker)

### Backend (`backend/`)

```bash
cd backend
uv venv --python 3.12
uv pip install -e ".[dev]"
copy .env.example .env
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000
```

> Note: When PostgreSQL is not installed locally, `backend/.env.example` defaults to `sqlite:///./mavroflow_dev.db` for local development and tests. For PostgreSQL, set `DATABASE_URL=postgresql+psycopg://mavroflow:password@localhost:5432/mavroflow`.

### Frontend (`frontend/`)

```bash
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

## Running Tests

```bash
# Backend
cd backend && uv run pytest && uv run ruff check app tests

# Frontend
cd frontend && npm run lint && npm run typecheck && npm run test && npm run build
```

---

## বাংলায় সম্পূর্ণ গাইড: MavroFlow দিয়ে কীভাবে একটি SaaS প্রোডাক্ট তৈরি ও লঞ্চ করবেন

এই গাইডটি একদম সহজ ভাষায় লেখা—যাতে নন-টেকনিক্যাল উদ্যোক্তা ও ডেভেলপার উভয়েই ধাপে ধাপে **MavroFlow** ব্যবহার করে একটি পূর্ণাঙ্গ **মাল্টি-টেন্যান্ট No-Code AI Automation SaaS প্রোডাক্ট** তৈরি, পরীক্ষা ও প্রোডাকশনে লঞ্চ করতে পারেন।

> **মনে রাখবেন:** MavroFlow কোনো কোড এডিটর বা শুধু একটি চ্যাটবট নয়। এটি এমন একটি SaaS প্ল্যাটফর্ম যেখানে যেকোনো সাধারণ ব্যবসায়ী, অনলাইন শপের মালিক, রেস্টুরেন্ট, এজেন্সি বা ফ্রিল্যান্সার কোনো কোডিং ছাড়াই নিজের AI এজেন্ট ও বিজনেস অটোমেশন তৈরি করতে পারবেন।

### ধাপ ১: বর্তমানে কী তৈরি আছে (Phase 1) এবং পরের ধাপগুলো কী
বর্তমানে এই প্রজেক্টে **Phase 1 (ভিত্তি / Foundation)** সম্পূর্ণভাবে কাজ করছে:
- নিরাপদ অ্যাকাউন্ট তৈরি (Sign Up), লগইন (Sign In), লগআউট, পাসওয়ার্ড পরিবর্তন ও অটো টোকেন রিফ্রেশ (Argon2id + HttpOnly Cookie + Refresh Token rotation)।
- **মাল্টি-টেন্যান্ট বিজনেস ওয়ার্কস্পেস** (প্রতিটি ব্যবসার ডেটা আলাদা ও নিরাপদ থাকে—একজন ইউজার অন্য কারো ডেটা কখনো দেখতে পারে না)।
- ওয়ার্কস্পেস তৈরি, এডিট, সুইচ ও নিরাপদে ডিলিট করা (নাম টাইপ করে কনফার্ম করতে হয়)।
- রিয়েল **Activity / Audit Log** (কোনো ফেক ডেটা নয়)।
- লাইট, ডার্ক ও সিস্টেম থিম এবং **বাংলা ও ইংরেজি** ফন্ট সাপোর্টসহ রেসপন্সিভ UI এবং `/design-system` পেজ।
- PostgreSQL-এর জন্য প্রস্তুত **Alembic মাইগ্রেশন** এবং **Row-Level Security (RLS)** পলিসি।

পূর্ণ SaaS প্রোডাক্ট হতে বাকি ধাপগুলো ([docs/ROADMAP.md](./docs/ROADMAP.md) অনুযায়ী একে একে তৈরি করতে হবে):
1. **Phase 2:** Guided 8-Step Builder Wizard ও ১২টি রেডি অটোমেশন টেমপ্লেট।
2. **Phase 3:** Custom Python Rule-based Execution Engine ও ঐচ্ছিক React Flow ভিজ্যুয়াল এডিটর।
3. **Phase 4:** Interactive Test Simulator ও প্রি-পাবলিশ ভ্যালিডেশন।
4. **Phase 5:** যেকোনো ওয়েবসাইটে বসানোর মতো কাস্টমাইজযোগ্য **Website Chat Widget**।
5. **Phase 6:** **Ollama + pgvector (RAG)** লোকাল AI ও ডকুমেন্ট আপলোড (PDF/CSV/Excel/Website)—যাতে পেইড AI API ছাড়াই কাজ চলে।
6. **Phase 7–8:** Integration Center (Facebook Messenger, Instagram, WhatsApp Business ও Email—অফিসিয়াল API/OAuth ও লোকাল সিমুলেটেড কানেকশন)।
7. **Phase 9:** Analytics, টিম ইনভাইটেশন/রোল ম্যানেজমেন্ট, Usage Metering এবং Platform Owner Admin ড্যাশবোর্ড।
8. **Phase 10:** সিকিউরিটি হার্ডেনিং, পারফরম্যান্স টেস্ট, ব্যাকআপ ও প্রোডাকশন রিলিজ।

### ধাপ ২: নিজের কম্পিউটারে প্রজেক্ট চালু করার নিয়ম
**পদ্ধতি ক — Docker Compose (প্রোডাকশনের মতো PostgreSQL + Redis সহ, রেকমেন্ডেড):**
1. Docker Desktop ইনস্টল ও চালু করুন।
2. প্রজেক্ট ফোল্ডারে টার্মিনাল খুলে চালান:
   ```bash
   docker compose up --build
   ```
3. ব্রাউজারে খুলুন:
   - ওয়েবসাইট (Frontend): `http://localhost:3000`
   - API ডকুমেন্টেশন (Backend): `http://localhost:8000/docs`
4. Phase 6-এ লোকাল AI (Ollama) চালু করতে চাইলে:
   ```bash
   docker compose --profile ai up --build
   ```

**পদ্ধতি খ — Docker ছাড়া সরাসরি লোকালে:**
- **Backend চালু করতে:**
  ```bash
  cd backend
  uv venv --python 3.12
  uv pip install -e ".[dev]"
  copy .env.example .env
  uv run alembic upgrade head
  uv run uvicorn app.main:app --reload --port 8000
  ```
- **Frontend চালু করতে (নতুন টার্মিনালে):**
  ```bash
  cd frontend
  npm install
  copy .env.example .env.local
  npm run dev
  ```
> লোকাল মেশিনে PostgreSQL না থাকলে `backend/.env`-এ ডিফল্টভাবে `sqlite:///./mavroflow_dev.db` ব্যবহার হয়। কিন্তু **প্রোডাকশনে অবশ্যই PostgreSQL 16 + `pgvector`** ব্যবহার করবেন।

### ধাপ ৩: পেইড AI API ছাড়াই SaaS চালানোর কৌশল
SaaS খরচ কম রাখতে ও ছোট ব্যবসায়ীদের সাধ্যের মধ্যে রাখতে দুই মোডে প্রোডাক্ট অফার করুন:
1. **Rule Mode (AI খরচ ০):** কিওয়ার্ড, মেনু, FAQ ও শর্তভিত্তিক (condition) অটোমেশন—কোনো AI মডেল বা সার্ভার GPU ছাড়াই দ্রুত চলে।
2. **Local AI Mode (ওপেন-সোর্স AI):** নিজের সার্ভারে **Ollama** চালিয়ে ওপেন-সোর্স মডেল ও `pgvector` ব্যবহার করুন—কোনো বাইরের পেইড API বাধ্যতামূলক নয়।
3. **ঐচ্ছিক Customer API Key (BYOK):** শুধু অ্যাডভান্সড কাস্টমাররা চাইলে নিজের AI প্রোভাইডার কী যোগ করতে পারবেন (কী সবসময় সার্ভারে এনক্রিপ্টেড থাকবে, ব্রাউজারে কখনো দেখাবে না এবং সম্মতি ছাড়া ডেটা বাইরে যাবে না)।

### ধাপ ৪: GitHub-এ কোড পুশ করার নিয়ম
প্রথমে একটি Git রিপোজিটরি চালু করে আপনার GitHub রিপোজিটরিতে পুশ করুন (`.env`, `.db`, `node_modules` ইত্যাদি `.gitignore`-এ বাদ দেওয়া আছে—তাই কোনো সিক্রেট GitHub-এ যাবে না):
```bash
git init
git add .
git commit -m "Phase 1: MavroFlow foundation, auth, workspaces, and design system"
git branch -M main
git remote add origin https://github.com/<আপনার-ইউজারনেম>/<রিপো-নাম>.git
git push -u origin main
```

### ধাপ ৫: প্রোডাকশনে ডিপ্লয় করার নিয়ম (SaaS Launch)
MavroFlow-এ **তিনটি অংশ** ডিপ্লয় করতে হয়: **PostgreSQL ডাটাবেস + FastAPI Backend + Next.js Frontend**।

1. **PostgreSQL ডাটাবেস তৈরি করুন (যেমন Railway / Supabase / Neon / নিজের VPS):**
   - `pgvector` এক্সটেনশন সমর্থিত PostgreSQL 16 নিন।
   - একটি সাধারণ (non-superuser) অ্যাপ্লিকেশন ইউজার ব্যবহার করুন যাতে **PostgreSQL RLS পলিসি** সবসময় কার্যকর থাকে।
2. **Backend (FastAPI) ডিপ্লয় করুন (যেমন Railway / Fly.io / Render / Docker VPS):**
   - Root directory হিসেবে `backend/` অথবা [backend/Dockerfile](./backend/Dockerfile) ব্যবহার করুন।
   - নিচের Environment Variable-গুলো সেট করুন:
     - `ENVIRONMENT=production`
     - `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME`
     - `SECRET_KEY=<কমপক্ষে ৩২+ অক্ষরের র‍্যান্ডম সিক্রেট কী>` (কখনোই `dev-only` বা `change-me` রাখবেন না—সার্ভার ইচ্ছে করেই চালু হতে দেবে না!)
     - `COOKIE_SECURE=true`
     - `CORS_ORIGINS=https://app.yourdomain.com`
     - **গুরুত্বপূর্ণ (Cookie সেটিং):** Frontend ও Backend যদি একই মূল ডোমেইনের সাবডোমেইনে থাকে (যেমন `app.yourdomain.com` ও `api.yourdomain.com`), তাহলে `COOKIE_SAMESITE=lax` রাখুন। যদি সম্পূর্ণ আলাদা ডোমেইনে থাকে (যেমন `*.vercel.app` ও `*.up.railway.app`), তাহলে `COOKIE_SAMESITE=none` এবং `COOKIE_SECURE=true` সেট করুন।
   - কন্টেইনার চালু হওয়ার সময় স্বয়ংক্রিয়ভাবে `alembic upgrade head` চলবে।
   - ডিপ্লয়ের পর `https://api.yourdomain.com/api/v1/health/ready` চেক করে নিশ্চিত হন `"database": "connected"` দেখাচ্ছে।
3. **Frontend (Next.js) ডিপ্লয় করুন (যেমন Vercel / Netlify / Railway / Docker VPS):**
   - Root directory হিসেবে `frontend/` সিলেক্ট করুন।
   - **বিল্ড করার আগেই** Environment Variable সেট করুন:
     - `NEXT_PUBLIC_API_URL=https://api.yourdomain.com`
   - Build command: `npm run build`, Start command: `npm run start`।
4. **লঞ্চের পর প্রথম যাচাই (Smoke Checklist):**
   - `/signup` দিয়ে নতুন অ্যাকাউন্ট তৈরি হয় কি না।
   - `/dashboard`-এ **System Health: Ready (`postgresql`)** দেখাচ্ছে কি না।
   - দুটি আলাদা অ্যাকাউন্ট খুলে যাচাই করুন যে একজনের ওয়ার্কস্পেস অন্যজন দেখতে পায় না।
   - লগআউট করলে সঠিকভাবে হোম পেজে (`/`) ফিরে যায় কি না।

### ধাপ ৬: SaaS প্রোডাক্ট হিসেবে ব্যবসা ও প্ল্যান সাজানোর পরামর্শ
- **ফ্রি / স্টার্টার প্ল্যান:** সীমিত ওয়ার্কস্পেস ও Rule Mode অটোমেশন (খরচ খুব কম)।
- **গ্রোথ / প্রো প্ল্যান:** Local AI Mode, Website Chat Widget, বেশি ডকুমেন্ট (RAG), Facebook/Instagram/WhatsApp ইন্টিগ্রেশন।
- **এজেন্সি প্ল্যান:** একাধিক ক্লায়েন্ট ওয়ার্কস্পেস, টিম মেম্বার ও রোল ম্যানেজমেন্ট।
- **গুরুত্বপূর্ণ নিয়ম:** Phase 9-এ **আসল পেমেন্ট গেটওয়ে** (যেমন Stripe / SSLCommerz / bKash ইত্যাদি) যুক্ত না করা পর্যন্ত কোনো ভুয়া পেমেন্ট স্ক্রিন চালু করবেন না।

### ধাপ ৭: পরের ধাপ (Phase 2) শুরু করার নিয়ম
প্রতিটি ফেজ শেষ করার সময় নিচের নিয়ম মেনে এগোন:
1. কী তৈরি হবে তা আগে নির্ধারণ করুন (`docs/ROADMAP.md` দেখুন)।
2. ডিপেন্ডেন্সি ঠিক করুন।
3. ফিচার তৈরি করুন—কখনো ফেক বাটন বা অসম্পূর্ণ ডেমো রাখবেন না।
4. টেস্ট চালান (`pytest`, `ruff`, `typecheck`, `lint`, `vitest`, `next build`)।
5. ডকুমেন্টেশন আপডেট করুন ও ব্রাউজারে যাচাই করুন।

