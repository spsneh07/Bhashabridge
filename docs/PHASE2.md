# Phase 2 | local diagnostic API

> [Phase 3](PHASE3.md) extends the /v2 API with learner-selected support, reassessment, progress restoration, optional skip, deletion and PostgreSQL storage.

> Historical implementation notes. [Phase 2.6](RELIABILITY.md) supersedes the live evidence, repair and routing contract.

Run from the Git root with Python 3.12 and uv. Skip environment creation if .venv exists.

    uv venv --python 3.12
    uv pip install -r apps/api/requirements.txt
    Set-Location apps/api
    ../../.venv/Scripts/python.exe -m pytest -q -W error
    ../../.venv/Scripts/python.exe -m evaluation.run
    ../../.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

Open http://127.0.0.1:8000/docs. Use a single worker. Sessions disappear on restart. Set GEMINI_API_KEY in the server process environment for live work. GOOGLE_API_KEY is accepted as an alternative. Phase 2.5 verified gemini-3.1-flash-lite as the new default. GEMINI_MODEL overrides it on the server. Never place credentials in request bodies or commit them. Only explicit evaluation commands read the root .env. See [calibration](CALIBRATION.md).

## Contract

JSON except PDF multipart. Send Content-Length for POST. Treat generated keys as bearer secrets. Keep material and pair keys with the operator. Give learners only their session key. Keys are independent, expire one hour after creation and never belong in URLs. GET /health and POST /diagnose retain the Phase 1 synthetic contract. The health mode describes that legacy handler, not Gemini availability.

| Path under /v2 | Required input | Response |
|---|---|---|
| POST /materials/demo/{key} | osmosis or derivative | Material receipt |
| POST /materials/pdf | multipart field file, .pdf, application/pdf | Material receipt |
| POST /materials/text | title, text | Material receipt |
| GET /materials | X-Material-Key | id, title, origin, pages with page, page_id, excerpt_id, text |
| POST /questions | X-Material-Key and JSON concept, optional page default 1 | pair_key, generation, usage. No prompts or solutions |
| POST /sessions | X-Pair-Key and JSON mode mock or gemini, optional language en (default), hi or hinglish | session_key, state, mode |
| GET /sessions | X-Session-Key | Current safe view including finding when ready |
| POST /sessions/{action} | X-Session-Key, text object only for answers | Updated safe view |
| GET /sessions/sources | X-Session-Key after INTERVENTION_READY | Verified excerpt_id and quote |

Receipt includes material_key, document_id, title, origin, page_count. Errors include 404 unknown capability, 409 invalid transition, 411 missing length, 413 too large, 415 unsupported format, 422 invalid material/request or failed review, 502 invalid evidence and 503 unavailable service. Retry evaluate on 502/503 after resolving the cause. Never re-submit locked answers. GET current state after uncertain network completion.

## Reproducible PowerShell demonstration

    $base = 'http://127.0.0.1:8000/v2'
    $doc = Invoke-RestMethod -Method Post "$base/materials/demo/osmosis" -Body ''
    $pair = Invoke-RestMethod -Method Post "$base/questions" -Headers @{'X-Material-Key'=$doc.material_key} -ContentType application/json -Body '{"concept":"osmosis"}'
    $s = Invoke-RestMethod -Method Post "$base/sessions" -Headers @{'X-Pair-Key'=$pair.pair_key} -ContentType application/json -Body '{"mode":"mock"}'
    $headers = @{'X-Session-Key'=$s.session_key}
    function Invoke-AssessmentStep($action, $answer) {
        [byte[]]$body = if ($null -ne $answer) { [Text.Encoding]::UTF8.GetBytes((@{text=$answer} | ConvertTo-Json)) } else { [byte[]]@() }
        Invoke-RestMethod -Method Post "$base/sessions/$action" -Headers $headers -ContentType application/json -Body $body
    }
    Invoke-AssessmentStep start
    Invoke-AssessmentStep application 'A se B paani jayega kyunki B mein sugar zyada hai.'
    Invoke-AssessmentStep reveal
    Invoke-AssessmentStep terminology 'evaporation'
    Invoke-AssessmentStep evaluate
    Invoke-AssessmentStep continue
    Invoke-RestMethod "$base/sessions/sources" -Headers $headers

