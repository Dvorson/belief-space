# Belief Space

**Same AI. Different answers.** An evidence-first public atlas of artificial judgment, with reproducible counterfactual experiments and a longer-term research engine.

## Agent / maintainer start here

Read [AGENTS.md](AGENTS.md), then the [repository handoff](docs/HANDOFF.md), [implementation status](docs/STATUS.md) and [product direction](docs/PRODUCT.md). Continue from the existing draft PR #6 and current issues; no previous chat is required.

## Local Experiment Studio

See [Studio launch and verification instructions](docs/STUDIO.md) for multi-model configuration, persistent execution and evidence export.

## Public explorer (first slice)
Open `public/index.html` in a browser, or run `python -m http.server 8000 --directory public`. The page is self-contained and makes no inference or third-party requests. It includes a real historical external study, interactive language/model views, version comparisons, a source table, CSV export and shareable state URLs. The planned experiment prompts are explicitly unmeasured. To make links public, host the file (e.g. GitHub Pages after repository owner configuration).

## Verify
Install Playwright and its Chromium browser: `python -m pip install playwright`; `python -m playwright install chromium`. Run `python -m unittest discover -s tests`. No keys or paid inference needed.

## Roadmap
- [Public product specification](docs/PUBLIC.md), [issue #5](https://github.com/Dvorson/belief-space/issues/5)
- [Research specification](docs/SPEC.md) and [roadmap](docs/ROADMAP.md)
- [Current status](docs/STATUS.md)

The three prior research prototype modules are preserved in [research/prototype](research/prototype/README.md). Original study files and tests are missing; integration and fresh verification are pending. First-party model experiments require provider access, an approved budget and reviewed evaluation rubrics. Published external findings are attributed and dated. We do not infer internal beliefs, developer intent or actual safety risk from questionnaire scores.
