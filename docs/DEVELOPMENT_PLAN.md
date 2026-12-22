# Delivery plan | December 2026, IST

> December 18 update. [Phase 3](PHASE3.md) implemented locally. Prioritize Supabase staging and Next.js integration next. Keep December 26 functional, December 28 deployment target and December 31 hard deadline.

> Phase 2.5 is approved. Review [Phase 2.6 reliability](RELIABILITY.md) before enabling routing. Keep December 26 and 31 fixed.

Targets are end-to-end Dec 26, hosted Dec 28 and final Dec 31. Phase 1 approved. [Phase 2](PHASE2.md) is implemented locally with live verification pending.

| Date | Work | Exit gate |
|---|---|---|
| 17 | Correct Phase 0 and begin Phase 1 | Review independent application and term scoring against synthetic cases. |
| 18–19 | Review [live verification](CALIBRATION.md), original demonstrations and synthetic labels with bilingual educators. | Confirm question parity and resolve material evidence failures before lessons. |
| 20–21 | Evaluate live extraction and generation, inspect disagreements and prepare transfer tasks. | A1–A5, reviewed content and live adapter checks. |
| 22–23 | Build PersonaClass lesson variants and transfer logic, API state transitions and migrations. | A6–A8 and A12 run through API for each subject. Duplicate and stale submissions tested. |
| 24–25 | Connect minimal multilingual UI, citations, teacher controls, purge and retry. Check staging credentials, quotas and host compatibility. | A3, A9, A12, A13, refresh and error paths verified. |
| 26 | End-to-end checkpoint | Run both subjects with live scoring through reassessment across all three explanation modes and languages. |
| 27–28 | Deploy Vercel, Render and Supabase. Verify health, migrations, cookie scope, secrets, cold starts and rollback. | Hosted smoke runs for both subjects, A9–A10 and release candidate recorded by Dec 28. |
| 29 | Testing and evaluation | Run regression suite, bilingual review and failure drills. Log deviations by subject and language. |
| 30 | Final improvements | Fix high-impact errors, mobile layout, accessibility and latency. Re-run affected checks. Freeze scope. |
| 31 | Final verification and handoff | Re-run required criteria on hosted revision, archive evidence and limitations, rehearse demo, tag verified build by 18:00 IST with remaining hours for recovery. |

## Release protocol

- Check two subjects × three languages × three formats (18 combinations) using fixtures and live samples. Verify English terms, factual parity, misconception targeting and source links. Record versions, reviewer and observed results.
- Evaluation set proposal — independently label correct, partially correct, misconception and ambiguous answers per subject in each language. Compare matched translations and adjudicate disagreements before interpreting results. Keep a held-out set. Report counts, missing reviews and limitations. Synthetic agreement is not pilot evidence.
- Inject malformed JSON, invented quotes, unsupported facts, provider outage, refresh, cross-session access and duplicate POST. Any false source, exposed secret, session leak, lost baseline, forced diagnosis on ambiguous fixtures or broken required path blocks release.
- If time slips, cut decorative polish and extra content first. Preserve both subjects, all three required formats, terminology-only reinforcement, multilingual input, uncertainty and transfer.
