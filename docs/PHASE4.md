# Phase 4A and 4B Â· 18 December 2026

Phase 3 approved for integration with the limitations in RELIABILITY.md and PHASE3.md. This local design preview covers setup only. Use synthetic material. No pilot, live Gemini calls, deployment or hosted database verification in this milestone.

## Local review

From apps/api run ../../.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001. In another PowerShell from apps/web run npm.cmd ci and npm.cmd run dev. Visit http://127.0.0.1:3000. For production checks stop dev, run npm.cmd run build then npm.cmd run start -- -H 127.0.0.1. Run npm.cmd test with both services up and Chrome installed. Tests use real materials endpoints, generate an in-memory PDF and save screenshots under the ignored .runtime/qa directory.

The default server-only API_BASE_URL is http://127.0.0.1:8001 without a trailing slash. Keep secrets out of web configuration. The material proxy accepts only same-origin multipart POSTs with bounded length and a fixed set of paths. It forwards JSON for paste, multipart for PDF and no body for demos. A receipt contains title, page count and language. The capability and language live in one-hour HttpOnly SameSite Strict cookies with Secure on HTTPS. The client locks pending submissions. A network failure can leave an unused resource until expiry. Changing materials replaces the cookie and does not delete earlier resources. In-memory resources vanish on API restart.

## Screens and next routes

- / uses a labelled illustrative comparison and a quotation from app/content.py. Avoid exposing the demo solution to anyone taking a scored baseline. Use a separate example before enabling assessment and audit all prior material previews.
- /learn and /learn?demo=1 validate sources and retain the language preference. The latter preselects biology. Only the two verified demos support guided lessons. The preview ends here.
- 4C /learn/check and /learn/resume will select a concept and page, create a pair and session, then restore from learning/progress before retrying. Keep capabilities private. Return only current prompts, enforce application lock, optional clarification and explicit live mode.
- 4D /learn/results will show separate nullable axes and voluntary choices.
- 4E /learn/termbridge and /learn/personaclass will use SourceTrace, controlled image output and restricted KaTeX. KaTeX styles are loaded now. No model HTML.
- 4F /learn/bridgeback and /learn/insights will compare both attempts. Before enabling assessment, block learning/outcomes and recommendation during active transfer in FastAPI itself. Test direct requests, cached content, sources and stale tabs. Progress hides lessons during transfer but these independent reads still disclose baseline information. Retrieve final evidence via sessions alongside progress after completion.
- 4G verify Supabase role, pooler, migration, concurrent writes, restart, expiry, scheduled purge and deletion of all resource types. Can proceed alongside 4C once configured.
- 4H verify mobile, keyboard, Hindi, provider recovery, session isolation, HTTPS proxy origin, rate limiting, privacy and both live journeys by Dec 26. Target hosting Dec 28 and finish by Dec 31.

Components use Tailwind theme tokens, locally hosted variable fonts and customized shadcn-style Radix primitives. Simple CSS transitions suffice here. Revisit Motion for assessment transitions if helpful.


## Supabase SSR setup

Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY in ignored apps/web/.env.local. Use only the publishable key here. The temporary example route was removed. See [hosted storage](HOSTED_STORAGE.md) for database verification. The Next.js proxy handles refresh via getClaims. It permits anonymous visits and does not authorize private routes. Use utils/supabase/client.ts in the browser and pass await cookies() to the server helper. FastAPI still requires a separate server-only SUPABASE_DB_URL and private migration for hosted progress.

## Phase 4C update

[BridgeCheck](PHASE4C.md) supersedes the setup-only preview, cookie description and bare Uvicorn startup above. Use scripts/start-check.ps1 and the matching private gateway configuration.
