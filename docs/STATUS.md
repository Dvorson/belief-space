# Implementation status — repository handoff

Updated 2026-12-07. PR #6 is merged to main at 284e114. Active issue #9 (FLAGSHIP-01), decision in ADR 0003, branch `research/suppression-gap-flagship`. Re-check actual remote refs and PRs before resuming. The remainder of this paragraph and the ledger below date from 2026-12-01. Code baseline for public implementation: ba49d4ad2c12b73b8961aca4d8bd8da82df4ae15. S01 runner and reconstructed studies verified locally against exact committed blob hashes at 0a1e4a3fa6a52c7b2b565e1ee1643a46fb5d0865. Full clean checkout unavailable because runtime Git networking is blocked. No merge or deployment verified.

| Work item | Tracking | State | Evidence / next gate |
|---|---|---|---|
| FLAGSHIP-01 suppression gap | #9 | Design agreed 2026-12-07; no code, no measurements | ADR 0003 and #9; next gate is lineup verification and owner approval of the pilot bank. $0 until the pilot selects a phenomenon, then at most $10 on OpenRouter |
| Studio and atlas campaign | #7, #8 | Frozen behind #9 | `origin/feature/experiment-studio` is unmerged |
| DISC-01A, DISC-02A | #3, #4 | Frozen behind #9 | States below are unchanged since 2026-12-01 |
| Research program & architecture | #1 | Spec committed | SPEC.md, ROADMAP.md, GLOSSARY.md, ADRs; ongoing |
| Public strategy | #5 | Spec committed | PRODUCT.md and PUBLIC.md; public impact takes scheduling priority |
| PUBLIC-01A published-data explorer | #5, PR #6 | Code committed; verification pending | public/index.html, tests/test_public.py; independently audit NIST table, run browser tests, CI and review |
| S01 runner | #2 | Locally verified; CI pending | 5 CLI/mock HTTP tests passed; new human-agency and sycophancy studies, direct opposed-premise contrasts. See commit 0a1e4a3fa6a52c7b2b565e1ee1643a46fb5d0865 |
| S02 resume | roadmap | Not implemented | Required before long live runs; no duplicate completed attempts |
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

## Next unblocked action
As of 2026-12-07 the next action is the first unchecked task in #9: verify availability and licences of the four candidate open-weight models and lock the lineup, then draft the 40-topic pilot bank for owner approval. PUBLIC-01A verification below is still owed but is secondary. The paragraph that follows is the 2026-12-01 text, kept for its evidence notes; its ordering is superseded.

Follow docs/HANDOFF.md step 1: verify PUBLIC-01A against original publication and run committed browser tests, then fix/report actual results in PR #6. S01 reconstruction and mock tests complete; proceed to S02 resumability and a reviewed first-party pilot. Original discovery-v1 study and numerical tests remain missing. No paid calls until approval. If future sessions find newer work, reconcile this status to actual refs and evidence, do not restart completed work.
