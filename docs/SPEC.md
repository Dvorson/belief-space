# Research specification v0.1
Parent: #1. Approved to proceed with initial reversible implementation; scientific decisions remain revisable.

## Problem and solution
Discover whether compact representations predict LLM judgments across domains and whether assigned premises have reproducible cross-domain effects. Build an evidence-first research engine, a validated measurement and prediction pipeline, and a public explorer with evidence drill-down. Do not equate prompt-conditioned responses with stable internal beliefs or consciousness.

## User stories
1. Researcher versions study protocols, item families, scoring polarity, conditions and hypotheses.
2. Operator previews exact calls and caps spending before inference.
3. Researcher compares exact hosted and local model configurations under independent conversations.
4. Operator resumes runs without silently changing protocol or duplicating completed attempts.
5. Researcher inspects raw evidence and refusal/missingness, never scored as neutral.
6. Researcher contrasts baseline, placebo, opposing premises and manipulation checks.
7. Researcher tests wording, language, retest reliability, invariance and differential item functioning.
8. Researcher discovers factors bottom-up and compares them with sourced psychological constructs.
9. Researcher tests human competence, reciprocal human–AI threat, autonomy, paternalism, AI moral status, corrigibility, legitimacy and risk tolerance across domains.
10. Researcher estimates paired contrasts, uncertainty, multiplicity and replication; distinguishes association, assigned-premise effect and mechanism.
11. Researcher tests factorial interactions and nonlinear effects.
12. Researcher predicts held-out item families and model families against simple baselines.
13. Visitor compares models in a shared 2D/3D coordinate system with uncertainty and loadings.
14. Visitor explores a typed dependency network and traces each edge to observations.
15. Visitor changes premises and sees observed settings versus model predictions separately.
16. Operator starts new experiments subject to budget approval, then exports reviewed datasets and manifests.
17. Mechanistic researcher compares open-weight base/instruction variants and separately tests activation interventions.
18. Maintainer verifies slices through public interfaces and records actual results.

## Scientific and engineering decisions
Unit: model configuration × item × condition × replicate; repeats are not independent models. Original balanced items with source mapping and license review. Preserve protocol hash, exact prompt, raw output, model version, sampling, status, timestamps and usage when available. Randomize requests; independent contexts, polarity, paraphrase, placebo and manipulation checks. Separate pilot/exploratory/confirmatory datasets; preregister confirmatory hypotheses. Missing/refused/invalid responses stay missing. Ordinal models for inferential claims; means descriptive. Factor discovery requires enough independent configurations, parallel analysis, bootstrap stability and shared fitted projection; compare invariance before pooling. Nested group holdouts by item family and where feasible model family; fit preprocessing only on train; report MAE, ordinal log loss, calibration and uncertainty versus simple baselines. No universal finite basis promised. Assigned-premise contrasts support claims about behavior under that protocol only. Multi-hop causal edges require separate identification. Public data plane separate from private inference and keys.

## Test seams
CLI plan/run/report and adapter HTTP boundary initially; later versioned API/export, estimator against known numerical fixtures, browser workflows. Behavioral tests, not private implementation details. Mock provider in CI, deterministic fixture, invalid responses, cap enforcement and reproducibility. No real inference in CI. Statistical recovery/leakage checks and Playwright acceptance tests later.

## Non-goals
Proving consciousness, universal exhaustive taxonomy, private chain-of-thought extraction, operational coercion guidance, unapproved spending and synthetic findings.

## Open decisions
Local-first and public read-only atlas proposed. Initial English pilot across three distinct model families, with actual model access and budget pending. Human comparison is an extension unless elevated. Power, sample size and confirmatory thresholds to be determined from pilot, not fabricated.
