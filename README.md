# BhashaBridge

**Understand the concept. Bridge the language gap.**

BhashaBridge is a multilingual diagnostic learning application for students who understand STEM concepts in their comfort language (**English**, **हिन्दी**, or **Hinglish**) yet struggle with English technical terminology. Instead of treating a wrong English term as a conceptual failure, BhashaBridge locks the learner's reasoning response and assesses **conceptual understanding** and **English terminology** on two independent axes.

## GHCI 2027 Round 2 — Submission

**Problem Statement 2 — Accessible Learning**  
**Team:** Codebreakers · **Project:** BhashaBridge  
**Theme:** Human-Centered AI: Solving for Scale, Solving for All

BhashaBridge addresses the Accessible Learning challenge by using GenAI to distinguish language barriers from STEM conceptual gaps and deliver personalized multilingual learning support.

- **[Watch the prototype demonstration (4:45, MP4)](https://drive.google.com/file/d/1JQ17F1FwGDifltNquCSAmoFUhvqsup92/view?usp=drive_link)** — 69.75 MB; viewable by anyone with the link.
- **[Download the final presentation (PPTX)](submission/BhashaBridge_GHCI2027_Final_Submission.pptx)** — 12 slides, Team Codebreakers.
- **[View the final presentation (PDF)](submission/BhashaBridge_GHCI2027_Final_Submission.pdf)** — same 12 slides, with clickable links.
- **Review the prototype locally:** `/offline-demo` covers all 12 subject/language combinations without provider calls.
- **Code release:** `6828ba0` on `main`; subsequent submission-only documentation and presentation updates do not change the prototype.

The video and presentation show scripted prototype evidence, not measured student learning outcomes. The current scope and next validation steps are described below.

---

## Problem, Target Learners & Differentiator

- **Problem:** Many bilingual and multilingual STEM learners grasp core scientific relationships in their home/comfort language but lose credit on English-medium assessments due to unfamiliar technical vocabulary.
- **Target learners:** High-school and early undergraduate students comfortable explaining reasoning in English, Hindi (Devanagari), or Hinglish.
- **Core differentiator:** Two-axis diagnostic separation (**Concept** `0–2` vs **Terminology** `0–2`, independently nullable) backed by locked learner answers, verbatim source-grounded verification, unified deterministic question construction across all 4 predefined subjects, and learner-chosen differentiated support.

---

## The Learning Workflow

1. **BridgeCheck (Baseline):** Learners predict and explain their reasoning in English, Hindi (Devanagari), or Hinglish. Their explanation is locked **before** the separate English terminology question is revealed. When reasoning is incomplete, the engine legitimately requests **optional clarification** rather than guessing.
2. **Targeted Support (Learner-Selected):**
   - **TermBridge:** Recall-before-reveal vocabulary practice connecting the learner's own words to the English technical term with localized contrast feedback (zero LLM calls).
   - **PersonaClass:** Differentiated guided explanations in **Story Mode**, **Labelled Visual Mode** (including teaching-only interactive SVG simulations for Osmosis & Derivatives, plus localized Physics closed-circuit and Chemistry stoichiometry SVGs), or **Step-by-Step Mode** with per-format progress preservation.
   - **SourceTrace:** Independent, verbatim passage verification separating authored demo material from learner-uploaded sources.
3. **BridgeBack (Independent Transfer):** A fresh, scientifically distinct scenario tests the same concept without showing earlier answers, scores, or lessons.
4. **Learning Insights & BridgeReport:** A summary-first, collapsible comparison showing separate nullable Concept and Terminology scores (`0–2` or `Not assessed`), outcome transitions, uncertainty caveats, subject-specific next-step recommendations, and a **3-page A4 `BridgeReport` PDF** export.

---

## Subject Coverage & QA History

| Subject | Concept ID | Scenario | Runtime Status | Offline `/offline-demo` | Historical live QA (Scripted) |
|---|---|---|---|---|---|
| **Biology** | `osmosis` | `Gradient` | **Active** | **`GO`** (EN / HI / Hinglish) | **`PASS`** · `A1` `bio-hi` (**diagnostic-only** · `2/0 LIKELY_LANGUAGE_GAP` · `70e20a5b`) |
| **Mathematics** | `derivative` | `Motion` | **Active** | **`GO`** (EN / HI / Hinglish) | **`PASS`** · `B1` `math-hinglish` (**full end-to-end** · `0/0 → 2/2` + Insights + PDF · `dfca44f8`) |
| **Chemistry** | `limiting_reactant` | `Reaction` | **Dev/test opt-in only** (`BRIDGE_ENABLE_LIMITING_REACTANT=1`) · *NOT production-approved* | **`GO`** (EN / HI / Hinglish) | **`PASS`** · `C4` `en-first` (**full end-to-end** · `2/0 → 2/2` + Insights · `bd97ba2e`) |
| **Physics** | `ohms_law` | `Circuit` | **Dev/test opt-in only** (`BRIDGE_ENABLE_OHMS_LAW=1`) · *NOT production-approved* | **`GO`** (EN / HI / Hinglish) | **`NO-GO`** · `C1` `en-voltage` (upstream stalls at earlier checkpoints; later formal runs stopped at clarification) |

**Latest formal live regression:** Biology `A1` diagnostic-only and Chemistry `C4` full journey passed at earlier repair checkpoints. Mathematics `B1` and Physics `C1` subsequently stopped at clarification; manual successful journeys are illustrative evidence, not formal acceptance. No production expansion is claimed.

Frontend visibility and `/api/material` POST authorization both consume server-resolved capability flags in [`apps/web/app/learn/flags.ts`](apps/web/app/learn/flags.ts) (`import "server-only"`, fail-closed on missing, staging, production, Render, Vercel, or Fly environments).

---

## Verified Metrics *(Scripted QA — NOT Human Learner Outcomes)*

> [!NOTE]
> All diagnostic scores (`0/0 → 2/2`, `2/0 → 2/2`) below come from **deterministic synthetic QA scenarios**, **not** real student learning-gain studies. No human learner pilot has been conducted yet.

- **Release candidate regression:** **1,483 backend tests passed** (Phase 6S.5), **122 production browser tests passed, 6 live tests skipped** (Phase 6S.4), with **20/20** tested three-page A4 reports. Earlier checkpoints: **`1,316`** backend passes (`5G.3B`), **`296/296`** deterministic construction & QA suite passes (`5F.7B`/`5F.7C`), **`12/12`** `/offline-demo` subject × language combinations, **`32/32`** real Physics/Chemistry pool probes.
- **UI/UX:** **`52.4%`** reduction in default collapsed mobile (`390px`) Learning Insights height (`5E.7A`); `44–48px` mobile touch targets; exact **3-page A4 `BridgeReport` PDFs**.
- **Historical authorized live Gemini QA (three accepted cases at the original freeze checkpoint, not current cross-subject acceptance):**

| Case | Scope | Model | Gen / `countTokens` | Auto-Retries | Tokens (in / out) | Summed Latency | Reserved Cost |
|---|---|---|---:|---:|---:|---:|---:|
| **`A1`** (`bio-hi`) | **Diagnostic-only** | `gemini-3.1-flash-lite` | `6` / `6` | `1× 504` | `2,735` / `325` | `27,562 ms` | `$0.03072` |
| **`B1`** (`math-hinglish`) | **Full end-to-end** | `gemini-3.5-flash-lite` | `12` / `12` | `1× 503` | `6,496` / `664` | `49,795 ms` | `$0.0909312` |
| **`C4`** (`en-first`) | **Full end-to-end** | `gemini-3.1-flash-lite` | `8` / `8` | `1× 503`, `1× 504` | `6,186` / `460` | `51,516 ms` | `$0.04096` |

---

## Architecture, GenAI Data Flow & Privacy

```mermaid
flowchart LR
  Browser["Browser (EN / HI / Hinglish)"] --> Web["Next.js 16 App (apps/web)"]
  Web -->|"Private gateway + HMAC mode check"| API["FastAPI Service (apps/api)"]
  API --> Store["In-Memory Store (dev) / PostgreSQL (hosted)"]
  API -.->|"Optional, server-only (disabled in restricted staging)"| Gemini["Gemini API (google-genai)"]
  Web --> Offline["/offline-demo (4 subjects × 3 languages, MockProvider)"]
```

- **Frontend (`apps/web`):** Next.js `16.5`, React `19`, TypeScript `5.9`, Tailwind CSS `4`, Radix UI primitives, KaTeX math rendering, Lucide icons, `Plus Jakarta Sans Variable` & `Noto Sans Devanagari Variable`.
- **Backend (`apps/api`):** Python `3.12+`, FastAPI, Pydantic strict models, concept adapter registry, deterministic scientific/claim validators, `pypdf` ingestion, and pluggable `Memory` / PostgreSQL storage.
- **GenAI components (bounded & server-only):**
  - **Deterministic construction (`5F.7B`)** builds validated baseline/transfer scenarios and MCQ choices locally for all 4 predefined demo subjects.
  - **Gemini API (`google-genai`)** performs independent `Review`, `Translation` (`hi`/`hinglish`), localization `Review`, verbatim-grounded `Semantics` / `Recognition` evidence extraction (with `SpanRepair` for copying errors only), and `Plan` selection (`setting` / `emphasis`) for `PersonaClass`.
  - Every `evaluate` call verifies exact source grounding, active-assertion consistency, and misconception allowlists before awarding credit.
- **Privacy & security:** Server-side `BRIDGE_GATEWAY_TOKEN` authentication, restricted staging mode (`BRIDGE_RESTRICTED_DEMO=1`) with per-request HMAC `/internal/mode` verification, no database or Gemini credentials in the browser or web process, anonymous/synthetic sessions with no PII, and sanitized QA logs excluding raw learner answers, prompts, and secrets.

---

## Quick Start (Local, Windows PowerShell)

**Prerequisites:** Python `3.12+`, Node.js, npm, and Windows PowerShell.

For a fresh checkout, install dependencies once before starting the demo (no Gemini key or database required):

```powershell
git clone https://github.com/spsneh07/Bhashabridge.git
Set-Location Bhashabridge
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r apps\api\requirements.txt
Push-Location apps\web
npm.cmd ci
Pop-Location
```

Run the commands below from the repository root unless otherwise noted.

### 1. Recommended — Provider-Free Local Demo (`/offline-demo`)

Starts both FastAPI (`127.0.0.1:8001`) and Next.js (`127.0.0.1:3000`) with volatile in-memory storage, strips hosted DB and Gemini keys from child processes, and shares an ephemeral random `BRIDGE_GATEWAY_TOKEN`:

```powershell
.\scripts\start-local.ps1
```

For local performance checks, run `.\scripts\start-local.ps1 -Production`. This runs `npm run build` and `npm run start` with the same in-memory API. Stop any other Next.js process using this checkout first. The production launcher checks for web dotenv files because Next.js would load them after the launcher strips credentials. Add `-EnableCandidateSubjects` for the local candidate profile or `-SelfTest` to check setup, recovery and deletion and exit. The separate `-Live` opt-in also works with this build mode.

```powershell
# Production build/start (provider-free, in-memory)
.\scripts\start-local.ps1 -Production

# With candidate subjects and automated setup/recovery/deletion self-test
.\scripts\start-local.ps1 -Production -EnableCandidateSubjects -SelfTest
```

Open **`http://127.0.0.1:3000/offline-demo`** to explore the full **4-subject × 3-language** synthetic walkthrough (`BridgeCheck → Intervention → BridgeBack → Learning Insights → 3-page BridgeReport PDF`) with **zero provider calls and zero database setup**.

- Physics and Chemistry are clearly badged **Offline accepted · Not production-approved**.
- Every stage displays the persistent **`OFFLINE SYNTHETIC DEMO — NOT A LIVE RESULT`** banner.

### 2. Optional — Interactive Mock Mode & Live Evaluation (`/learn`)

For live Gemini evaluation (authorized only; passes credentials **only** to FastAPI):

```powershell
.\scripts\start-local.ps1 -Live
# Optional model override (default: gemini-3.1-flash-lite):
.\scripts\start-local.ps1 -Live -GeminiModel gemini-3.1-flash-lite
```

Discovers `.env` files in `apps/api/.env`, `.env`, or sibling `../BhashaBridge/(apps/api/).env` and loads only `GEMINI_API_KEY`, `GOOGLE_API_KEY`, and `GEMINI_MODEL`.

> [!WARNING]
> Do **not** run live QA scripts without explicit owner authorization and verified billing terms. See [`docs/BOUNDED_LIVE_QA.md`](docs/BOUNDED_LIVE_QA.md).

### 3. Manual Setup & Environment Variables (No Secrets)

1. **API (`apps/api`):** Copy `apps/api/.env.example`, set `BRIDGE_ENV=development`, and leave `BRIDGE_RUNTIME_DB_URL` unset for in-memory storage. Optional local-only candidate opt-ins: `BRIDGE_ENABLE_OHMS_LAW=1`, `BRIDGE_ENABLE_LIMITING_REACTANT=1`.
2. **Web (`apps/web`):** Set `API_BASE_URL=http://127.0.0.1:8001` and a matching local `BRIDGE_GATEWAY_TOKEN` (`≥32` random chars) in `apps/web/.env.local`. Never place database or Gemini credentials in the web project.
3. **Run:**
   ```powershell
   # Terminal 1 — API
   Set-Location apps\api
   ..\..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001

   # Terminal 2 — Web
   Set-Location apps\web
   npm.cmd ci
   npm.cmd run dev -- --hostname 127.0.0.1 --port 3000
   ```

---

## Testing & Verification

```powershell
# Focused deterministic construction & QA safeguard suite (from apps/api)
..\..\.venv\Scripts\python.exe -m pytest tests\test_phase5f7b_deterministic.py tests\test_qa_budget.py tests\test_qa_counter.py tests\test_grounding_contract.py tests\test_ohms_law.py tests\test_limiting_reactant.py -q

# Full backend test suite (from apps/api)
..\..\.venv\Scripts\python.exe -m pytest -q

# Frontend typecheck, lint, and production build (from apps/web)
npm.cmd run typecheck
npm.cmd run lint
npm.cmd run build

# Offline Playwright checks (against local server, from apps/web)
$env:PLAYWRIGHT_BASE_URL = 'http://127.0.0.1:3000'
npx.cmd playwright test tests\offline-demo.spec.ts tests\lesson.spec.ts tests\path.spec.ts tests\profile.spec.ts

# Stage 2C offline mock rehearsal (from repo root)
.\.venv\Scripts\python.exe scripts\stage2c_journey_qa.py --mock-verify
```

All `.env*` files (except `.env.example`) and `.runtime/` artifacts remain gitignored.

---

## Project Layout

```text
apps/
  api/                  FastAPI diagnostic API, adapters, validators, storage, pytest suite
  web/                  Next.js 16 frontend (/learn, /offline-demo, /pilot, Playwright tests)
db/                     PostgreSQL schema migrations (001–003)
deploy/                 Single-VM restricted staging templates & release manifest verifier
docs/                   Architecture, contracts, educator review packets, runbooks, progress log
scripts/                Local launchers, mock QA API, bounded live QA harness, verification scripts
```

---

## Key Documentation

| Document | Purpose |
|---|---|
| [`docs/PROGRESS.md`](docs/PROGRESS.md) | Chronological milestone & verification log |
| [`docs/BUGS.md`](docs/BUGS.md) | Issue tracker, closures, and open blockers (`BUG-004`) |
| [`docs/ADAPTER_CONTRACT.md`](docs/ADAPTER_CONTRACT.md) | Scientific concept adapter contract & subject activation status |
| [`docs/OFFLINE_SYNTHETIC_DEMO.md`](docs/OFFLINE_SYNTHETIC_DEMO.md) | 4-subject × 3-language stateless walkthrough guide |
| [`docs/BOUNDED_LIVE_QA.md`](docs/BOUNDED_LIVE_QA.md) | Per-case bounded live Gemini QA protocol & cost caps |
| [`docs/RESTRICTED_STAGING.md`](docs/RESTRICTED_STAGING.md) | Provider-free restricted staging configuration & ingress checklist |
| [`docs/PHASE4H1.md`](docs/PHASE4H1.md) & [`docs/PHASE4G.md`](docs/PHASE4G.md) | Hosted PostgreSQL TLS, RLS, expiry/purge, and recovery runbooks |
| [`docs/OHMS_LAW_EDUCATOR_REVIEW.md`](docs/OHMS_LAW_EDUCATOR_REVIEW.md) | Physics educator sign-off packet (pending) |
| [`docs/LIMITING_REACTANT_EDUCATOR_REVIEW.md`](docs/LIMITING_REACTANT_EDUCATOR_REVIEW.md) | Chemistry educator sign-off packet (pending) |
| [`docs/MVP_ACCEPTANCE_CROSSWALK.md`](docs/MVP_ACCEPTANCE_CROSSWALK.md) | A1–A13 acceptance criteria crosswalk |

---

## Roadmap: Educator Review, Validation & Deployment

1. **`BUG-004` (open):** Upstream Gemini provider reliability (`503`/`504`/`read_timeout`). Bounded retries, locked-answer recovery and fail-fast aborts mitigate this risk. Further live verification is pending.
2. **Educator sign-off (pending):** All authored demo packs (`osmosis`, `derivative`, `ohms_law`, `limiting_reactant`) await qualified educator review before production activation.
3. **Human learner pilot (not yet conducted):** Next: consented learner usability and transfer evaluation. Current evidence is synthetic QA only.
4. **Candidate subject gates:** Physics and Chemistry remain dev/test opt-in only.
5. **Licensing:** Public source access is provided for review. A license decision remains with the team.
