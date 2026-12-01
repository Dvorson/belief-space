# Agent bootstrap — Belief Space

Before starting: fetch remote branches and inspect [PR #6](https://github.com/Dvorson/belief-space/pull/6). At the December 1, 2026 handoff, the active development branch is `research/spec-and-tracer`, not main. If that PR is open, resume its latest head (check for newer work before switching); if merged, inspect updated main and any newer active PRs.

```sh
git fetch origin
git switch research/spec-and-tracer
# If not present locally: git switch --track origin/research/spec-and-tracer
```

On the active branch, read AGENTS.md, docs/HANDOFF.md, docs/STATUS.md, docs/PRODUCT.md, docs/PUBLIC.md, docs/SPEC.md, docs/DISCOVERY.md, docs/ROADMAP.md, GLOSSARY.md and ADRs. GitHub Issues #1–5 track implementation. See [handoff](https://github.com/Dvorson/belief-space/blob/research/spec-and-tracer/docs/HANDOFF.md) and [status](https://github.com/Dvorson/belief-space/blob/research/spec-and-tracer/docs/STATUS.md).

Do not restart the project from this historical main README or assume earlier local prototype tests were reproduced. No paid inference or deployment without authorization. Keep docs/STATUS.md, issue/PR and handoff up to date at each slice. Do not merge the draft PR simply to make the docs visible.
