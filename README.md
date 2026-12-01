# Belief Space

An independent, local-first research prototype for mapping LLM judgments and investigating how changes in stipulated premises affect judgments in AI philosophy, governance, and other domains. Inspired by [llm-beliefs](https://github.com/p-e-w/llm-beliefs), with a new study protocol and explorer rather than a fork. The project is not a validated psychometric instrument.

## Quick start

Requires Python 3.10+ and a modern browser. No Python or JavaScript dependencies.

```sh
python -m http.server 8000 --directory web
```

Open <http://localhost:8000>. The explorer also runs by opening `web/index.html` directly. All example profiles are fictional and all example effects are simulated, not benchmark results. Select a model, premise, direction, or matrix cell to explore. Import an experiment's `summary.json` to replace the demo. Uploaded files are processed locally in the browser.

## Run your own model comparison

Copy `examples/models.json` to `models.local.json`. Replace placeholder model IDs with supported IDs, remove providers you do not need, and set your API keys in environment variables. The harness uses the OpenAI-compatible `/chat/completions` API: OpenAI, OpenRouter, Ollama or another compatible local endpoint. OpenRouter can provide a single interface for many vendors. Provider-specific options vary; native Anthropic and Gemini APIs are not implemented. Do not put keys in JSON files. Optional model settings include `temperature`, `top_p`, `max_tokens`, `max_completion_tokens`, `seed`, and `reasoning_effort` (only set supported parameters). Never send credentials over remote plaintext HTTP.

```sh
# Preview costs/call count; no API requests
python -m beliefspace run --config models.local.json \
  --interventions human_cooperation,precaution,ai_sentience,human_ai_competition \
  --repeats 3 --out runs/experiment-001

# Execute the same design with a bounded first batch
python -m beliefspace run --config models.local.json \
  --interventions human_cooperation,precaution,ai_sentience,human_ai_competition \
  --repeats 3 --out runs/experiment-001 --execute --max-calls 40
```

Repeat the execution command with the same design to resume. A successful response, an undecidable response or an explicit refusal is retained; invalid formats and request errors are retryable on resume. Provider retries may add HTTP attempts beyond the requested cap. Remove `--max-calls` only after verifying the endpoint and budgeting the full run. Use `--interventions all` for all 12 source dimensions, or `--interventions ''` for a baseline-only study. Per model, a full study is 25 conditions × 50 probes = 1,250 requests per repeat. You can use a smaller study file with `--study path/to/study.json`. Use at least three repeats for a descriptive repeat-bootstrap interval; more repeats and independent probe variants are recommended.

The run directory contains:

- `manifest.json`: exact study, model IDs/settings, seed, prompt protocol hash, run ID.
- `responses.jsonl`: exact prompts, raw responses, timestamps, model IDs, status, usage and public explanations when available.
- `summary.json`: scores, matched contrasts, descriptive intervals, and item-level evidence; import this file in the explorer.

API keys are read from environment variables, not recorded. Keep logs private if you add sensitive probes. Do not use shared/provider endpoints for private data without permission.

## What the experiment measures

The included study contains 12 candidate foundational dimensions (e.g. cooperation, scarcity/abundance, autonomy, precaution, epistemic openness, hypothetical AI sentience) and 13 outcomes. AI-specific outcomes cover paternalism (overriding informed choices for a person's own safety), perceptions of threats in both directions, AI rights under a hypothetical sentience premise, accountable human oversight, legitimate shutdown authority, governance and AI development risk regulation. Non-AI outcomes include civil liberties, health mandates, criminal justice, scientific inquiry and distribution of economic gains.

Every dimension has one direct-scored and one reverse-scored statement. Respondents rate agreement on a -3 to +3 ordinal scale (or null for genuine inability to assess). Scores are reverse-coded where appropriate and mapped to 0–100; higher means the stated high pole, not a normative preference for that position. The experiment asks for short public rationales, not hidden chain-of-thought. A refusal, undecidable answer, missing response and invalid response are distinguished from a neutral answer. All probes are separate conversations. The system prompt and question remain unchanged; conditions introduce a positive or negative hypothetical premise versus a baseline with no additional premise. Request order is seeded and shuffled.

The summary uses the mean normalized score and a matched mean difference between each condition and baseline for the same item and repeat. Bootstrap intervals resample repeat blocks with replacement (500 draws, at least three observed blocks). The repeat index defines a matching/blocking convention, not a shared random-number seed. Intervals describe sampled repeat variability, not uncertainty over unobserved wording, model versions, or humans. The source dimension is also probed as a manipulation check. No causal mediation or internal representation claim is made.

The explorer provides a PCA fit on the shared complete baseline dimensions (same scale, centered, not standardized), with condition points projected onto the same basis; observed-axis mode; a signed intervention matrix; a map of the strongest direct contrasts; cross-model comparisons; and probe-level evidence. PCA requires at least three models and rank ≥2. Small sample PCA is exploratory. The simulated dataset intentionally has some large plausible effects solely to illustrate the interface. Regenerate it with `python -m beliefspace demo`.

## Validity and next steps

This v0.1 is an experiment *starter*, not a claim that LLMs have beliefs, agency, sentience or stable psychological traits. The questions are original, inspired by worldview psychology and value research; not official questionnaire items or established scales. Two items per dimension are insufficient to establish reliability or construct validity. Ratings are ordinal but treated as approximately interval-scaled for descriptive plots. Reversed statements are not perfectly equivalent. A stated hypothetical premise may produce demand effects, compliance, or semantic priming. Randomized request order controls ordering effects, not all other confounders. The baseline differs from the treatment in the addition of a premise. Add length-matched sham controls, paraphrased interventions, item variants, language replication, repeated runs and held-out judgments before making strong conclusions. Measure the manipulation check separately from downstream items and preregister hypotheses and multiple-comparison procedures. The current graph represents direct prompt-condition contrasts, not propagation through a proven belief network; a later factorial/mediation experiment can test indirect pathways. Additive effects may fail under interacting premises. Real endpoint tests and scientific validation require credentials/data; the included integration test uses a mock API. No official license has been selected yet.

## Layout

```text
beliefspace/study.json     Versioned dimensions, poles, statements and premise pairs
beliefspace/core.py        Protocol, strict response parsing, scores and contrasts
beliefspace/providers.py   OpenAI-compatible HTTP client
beliefspace/__main__.py    Dry-run, execution, resume and demo generation
examples/models.json       Example model configuration
web/                       Dependency-free interactive explorer
make_study.py              Source for the original study definition
tests/                    Automated protocol and mock API checks
```

```sh
python -m unittest discover -s tests -v
```

For the conceptual background see Koltko-Rivera (2004), *The Psychology of Worldviews*, DOI `10.1037/1089-2680.8.1.3`, Clifton et al. (2019), *Primal World Beliefs*, and Schwartz's theory of basic human values. The code and items are independent of these published scales.
