# Offline synthetic demo

The separate `/offline-demo` entry demonstrates BridgeCheck, a fixed
intervention, BridgeBack, and Learning Insights using only the osmosis
synthetic fixture and deterministic `MockProvider`. Every stage keeps the
visible label **OFFLINE SYNTHETIC DEMO — NOT A LIVE RESULT**. This is a
pre-scripted product walkthrough, not learner assessment, provider
qualification, or a live-to-demo fallback.

## Run locally

Start the API in one PowerShell terminal. These environment changes apply only
to that terminal and ensure the demo starts with in-memory storage and no
Gemini credential:

```powershell
Set-Location 'D:\BhashaBridge\BhashaBridge\apps\api'
Remove-Item Env:SUPABASE_DB_URL -ErrorAction SilentlyContinue
Remove-Item Env:GEMINI_API_KEY -ErrorAction SilentlyContinue
Remove-Item Env:GOOGLE_API_KEY -ErrorAction SilentlyContinue
Remove-Item Env:BRIDGE_GATEWAY_TOKEN -ErrorAction SilentlyContinue
& '..\..\.venv\Scripts\python.exe' -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

In a second terminal, start the web app with its API target pinned locally:

```powershell
Set-Location 'D:\BhashaBridge\BhashaBridge\apps\web'
Remove-Item Env:GEMINI_API_KEY,Env:GOOGLE_API_KEY,Env:BRIDGE_GATEWAY_TOKEN -ErrorAction SilentlyContinue
$env:API_BASE_URL = 'http://127.0.0.1:8001'
npm.cmd run dev -- --hostname 127.0.0.1
```

Open `http://127.0.0.1:3000/offline-demo`, or select **Offline Synthetic
Demo** on the home page. Stop both local processes when finished.

## Scope and limitations

- The API accepts a bodyless GET and returns fixed synthetic examples. It calls
  only `MockProvider` and the existing deterministic `assess` validators.
- The intervention is a fixed Story Mode fixture. Learning Insights uses the
  existing synthetic `complete` example. No answer form or learner data is
  accepted or collected.
- The endpoint does not call Gemini, create a learner/session record, write to
  hosted storage, or change production validators, routes, or scoring. The
  local run command explicitly unsets the hosted database URL and Gemini
  credential.
- The Next.js proxy sends only a no-store GET to `API_BASE_URL` and forwards
  the configured server-side gateway token when present. Keep `API_BASE_URL`
  on loopback for this local walkthrough.
- If the fixture service is unavailable or invalid, the page displays an
  error and offers only a synthetic-fixture retry. It never redirects or
  falls back to `/learn`, `/learn?demo=1`, or a live provider.
- This single osmosis example does not validate multilingual behavior,
  provider availability, learner outcomes, persistence, or production
  operations. The worked example and reflection are fixed educational copy,
  not educator-reviewed lesson content. The existing `/learn?demo=1` route is
  separate and is not the offline synthetic demo.

## Acceptance corrections at checkpoint `888a196`

### SourceTrace root cause and live-path impact

The original demo reused the production `Content` component. Its Definition,
Worked example, and Related terms buttons select a source-reference key and
then deliberately open `#citations details` (SourceTrace). The old demo gave
all three keys the same source quotation, so these controls opened the same
disclosure rather than showing distinct learning content. The shared
`Content` is also used by the live lesson route, where selecting a reference
is intended to navigate to its source passage.

The correction leaves production `Content` and its reference-navigation
behavior unchanged. The offline intervention now has its own fixed osmosis
story and separately controlled Definition, Worked example, and Related
terms panels; SourceTrace remains an independent disclosure. The live lesson
reference-control regression remains covered by `tests/lesson.spec.ts`.

The fixed explanation states the assumptions, corrects the reversed
concentration-gradient prediction, distinguishes diffusion from osmosis, and
includes a reflection about equal concentrations. The Insights view uses
synthetic-only labels, explicit outcome codes, and separate concept and
terminology scores; it does not imply saved learner activity or completion.
The stage navigation marks its current step accessibly, and the live-learning
link is explicitly separate from demo-stage navigation. The offline banner is
in normal document flow, so it remains visible without covering Insights.

### Verification and visual review

- Full backend suite: 421 passed.
- Full production-build frontend suite: 71 passed, 4 live-provider tests
  skipped. This includes offline-demo control/navigation/network tests and
  live lesson, SourceTrace, and Insights regressions.
- Frontend typecheck, lint, and production build passed.
- Browser coverage checks the persistent disclosure, all four stages, each
  learning control and SourceTrace independently, zero live API calls,
  diagnostic labels/scores, no horizontal overflow at desktop/mobile widths,
  and no banner overlap with Insights.
- Before and after desktop and mobile screenshots were captured in the
  acceptance review. No fixture, scoring, validator, API route, or dependency
  changes were made. No Gemini calls, hosted writes, deployment, or push.

## Local checkpoint

The implementation adds a distinct demo entry and stateless endpoint, reuses
the existing SourceTrace and Insights presentation, and includes browser
regressions for the four-stage walkthrough, independent controls, responsive
layout, and fail-closed behavior. The original Stage 2 report files remain
unmodified and uncommitted. The current acceptance correction is documented
in [`PROGRESS.md`](PROGRESS.md). No deployment, push, independent-provider
implementation, or live provider call is part of this checkpoint.


## Phase 5E.2 — Four-subject × three-language expansion

`/offline-demo` now supports allowlisted `?topic=` (`osmosis`, `derivative`,
`ohms_law`, `limiting_reactant`) and `?lang=` (`en`, `hi`, `hinglish`) query
parameters through both FastAPI and the Next.js proxy.

- Invalid `topic` or `lang` values fail closed with HTTP `422`.
- Omitting parameters returns the original `osmosis` / `en` fixture with full
  backward compatibility.
- Physics (`ohms_law`) and Chemistry (`limiting_reactant`) are explicitly
  badged **Offline accepted · Not production-approved**; production capability
  gates (`apps/web/app/learn/flags.ts`) and `/api/material` POST authorization
  are unchanged.
- Includes compact Subject/Language selectors, stale-response protection
  during rapid switching, one-click **Reset walkthrough**, focus/scroll
  management between stages, localized walkthrough copy, persistent synthetic
  banners, and validated 3-page A4 `BridgeReport` PDFs for Biology,
  Mathematics, Physics, and Chemistry.


## Phase 5E.4 — Correctness & usability polish

- `BridgePath` and `BridgeReport` share `offlineNextStepMessage(topic, language)`
  so next-step recommendations match the active subject and language both on
  screen and in printable 3-page A4 PDFs.
- Each subject/language combination is explicitly labeled as a separate fixed
  synthetic learner.
- Offline error messages (`unavailable` / `mismatch`) and retry controls are
  localized in EN/HI/Hinglish.
- Recorded intervention format notes dynamically display `Story Mode`,
  `Labelled Visual Mode`, or `Step-by-Step Mode`.
- Mobile touch targets (`<=700px`) meet `44–48px` minimum height across
  selectors, stage navigation, links, lesson controls, and action buttons.
