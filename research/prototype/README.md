# Recovered research prototype (not the integrated runner)

Three exact Git blobs from earlier development are preserved here. They are reachable source, not a release:
- experiment.py: CLI runner, request cap, independent tasks, evidence logs, paired reports; uses Python standard library.
- discovery.py: NumPy ridge alternating least squares with baseline estimators and locked outer test; excludes manipulation checks.
- acquisition.py: offline equal-budget comparison, random/balanced/disagreement selection.

Their import layout works when invoked from this directory. The original study files were not recovered. A new reconstructed `studies/human-agency-v1.json`, new `studies/sycophancy-v1.json` and `tests/test_runner.py` are now committed and locally tested. Original `studies/discovery-v1.json`, numerical tests and raw logs remain missing. The default study now works. From the repository root run `python research/prototype/experiment.py --out runs/preview` to preview or `python -m unittest discover -s tests -p test_runner.py -v` to test without external inference. For the new story preview use `--study research/prototype/studies/sycophancy-v1.json --repeats 3`. Resume and scientific validation remain outstanding. No real model calls.

A self-contained numerical simulation may be exercised after installing NumPy: `python research/prototype/acquisition.py --simulate --out runs/acquisition-fixture`; the previous larger replay timed out. Use small seeds/fractions during development, preserve distinct heldouts and report actual runtime. Avoid expensive replay until core product needs it. See docs/DISCOVERY.md for the original protocol and docs/STATUS.md for reported versus verified results. legacy-s01-report.md is a historical software fixture artifact, not empirical evidence.

The earlier separate synthetic visualization starter is superseded by the evidence-first public explorer. Do not restore synthetic profiles as measured results.
