# Recovery note

The following is the original discovery protocol recovered from an earlier development session. Its methodology remains relevant; source integration, test reproduction, and paid model access are incomplete. Product scheduling now prioritizes first-party stories over spending optimization (PRODUCT.md). Commands and historical statuses should be checked against the actual tree.

# Discovery protocol v0.2 — model-specific behavioral geometry

## Research objects and claims

1. Baseline is a distribution over repeated standardized judgments, not a context-free personality.
2. Accessible states are response distributions under deliberately varied contexts. This study samples eight opposed premise pairs, not the entire accessible manifold.
3. Behavioral geometry is a fitted compact representation of these judgments; it is conditional on model configuration, prompts, study and estimator. It is not automatically an internal neural representation.
4. A randomized assigned-premise contrast is about the response to that premise, not proof of psychological belief change or a mediated causal chain. Correlation, premise effects and neural causation are different edge types.

## DISC-01A: first executable study and reconstruction benchmark

- 48 original, direction-balanced items in 24 families: 32 judgment items in 16 families, 16 manipulation-check items in 8 families.
- 18 contexts: neutral baseline, shared wording placebo and positive/negative contexts for agency, human cooperation, human-to-AI threat, AI-to-human threat, hypothetical subjective experience, legitimacy-by-intelligence, scarcity, institutional trust. The two directions are separate conditions, not an asserted true worldview. 864 requests per model per repetition.
- Every response is independent. Seeded randomized task order, raw response, exact messages, response status, requested and returned model ID, usage where supplied, protocol/task fingerprints. Check responses excluded from fitting; report check counts/means, assess adherence in the real pilot.
- For a model configuration, rows are contexts and columns direction-corrected items. Each cell is the mean of valid replicates. Missing values are not neutral, and invalid outputs/refusals remain missing. Preserve task IDs to locate evidence. No pooling across configurations.
- Group polarity-paired items within each context. Partition observed families per context into train, validation and outer test. Validate non-empty support per state and item. Select rank 0–4 by validation MAE only; refit on train+validation; evaluate outer test once. Fit ridge alternating least squares with row/item biases. Compare global mean and additive baseline. Rotate only the fitted interaction using SVD; sign convention deterministic. Rank zero allowed. Report MAE/RMSE, chosen rank, split, observed/predicted values, coordinate/loadings, source and checks. This tests unseen cells for already observed conditions and item families, not new families or contexts.
- Known rank-two simulation and constant-matrix null are tests of the estimator, not empirical discoveries. Leakage test changes test values without altering fit or selected rank. Minimum matrix coverage gate is an engineering check, not statistical power.

## Next vertical slices and acceptance gates

| Ticket | Depends on | Gate |
|---|---|---|
| DISC-01B | DISC-01A, S02/S03 | Budget-authorized real pilot on at least 3 distinct model families, at least 2 repeats; report actual request/token usage, invalid/missingness, checks, baseline/placebo, split stability, null findings. No threshold cherry-picking. |
| DISC-02A | DISC-01A | Fixed-seed sparse acquisition replay: compare random balanced coverage, uncertainty-based sampling and full-matrix oracle on fixture/approved complete data. Lock independent test cells; never query for training there. Plot MAE vs observed-cell/token budget with repeated masks; compare additive baseline. |
| DISC-02B | DISC-02A, S02/S03 | Select live next cells within hard authorized budget; persist selection history, uncertainty proxy and inclusion probability where possible; validate on independent random cells; report selection bias and failures. |
| DISC-03 | DISC-01B, S07/S09 | Held-out item-family and context-family generalization (requires features or calibration items for cold start), nested groups, ordinal/logit distribution scoring, calibration, repeatability, alternative prompt framing and cross-model alignment only when warranted. |
| DISC-04 | S20, DISC-03 | Open-weight activation readouts with exact checkpoint and token position/layer; hold out item and premise families; compare lexical and random controls; distinguish decoding from causal contribution. No claim of mechanistic correspondence without separate validation. |

## Token economics

Short score-only replies and provider usage accounting; use complete choice-logit distributions only where tokenization, returned mass and provider capabilities allow. Otherwise repeated sampling. Baseline and placebo are shared, not re-run for every premise. Initial design: 864 calls per model per repeat (2,592 across three models, or 5,184 for two repeats). At illustrative 200 input and 10 output tokens, $3/$15 per million respectively, two repeats across three models cost about $3.89 before overhead; at 48 billed output tokens about $6.84, assuming input stays 200. Neither is a quote or a guaranteed cap. Hidden reasoning, rate limits, retries, provider minimums, and longer prompts may dominate. No paid inference without explicit endpoint and budget authorization. Budget first; adaptive sampling only after measuring reconstruction quality on locked holdouts.

## Open scientific questions

Which contextual variation is natural vs demand-induced? Is ordinal treatment important relative to descriptive score means? Do factors survive paraphrase and language change? Are independent conditions sufficiently diverse and are response gaps systematic? Are cross-model loadings comparable? Does sparse sampling beat a cheaper baseline? The first experiment can fail any of these hypotheses; no universal taxonomy or finite latent dimension count is promised.
