# Recovered research prototype (not the integrated runner)

Three exact Git blobs from earlier development are preserved here. They are reachable source, not a release:
- experiment.py: CLI runner, request cap, independent tasks, evidence logs, paired reports; uses Python standard library.
- discovery.py: NumPy ridge alternating least squares with baseline estimators and locked outer test; excludes manipulation checks.
- acquisition.py: offline equal-budget comparison, random/balanced/disagreement selection.

Their import layout works when invoked from this directory. The original `studies/human-agency-v1.json`, `studies/discovery-v1.json`, requirements manifest, numerical tests, HTTP mock tests and original raw run logs were **not** recovered. The default experiment study path therefore does not exist until reconstructed. Do not claim the source is a complete tested application. Reconstruct a balanced original study using documented schema and acceptance criteria, add tests and pinned dependencies, run dry-run/mock/fixture, then integrate. No real model calls.

A self-contained numerical simulation may be exercised after installing NumPy: `python research/prototype/acquisition.py --simulate --out runs/acquisition-fixture`; the previous larger replay timed out. Use small seeds/fractions during development, preserve distinct heldouts and report actual runtime. Avoid expensive replay until core product needs it. See docs/DISCOVERY.md for the original protocol and docs/STATUS.md for reported versus verified results. legacy-s01-report.md is a historical software fixture artifact, not empirical evidence.

The earlier separate synthetic visualization starter is superseded by the evidence-first public explorer. Do not restore synthetic profiles as measured results.
