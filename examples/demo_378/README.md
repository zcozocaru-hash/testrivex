# Controlled 378-test demonstration

This is a synthetic local shopping example, not independent adoption evidence or a security benchmark. It generates a contract of 378 required test identities before executing pytest. Three real pytest runs and two intentionally modified/synthetic evidence scenarios demonstrate both useful detection and an important limitation.

## Run

Use Python 3.13.5 on Linux, with pytest already installed in a trusted environment (pytest 9.0.2 was used for local qualification). Pytest is optional and is not a Testrivex runtime dependency. No automatic installation, network request or account is needed. From the repository root, choose a new output directory under an existing trusted parent:

```sh
python examples/demo_378/run_demo.py --output demo-results
```

The command returns 0 if all five expected experimental outcomes match, including the known negative control; this is **not** a passing verdict for each report. A nonzero return indicates a demonstration failure. Existing output files/directories are refused. The output includes the generated inventory, raw reports, pytest logs, passing-body markers, verifier JSON and `summary.json`. Generated evidence can contain local paths; do not publish it without inspection.

| Scenario | Passing test bodies underlying evidence | Pytest exit | Verifier exit | Expected findings |
| --- | ---: | ---: | ---: | --- |
| Complete | 378 | 0 | 0 | None |
| Omitted | 300 | 0 | 1 | 78 missing |
| Skipped | 366 | 0 | 1 | 12 nonpassing |
| False count 378 | 300 (reused omitted report) | 0 (prior run) | 1 | 78 missing + 1 counter mismatch |
| Fabricated matching report | 0 (no new run) | Not run | 0 | None; known limitation |

The fourth scenario changes a report counter; it does not execute additional tests. The fifth writes a completely synthetic report. A conforming report can be fabricated; Testrivex does not authenticate execution. The marker files count passing bodies only in this controlled example and are not a protected evidence mechanism.

To run the example's independent literal-expectation checks:

```sh
python examples/demo_378/acceptance.py
```
