# MavroFlow — UI Design System

## 1. Design Philosophy

MavroFlow should feel like a **friendly, trustworthy guide**—not an intimidating cockpit.
- **Calm clarity:** Generous whitespace, clear visual hierarchy, one primary action per card or section.
- **Approachable warmth:** Soft slate surfaces, rounded geometry (`rounded-xl`/`rounded-2xl`), crisp cobalt-blue primary actions paired with reassuring teal accents.
- **Inclusive & Bilingual:** Typography pairs `Plus Jakarta Sans` (friendly geometric headings/UI) with `Noto Sans Bengali` so English and Bangla (`বাংলা`) render seamlessly side by side.
- **Accessible by default:** WCAG AA contrast (`>= 4.5:1` for body text), visible focus rings, keyboard-navigable dialogs, semantic landmarks, reduced-motion respect via Framer Motion `<MotionConfig reducedMotion="user">`.

## 2. Color Tokens (CSS Variables — Light & Dark)

| Token | Light Theme | Dark Theme | Usage |
| --- | --- | --- | --- |
| `--background` | `#F8FAFC` | `#0B1120` | Main page canvas |
| `--surface` | `#FFFFFF` | `#111A2E` | Cards, panels, modals |
| `--surface-muted` | `#F1F5F9` | `#17223B` | Secondary areas, inputs, hover fills |
| `--foreground` | `#0F172A` | `#F1F5F9` | Primary readable text |
| `--muted-foreground` | `#475569` | `#94A3B8` | Supporting descriptions (AA compliant) |
| `--border` | `#E2E8F0` | `#24324F` | Soft hairlines and card borders |
| `--primary` | `#2563EB` | `#3B82F6` | Primary CTAs, active navigation, focus rings |
| `--primary-hover` | `#1D4ED8` | `#60A5FA` | Primary hover state |
| `--primary-foreground` | `#FFFFFF` | `#0B1120` | Text on primary button |
| `--accent` | `#0D9488` | `#2DD4BF` | Positive status, live checks, friendly highlights |
| `--accent-soft` | `#CCFBF1` | `#103235` | Soft teal badge/info backgrounds |
| `--success` | `#15803D` | `#4ADE80` | Connected / healthy / saved feedback |
| `--warning` | `#B45309` | `#FBBF24` | Caution / upcoming / needs setup |
| `--danger` | `#BE123C` | `#FB7185` | Errors and destructive actions |

## 3. Typography & Spacing

- **Font Stack:** `var(--font-plus-jakarta), var(--font-noto-bengali), system-ui, sans-serif`
- **Scale:**
  - Page Display: `text-3xl sm:text-4xl font-bold tracking-tight`
  - Page Title: `text-2xl font-bold tracking-tight`
  - Card Title: `text-lg font-semibold`
  - Body: `text-sm sm:text-base leading-relaxed`
  - Helper / Caption: `text-xs leading-normal text-muted-foreground`
- **Radius:** Buttons & inputs `rounded-xl` (`12px`), Cards `rounded-2xl` (`16px`), Pills/Badges `rounded-full`.
- **Spacing Grid:** `4px` base unit; standard card padding `p-5` / `p-6`; page section gap `space-y-6`.

## 4. Motion Principles (Framer Motion)

- Always wrap the app in `<MotionConfig reducedMotion="user">`.
- Keep transitions brisk and reassuring (`0.18s–0.32s`, ease `[0.22, 1, 0.36, 1]`).
- Use subtle vertical lift (`y: 12 -> 0`) on page entrances and spring-free fades on dialogs so nothing feels bouncy or distracting.

## 5. Core Component Inventory (Phase 1)

Implemented cleanly in `frontend/src/components/ui/`:
- `Button` (variants: `primary`, `secondary`, `outline`, `ghost`, `danger`; sizes: `sm`, `md`, `lg`, `icon`; built-in `loading` spinner)
- `Card` (`Card`, `CardHeader`, `CardTitle`, `CardDescription`, `CardContent`, `CardFooter`)
- `Input`, `Textarea`, `Select`, `Label` (accessible error & helper text association via `aria-describedby` / `aria-invalid`)
- `Badge` (variants: `default`, `primary`, `accent`, `success`, `warning`, `danger`, `neutral`)
- `Alert` (plain-language feedback banners for `info`, `success`, `warning`, `danger`)
- `Dialog` (focus-trapped accessible confirmation & creation modals via Radix/native portal pattern)
- `EmptyState` (friendly icon, plain explanation, optional single real action)
- `StepProgressPreview` (reusable step progress indicator ready for Phase 2's 8-step Guided Builder)
- `ThemeToggle` (Light / Dark / System switcher persisted to `localStorage` and synced to user preferences when signed in)
- `WorkspaceSwitcher` (quick dropdown to switch active business workspace or create a new one)

All components are showcased live at `/design-system`.

## 6. Explicit Anti-Patterns to Avoid

- Never overload a dashboard with dense tables, raw JSON, or terminal styling.
- Never show unlabeled icon-only buttons for key user flows.
- Never ship fake/non-functional buttons or placeholder numbers presented as real stats.
- Never hide critical validation errors behind generic toast popups that disappear too quickly.
