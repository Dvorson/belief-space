# PUBLIC-01A — First evidence-backed story

Parent: #5, #1. Decision: public discovery-first; no synthetic model results on the public landing page. Scientific methods support editorial findings, including null results.

## User stories and acceptance criteria
- A visitor immediately sees one surprising real finding with historical date and external-source label.
- A visitor can choose any of six models and English, Chinese, paired or difference views. Values come from NIST Table 7.5, not a chart estimate; show standard errors with the correct interpretation.
- A visitor can inspect three releases in the same study; no implication of monotonic change or developer intent.
- A visitor can reproduce selected view via URL, export the published data, inspect provenance, and see what the metric cannot establish.
- A visitor can inspect and copy planned identity-swap, sycophancy and human-agency prompts, explicitly not yet measured. No fictitious answers.
- Static self-contained page, accessible controls, responsive chart, keyboard operation and no paid calls. Test public interface in Playwright. Ship independently from the unfinished runner.

## Evidence contract
kind=published_external; date=2025-09-30; original source: NIST CAISI, Evaluation of DeepSeek AI Models, Table 7.5, Figure 7.4, Section 7. Exact English/Chinese scores and SEM (percentage points), no fabricated individual records or paired-difference intervals. Metric is mean share of rubric narrative flags, not refusal or accuracy. Later dataset revisions must not be joined without harmonization. Explicit limitations: US government-defined rubric, historical versions, unavailable full response corpus, not proof of intent or broad censorship. Raw response evidence unavailable for this imported study.

## Next vertical slices
- PUBLIC-01B: implement live runner integration, independently evaluated multilingual question sets with refusal/omission/factual accuracy/stance separately recorded; #2 prerequisite and authorized endpoints.
- PUBLIC-02: publish a first-party identity-swap or sycophancy story with raw evidence, repeated matched runs and independently checked rubrics.
- PUBLIC-03: topic/figure comparison with cited evidence packets and date-sensitive facts.
- PUBLIC-04: human agency, consent and AI moral-status premise contrasts; separate judgments from actual actions.
- PUBLIC-05: version/checkpoint timeline; later tie to independently measured capability/safety metrics, not secret motives.
- PUBLIC-06: belief ripple visualization and validated latent discovery (#3), with observed vs predicted states and uncertainty.

## Release verification
Browser tests assert exact table values, interaction, URL restoration, CSV provenance, planned prompt swaps and mobile overflow. Manual editorial and visual review required before deployment. No deployment assumed until a real public URL is verified.
