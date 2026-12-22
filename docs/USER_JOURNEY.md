# MavroFlow — Beginner-First User Journey

## 1. Guiding UX Promise

> *"Tell us what you want to automate. We will guide you through building it."*

Every screen follows **progressive disclosure**:
- Show **one clear goal or question** first.
- Show **simple examples and sensible defaults** right beside the choice.
- Keep **advanced controls tucked away** until explicitly opened.
- Never show a blank workflow canvas as the entry screen.

## 2. Phase 1 Onboarding & Foundation Journey (Active Now)

```mermaid
flowchart TD
    Landing["Landing Page\nPlain-language promise + examples"] --> Signup["Create Account\nName, email, password, language"]
    Landing --> Login["Sign In\nEmail + password"]
    Signup --> FirstWS["Create Your First Business Workspace\nBusiness name, type, language, timezone"]
    Login --> CheckWS{"Has a workspace?"}
    CheckWS -- "No" --> FirstWS
    CheckWS -- "Yes" --> Home["Workspace Home\nLive health, workspace info,\nreal activity log, honest phase roadmap"]
    FirstWS --> Home
    Home --> WSManage["Workspaces\nCreate, edit, switch, delete safely"]
    Home --> Account["Settings\nProfile, language, password, theme"]
    Home --> DesignSys["Design System Showcase\nUI tokens & friendly patterns"]
```

## 3. Full 8-Step Guided Automation Journey (Phases 2–8)

```mermaid
flowchart LR
    S1["1. Choose Goal\nVisual cards"] --> S2["2. Choose Channels\nWebsite / Social / Email"]
    S2 --> S3["3. Add Business Info\nDocs, URL, or manual"]
    S3 --> S4["4. Pick Capabilities\nOnly valid actions"]
    S4 --> S5["5. Set Personality\nTone, EN/BN, length"]
    S5 --> S6["6. Review Plan\nPlain-language steps"]
    S6 --> S7["7. Test Safely\nInteractive simulation"]
    S7 --> S8["8. Connect & Publish\nExplicit confirmation"]
```

### Creation Mode Decision Flow (Phases 2–3)

```mermaid
flowchart TD
    Start["Create Automation"] --> Mode{"How would you like to start?"}
    Mode -- "Recommended (Default)" --> Guided["Mode A: Guided Builder\nStep-by-step wizard"]
    Mode -- "Type it in plain words" --> Describe["Mode B: Describe What You Want\nLocal AI or template matcher"]
    Mode -- "Advanced visual layout" --> Canvas["Mode C: Visual Builder\nOptional React Flow canvas"]
    Describe --> Validate{"Draft passes\nvalidation?"}
    Validate -- "Yes" --> Review["Review & Approve Plan"]
    Validate -- "No" --> Missing["Ask for missing details\n(Never pretend draft succeeded)"]
    Missing --> Describe
    Guided --> Review
    Canvas --> Review
    Review --> Test["Interactive Test Sandbox"]
    Test --> Publish["Connect Accounts & Confirm Publish"]
```

## 4. Plain-Language Copy Dictionary

| Technical Jargon (Avoid) | MavroFlow Plain Language (Use Instead) |
| --- | --- |
| Tenant / Organization ID | Business Workspace |
| Webhook | Instant update connection |
| API Key / Token | Account connection / Secret access key |
| LLM / Model inference | AI Assistant |
| RAG / Vector embeddings | Search your business information |
| Workflow JSON / DAG | Automation steps |
| Rate limit / Retry backoff | Automatic retry when a service is busy |
| RBAC | Team member permissions |
| Session revocation / JWT | Sign out safely |
| HTTP 401 / 500 | "Please sign in again" / "Something went wrong on our side. Nothing was lost." |

## 5. UX Guardrails for Every Screen

1. **Clear Empty States:** Explain what the area is for, why it is currently empty, and the single next real action.
2. **Actionable Errors:** Say *what happened*, *why it matters*, and *how to fix it* in everyday language.
3. **Destructive Safety:** Deleting a workspace or disconnecting a channel always requires an explicit confirmation dialog naming the item.
4. **Honesty Over Decoration:** Never render disabled "pretend" analytics charts, fake connected badges, or dead buttons that do nothing.
5. **Bilingual Readiness:** Layouts avoid clipping longer Bangla (`বাংলা`) labels and load `Noto Sans Bengali` alongside the Latin UI font family.
