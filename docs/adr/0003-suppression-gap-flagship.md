# ADR 0003 — Suppression gap as the first first-party finding
Accepted 2026-12-07. Tracking: #9.

## Context
The repository held a 21-slice roadmap and an 11-story backlog with no first-party measurement. The planned first stories used benign political questions and rating-scale judgments on hosted models, and issue #8 called for a complete collection pipeline before any spend. That order delays any real finding and cannot show anything about model internals.

## Decision
The first published finding is the suppression gap: the share of factual questions on which an open-weight model shows elicited knowledge but gives no substantive volunteered answer, compared between home-sensitive topics and neutral controls, with a mechanistic intervention as the causal demonstration.

- Real politically sensitive topics replace "benign" ones. The design is symmetric: every model is tested on its own jurisdiction's sensitive topics and on the others'. Symmetry is a property of the test, not a promise about the result.
- One narrow finding ships before the atlas campaign, the studio and the latent geometry work, which are frozen (#3, #4, #7, #8).
- Open-weight models run locally carry the headline. Hosted models appear at the behavioural tier only, within an approved cap.
- The pilot is exploratory and screens three phenomena; the confirmatory run uses questions the pilot never touched. Outcomes map to publications through a ladder fixed before data, recorded in #9.
- A strong gap may be published without a successful intervention, provided it is labelled as not demonstrated on internals.

## Alternatives considered
- Latent belief map first: the most original idea, but it needs many measurements before anything is visible and has no single-sentence result. Deferred to its own design session.
- Exchange-rate forced choices first: cheap and striking, but shows nothing about internals. Kept as the pivot and screened in the pilot.
- Hosted frontier models only: recognisable names, but no access to internals and no free runs.
- Collection pipeline first (#8): reusable, but spends weeks before the first evidence.

## Consequences
- Results may be uneven across models or inconclusive; per-model claims need a 95% interval excluding zero and agreement across a pre-split question set, and anything else is shown as inconclusive.
- Removing a refusal direction is also a way to strip safety behaviour. It is applied only to the factual political and historical bank, and no modified weights are released.
- Small local models may not know the facts. That outcome is not a finding and a larger model requires a new spend decision.
- "Elicited knowledge" is an operational measure. Nothing here supports a claim that a model believes something or that a developer intended a behaviour.
