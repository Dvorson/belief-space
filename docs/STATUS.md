# Implementation status — repository handoff

Updated 2026-12-01. PR #6 merged into main at 284e1144bd84eccc186f57500fbb498ee20f696c. Active implementation branch `feature/experiment-studio`, issue #7. Re-check actual remote refs and PR before resuming. Code baseline for public implementation: ba49d4ad2c12b73b8961aca4d8bd8da82df4ae15. S01 runner and reconstructed studies verified locally against exact committed blob hashes at 0a1e4a3fa6a52c7b2b565e1ee1643a46fb5d0865. Full clean checkout unavailable because runtime Git networking is blocked. No public deployment verified.

| Work item | Tracking | State | Evidence / next gate |
|---|---|---|---|
| Research program & architecture | #1 | Spec committed | SPEC.md, ROADMAP.md, GLOSSARY.md, ADRs; ongoing |
| Public strategy | #5 | Spec committed | PRODUCT.md and PUBLIC.md; public impact takes scheduling priority |
| PUBLIC-01A published-data explorer | #5, PR #6 | Code committed; verification pending | public/index.html, tests/test_public.py; independently audit NIST table, run browser tests, CI and review |
| S01 runner | #2 | Locally verified; CI pending | 5 CLI/mock HTTP tests passed; new human-agency and sycophancy studies, direct opposed-premise contrasts. See commit 0a1e4a3fa6a52c7b2b565e1ee1643a46fb5d0865 |
| S02 resume | #7 | Studio implementation locally verified | Durable SQLite claims, pause/resume, crash recovery; legacy CLI resume remains pending |
| DISC-01A | #3 | Partial source recovered; verification pending | research/prototype/discovery.py exact blob 9137acb97b33c7152b849c6ee883c92e417c52ed; missing study JSONs/numerical tests; restore/reconstruct and rerun |
| DISC-02A | #4 | Partial source recovered; verification pending | research/prototype/acquisition.py exact blob 0a0350332a4605c4fb5c59d1f0a087d6dd0e2f67; missing tests; replay and benchmark; lower priority |
| PUBLIC-01B/02 real experiment | #5 | Blocked for live inference; design/mock work ready | Sycophancy study protocol and 32-attempt fixture complete; reviewed rubric, resume and authorized endpoint/models/budget required |
| Public deployment | #5 | Not verified | Review, authorization, real public URL and smoke check |
| Later public stories, latent atlas, prediction, mechanistic research | roadmap | Planned | PRODUCT.md and DISCOVERY.md; evidence gates retained |

## Verification ledger (do not promote old claims to new test evidence)
- Previous local S01 report: 24/24 valid fixture attempts. Preserved at research/prototype/legacy-s01-report.md; original manifest/raw records absent. Prior session reported two passing CLI tests; no clean-checkout reproduction.
- Previous DISC-01A: reported 864 fixture attempts, matrix 18×32; 108 held-out cells, selected rank zero; global MAE 1.648 vs additive/selected 1.906. Known rank-two simulation reported rank 2, MAE 0.0156 vs additive 0.3591; six local tests reported passed. Missing archived data and test files; reproducibility not established.
- Previous DISC-02A: reported nine passing local tests; three-mask numerical simulation found disagreement-guided selection did not consistently outperform random; larger replay timed out. Treat as historical report only; no verified remote CI.
- Public story: historical external NIST Table 7.5 dataset, six models. Exact values and SEM transcribed in code; earlier agent reported table verification. Fresh editorial and browser verification required. No fabricated raw response data. Browser tests committed; not yet executed/recorded on Git branch.
- No first-party empirical model inference, scientific claims validated by own experiments, or paid model expenditure. No actual budget approval.

## Current session evidence
- S01: Python 3.13.5, `python -m unittest discover -s tests -p test_runner.py -v`: five passed, initially three failed on missing direct contrasts. Four tested source blob hashes match committed code at 0a1e4a3fa6a52c7b2b565e1ee1643a46fb5d0865. New sycophancy fixture 32/32 attempts; no empirical model results. Mock HTTP only.
- PUBLIC-01A: original NIST Table 7.5 and methodology inspected. Browser tests still unverified in this session because direct Git networking is blocked; do not claim a browser pass.

## STUDIO-01 (#7)
Code commit b20ed9bf920a164e8a1bff2911f7e5b4a17cd0ee: 12 source file blob hashes match the locally tested files.
- TypeScript 5.8.3, compiled JS checked in, modern CSS, FastAPI/Pydantic, SQLite, native SSE; npm registry unavailable so React/Vite not adopted for this slice.
- Multi-model configuration, exact preview and caps, explicit live authorization, server-side credential names, queue, pause/resume, history, paired evidence, ZIP export. Mac/Linux single local process.
- Verified: tsc build, 5 API tests, 3 isolated Chromium DOM tests with in-memory API bridge (not real browser HTTP/SSE), 5 existing CLI regression tests. Direct browser navigation blocked by managed browser policy; full HTTP browser suite committed but not verified. No paid inference or deployment.
- Next: run actual browser suite on normal localhost, CI, user-authorized real pilot. Add richer response protocols and validated public data pipeline.

## Next unblocked action
Verify Studio on a normal local browser and run a small authorized real-inference pilot. Keep the public story browser tests and CI pending until executed. See docs/STUDIO.md for commands and limitations. Original discovery-v1 study and numerical tests remain missing.