Expected route LIKELY_LANGUAGE_GAP → term_only. English equivalent “Water moves from A to B because B has more sugar.” and Hindi “पानी A से B जाएगा क्योंकि B में चीनी अधिक है।” are in the mock. For mathematics select derivative twice and use “2t at 3 gives 6 m/s” and “derivative”. Arbitrary wording requires live inference. Mock is deliberately restricted to predefined pairs.

## Transitions

| From | Action | To |
|---|---|---|
| MATERIAL_READY | start | APPLICATION_PENDING |
| APPLICATION_PENDING | application with text | APPLICATION_SUBMITTED, immutable |
| APPLICATION_SUBMITTED | reveal | TERMINOLOGY_PENDING |
| TERMINOLOGY_PENDING | terminology with text | TERMINOLOGY_SUBMITTED |
| TERMINOLOGY_SUBMITTED | evaluate | DIAGNOSIS_READY or stay locked on failure |
| DIAGNOSIS_READY | continue | CLARIFICATION_PENDING if a question remains, else INTERVENTION_READY |
| CLARIFICATION_PENDING | clarification with text once | TERMINOLOGY_SUBMITTED, evaluate again |

Clarification supplements one unresolved axis without overwriting original answers. Re-evaluate then continue. If still unclear the final recommendation is abstain. Blank submissions are permitted. One 2,000-character limit per turn.

## Evidence and source boundary

The original lessons in app/content.py are pending educator review. Predefined pairs were checked against these passages during development. PDFs are checked for type, header, maximum 5 MiB, 1–30 pages, encryption, readability and minimum text on every page. Blank or possibly scanned pages reject the whole document with a paste alternative. Never OCR. NFC normalization retains line breaks and internal spacing. Raw PDF bytes or normalized pasted text determine SHA-256 identity. Physical page plus normalized text digest identifies excerpts. Section selection uses exactly one page (12,000-character generation cap, 80,000 total). A paste is one section. Preview before use, especially math symbols and Devanagari.

For uploaded material the official google-genai client requests a strict Pair. Exact contiguous quotation, document/page binding, English term presence, obvious leakage and suspicious instruction patterns are checked. A separate structured review checks factual support and independence. Uncertain pairs are withheld. The same model can repeat errors. Review the material manually before classroom use. Exact quotation confirms provenance only.

Per-axis requests receive separate answers, relevant criteria and a single source span. Validate source ID, verbatim spans and known error IDs before deterministic scoring. SDK request timeout 20 seconds, up to two attempts for configured transient errors. Usage contains model, provider, latency and available total tokens. Keep only recent session call metrics. Never log answers, keys or SDK payloads. Do not silently substitute mock. The application does not expose a public production service.

PersonaClass input after INTERVENTION_READY is the concept ID, finding outcome, both scores, identified misconception ID and its internal description, recommendation, evidence quotations and verified source span. Add chosen language and explanation mode at lesson selection. Route term_only directly to reinforcement. Abstention must not assert a misconception. No lesson generation yet.

## Evaluation and outstanding gates

evaluation/heldout.jsonl contains 16 matched groups × English, Hindi, Romanized Hindi and Hinglish, eight groups per subject. Synthetic labels were checked against the rubric and score mappings in development. Independent educator review is pending. Use [Phase 2.5 verification](CALIBRATION.md) for the measured live baseline.

Offline run Dec 17 — 64 completed, 32 label matches, 24 concept matches, 52 term matches, 64 abstentions, zero confident errors, zero invalid outputs, 64 structurally matching source IDs, 16 consistent groups, mean local evaluation 0.0471 ms. Universal abstention makes label agreement and consistency uninformative about semantic performance. No live latency, token counts or pilot measurements. For live comparisons report failures separately and divide matches by completed cases. A lookup run cannot test AI hallucination frequency.

Before public exposure require authenticated operator/student boundaries, rate limits, isolated PDF parsing with CPU and memory limits, persistent transactional sessions, expiry cleanup, data handling review and educator validation. Current limits and heuristic injection checks are partial defenses. Memory store caps 500 records. Expired records become inaccessible and are removed on access or subsequent writes.
