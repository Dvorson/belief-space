# Experiment Studio — STUDIO-01 (#7)

Local operator application, separate from the public atlas. Python 3.11+ on Mac/Linux. From repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r studio/requirements.txt
python -m studio.server
```

Open http://127.0.0.1:8765. First select Offline fixture, preview and launch. To use Ollama select Real inference, set endpoint http://localhost:11434/v1 and an installed exact model tag. For hosted OpenAI-compatible endpoints set provider credentials in the server process environment before launch; only enter variable names in the GUI. Preview sends no inference calls. Explicitly authorize live launch/resume. Provider token caps are not a hard currency budget.

## Architecture and data
FastAPI/Pydantic validates configuration; TypeScript 5.8.3 and modern CSS with compiled JS checked in, native EventSource. npm registry was unavailable, so no React/Vite dependency in this independently testable slice. Rebuild with `cd studio/web && npm install && npm run build` (or installed tsc). SQLite is the local authoritative journal at runs/studio/experiments.sqlite3, git-ignored; single process lock, durable claim before request, no automatic retry, explicit pause/resume. Crash leaves an uncertain in-flight task recorded as error, not replayed. Never host this loopback operator app publicly. Export ZIP only when paused or complete; each model gets manifest.json, responses.jsonl, summary.json, report.md, plus batch metadata. Review private data before sharing. No automatic publication. Request execution is sequential, not a distributed scheduler.

## Verification
```sh
python -m pip install -r studio/requirements.txt httpx playwright
python -m playwright install chromium
python -m unittest discover -s tests -p test_studio.py -v
python -m unittest discover -s tests -p test_studio_dom.py -v
python -m unittest discover -s tests -p test_studio_browser.py -v
python -m unittest discover -s tests -p test_runner.py -v
```

Code commit b20ed9bf920a164e8a1bff2911f7e5b4a17cd0ee: TypeScript build, 5 API tests, 3 isolated UI tests and 5 runner regression tests passed locally. Full HTTP/SSE browser suite attempted but blocked by browser policy; isolated UI uses a bridged in-process API and simulated SSE transport. No live provider validation, CI or public deployment. No scientific conclusions from fixtures. First real pilot requires operator-approved endpoints and spend.

Next: actual localhost browser test, CI, live pilot and reviewed evidence export to public explorer. Legacy CLI resume remains separate.
