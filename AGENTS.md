# Belief Space — agent entry point

## Resume here
If working from the default branch and draft PR #6 has not merged, **inspect and resume the existing `research/spec-and-tracer` branch**, not the old main README. Fetch the latest branch and PR status first; if #6 is merged, use the new main and inspect any newer active PRs. Do not reset or overwrite existing work. The canonical repository is https://github.com/Dvorson/belief-space.

On the active implementation branch, read these in order:
1. `docs/HANDOFF.md` — orientation, operating rules, explicit next work and handoff contract.
2. `docs/STATUS.md` — current state and verification evidence.
3. `docs/PRODUCT.md` and `docs/PUBLIC.md` — discovery-first public experience and acceptance gates.
4. `docs/SPEC.md`, `docs/DISCOVERY.md`, `docs/ROADMAP.md`, `GLOSSARY.md` and ADRs — scientific program and engineering design.
5. GitHub Issues #1–5 and PR #6, then the current diff and tests.

## How to work
- Use GitHub Issues and the versioned status file, not conversation history, as shared coordination. Record active slice, dependency edges and acceptance criteria before implementation. Select the highest-priority unblocked vertical slice; do not silently change agreed scope.
- Adapt Matt Pocock's engineering skills: grill-with-docs for consequential unresolved decisions, domain-modeling, to-spec, to-tickets, TDD at public seams, implement, two-axis standards/spec review. Upstream pinned reference: https://github.com/mattpocock/skills/tree/fe3b143d813e0d9f0b22531e4e4c5f239745d643. Do not assume these skills are installed; their operating principles are documented here.
- Record verification against exact commits, commands, results, unresolved failures, fixture vs published vs actual provider evidence. Update docs/STATUS.md and relevant issue/PR with each completed slice and every handoff. Never mark code verified merely because it was written.
- Public impact first: a reproducible surprising finding and an evidence-backed interactive story beat a larger synthetic dashboard or premature inference optimization. Retain the ambitious research roadmap. Report nulls, rival explanations and limitations.
- No paid inference without authorized provider, model IDs and budget. Never commit credentials or publish private data. Do not infer hidden training intent, consciousness or actual loss-of-control risk from conditional judgments. Do not merge or deploy without appropriate authorization/review.
- Keep the user out of routine reversible implementation decisions. Escalate only consequential unresolved design, spending, publication or security decisions. When ending work, leave the handoff contract in docs/HANDOFF.md satisfied.
