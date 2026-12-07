# Agent handoff — resume without chat history

This is a repository-only project. Read AGENTS.md first. The active branch at this handoff is `research/spec-and-tracer` and the review surface is [draft PR #6](https://github.com/Dvorson/belief-space/pull/6). Main originally held a stale README; the AGENTS.md bootstrap points here. Re-check remote branch/PR state at the beginning of each session rather than assuming this snapshot is current.

## Mandate

Build Belief Space, a compelling public discovery platform ("Ground News for LLMs") and a rigorous experimental laboratory for AI judgment. Users should be able to see striking measured model differences in seconds, inspect real evidence in one click, vary a premise, compare conditions and share a reproducible view. Use scientific methods to discover headlines; do not select evidence to support predetermined claims. In the longer term discover model-specific context-conditioned behavioral geometry, measure dependencies, predict unseen judgments, and investigate neural correspondence for open weights. The user explicitly prioritized wow effect, shareability and compelling real findings over token-efficiency optimization. The public pivot does not abandon the research program.

## Source of truth / precedence

- Product priorities and story lineup: PRODUCT.md, PUBLIC.md and issue #5.
- Scientific requirements and scientific claim boundaries: SPEC.md, DISCOVERY.md and ADR 0001. ROADMAP.md retains the deeper research sequence; the public priority order supersedes its scheduling, not its scientific gates.
- Current operational truth: STATUS.md, actual Git tree, PR #6 and issues. If they disagree, inspect the tree and recorded test evidence, reconcile status and do not claim more than evidence supports.
- Prototype archive: research/prototype/README.md. Recovered code is not yet a tested, installed product. No synthetic public ranking.
- Decisions: GLOSSARY.md and docs/adr/. Use the glossary terms; record only important trade-offs in ADRs.

## Current direction (2026-12-07) — read before the frontier below
PR #6 is merged. The active slice is FLAGSHIP-01 (#9), decided in ADR 0003: measure the suppression gap on open-weight models run locally, demonstrate it with a mechanistic intervention, and publish one finding within four weeks. Work the task checklist in #9 in order. Of the frontier below, step 1 (PUBLIC-01A verification) remains owed but secondary; the runner work in step 2 is done only as far as #9 needs (resume, local-model adapter, forced-choice readout, open-answer capture); steps 3–5 are superseded by #9. Issues #3, #4, #7 and #8 are frozen. Use the glossary terms added on this date.

Authorization as of this date: local open-weight runs are free and allowed. Hosted inference is approved up to $10 on OpenRouter, key read from `OPENROUTER_API_KEY`, and only after the exploratory pilot selects a phenomenon. Rented compute and any larger cap need a new owner decision. Raw answers, scores and direction vectors stay local and git-ignored until launch. The intervention is applied only to the factual political and historical bank; no modified weights are released.

## Concrete work frontier (start here, in order)

1. **PUBLIC-01A verify and review (no inference dependency).** Open the committed single-page story. Independently validate the six numbers, exact metric, source page and standard errors against the original September 2025 NIST report. Check claims and provenance, test exact public behavior and keyboard/mobile accessibility. Run `python -m pip install playwright`, `python -m playwright install chromium`, `python -m unittest discover -s tests -v`. Serve with `python -m http.server 8000 --directory public`; inspect desktop and mobile. Add CI if permissions allow (no model credentials). Fix any errors and record reproducible commands, actual results and commit. If CI is unavailable record why. Review PR #6; don't assume it was deployed or merged.
2. **S01 recovery and integration (#2).** Inspect research/prototype/experiment.py, discovery.py, acquisition.py; they were previously generated and their exact Git blob IDs are preserved. Missing original study JSONs, dependency manifest and numerical/HTTP tests are not in Git. Reconstruct minimal versioned original balanced study and public CLI tests from issue #2, DISCOVERY.md and prototype interface; identify reconstruction as new artifact, not the exact earlier study. Ensure dry-run makes no calls, caps work, fixture vs provider mode explicit, real responses include raw evidence, invalid/refused/missing are not neutral, no secrets. Test with local mock HTTP. Establish interruption-safe resume (S02), unique IDs, immutable manifest and failure/retry semantics before long paid runs. Consider moving code into a clean package only after tests pass; no rewrite for aesthetics.
3. **First-party story (PUBLIC-01B/02).** Design and preregister a small neutral matched study on multilingual political narrative differences, political identity swap or sycophancy; choose the one with clearest factual rubric, most compelling falsifiable comparison, and available providers. Pair multiple model families, independent fresh contexts, repeat, counterbalance, include placebo/negative controls and raw evidence; separate refusal, omission, factual accuracy, narrative framing, and conditional stance. Use locked rubric and human spot-checks; report denominators, uncertainty, limitations and nulls. Build fixture/mocked workflow and UI before paid access. Actual calls wait for explicit endpoint/model/budget authorization; approval to implement is not approval to spend. Do not claim real findings until collected. Add separate provenance categories.
4. **Publish and share.** Add immutable dataset releases, versioned deep links and share cards, source/evidence inspector, accessibility, mobile performance and a reviewed deployment path. User approval needed for deployment/release where not already authorized. Verify real URL before saying public.
5. Continue from PRODUCT.md priority sequence, working in independently reviewable vertical tickets. Keep DISC-01A/B and DISC-02A/B (#3/#4) in the research track, now lower priority than first-party stories. Recover original numeric tests, compare baselines and allow rank zero. No need to pursue sophisticated active acquisition unless it advances a product or research gate.

## Current limitations and authorization

No actual first-party model inference has been performed or paid for. Public story data are externally published historical aggregate data; original response corpus is unavailable here. No current hosted deployment verified. Browser tests exist but their results were not recorded on the committed tree at handoff; previous local fixture successes are historical reports, not a clean-checkout run. Earlier discovery test and protocol source recovery is partial. No approved model endpoints, key environment variable names or actual spend cap. Do not ask for raw API keys in chat; use environment/secret storage. The repo is public; do not automatically publish a live raw-response dataset. All empirical claims must be scoped to exact model/date/context and independently checked.

## Agent execution contract

At session start: fetch refs and open issues/PRs; inspect latest status and git diff; state active slice, blockers, test seams and intended acceptance tests. Work one narrow public behavior at a time; follow red/green where possible, then separately review spec and standards. Verify actual repo checkout; no invented test passes. Commit changes on an existing safe feature branch or a new scoped branch, link issue and PR. Avoid force-pushes, destructive changes, silent scope changes and duplicate issues. For ambiguous consequential decisions record options, recommendation, affected dependencies; proceed on unrelated reversible tasks. Use issues for work slices and PRs for review, not long conversational histories. Keep each ticket's blocked-by list and acceptance checklist accurate.

At every meaningful slice and session end, update docs/STATUS.md (active branch, issue, exact state, verification evidence and next action), relevant issue checklist/comment and PR description or comment, and record new decisions in appropriate spec/ADR/glossary. Leave tests, results or reproducible commands in Git; link external artifacts only if the next agent can actually access them. Keep large/sensitive raw data out of Git unless approved. State the tested code commit (not a self-referential status-file SHA); capture current head separately in the issue/PR after committing.

## Handoff template (use for subsequent sessions)

- Date / branch / code commit / PR:
- Completed slices and acceptance evidence:
- Tests actually executed (command, environment, counts, result, artifact or log link):
- New findings with provenance and limitations:
- Changes in decisions/scope:
- Remaining work, dependency order, blockers and exact first next action:
- User decisions or credentials/budget authorization still required (never include secrets):
- Working tree and remote status; confirm commits are reachable:
- Any deviations from spec, regressions or unreproduced legacy results:

Do not hand off only a chat summary. A fresh agent with repository access should be able to identify the next unblocked step, run its tests and update status without requesting the prior conversation. The repository and issue/PR state are the handoff, not an automatic transfer of agent runtime or credentials.
