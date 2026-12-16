# Testrivex

**Check that the tests you expected are the tests your reports actually contain.**

Testrivex is a local Python toolkit for auditing JUnit XML evidence against separately maintained contracts. A green test runner can still have omitted a required test, shard or environment. Testrivex detects these contract violations and reports them with deterministic findings and meaningful exit codes.

| Tool | Purpose |
| --- | --- |
| `guardian-check` | Check one JUnit report against required identities and declared counters |
| `guardian-matrix` | Require every job, environment, shard and declared attempt |
| `guardian-regression` | Detect unapproved removal or rename of required tests |
| `guardian-ci` | Combine execution conformance with contract regression |
| `guardian-assertions` | Advisory Python AST-based assertion risk comparison |
| `guardian-benchmark` | Run 60 transparent, labeled conformance cases |

## Quick start

Version **0.3.1** is a private, MIT-licensed release candidate; public launch is pending. Qualified locally on Linux x86-64 with Python 3.13.5; other OS and Python versions are not yet qualified. No third-party runtime dependencies, network service or AI account required.

From the extracted source directory:

```sh
python guardian_check.py examples/passing.xml examples/contract.json
python guardian_check.py examples/missing.xml examples/contract.json
python guardian_matrix.py examples/matrix/contract.json examples/matrix/manifest.json
python guardian_benchmark.py
```

The first, third and fourth commands succeed. The second intentionally exits 1 because required evidence is absent.

Use an explicitly reviewed local wheel (see [installation](docs/INSTALL.md)). The distribution is `testrivex`; the six CLI names and Python module names are retained for compatibility. Install in a dedicated virtual environment to avoid conflicts with similarly named packages. No PyPI publication is claimed.

## Define what must run

```json
{"schema_version":1,"tests":[["suite","a"],["suite","b"]]}
```

Maintain this contract independently of the report. For example, the following report declares two tests but includes only one:

```xml
<testsuite tests="2">
  <testcase classname="suite" name="a"/>
</testsuite>
```

Testrivex rejects the missing identity and incorrect declared count. A passing report must contain exactly the required identities with no failures, errors or skips.

## CI integration

Use `guardian-ci BASELINE.json CANDIDATE.json REPORT.xml --as-of YYYY-MM-DD` to require both execution conformance and reviewed contract changes. For matrix verification add `--mode matrix` and pass the evidence manifest instead of the XML. Protect the verifier, baseline, approvals and evaluation date independently from candidate authors; keep the actual runner exit status as a separate required gate. See [CI examples](examples/ci/README.md).

| Exit | Verdict |
|---:|---|
| 0 | PASS — supported evidence conforms |
| 1 | FAIL — a contract requirement is violated |
| 2 | INVALID — malformed or contradictory input or I/O error |
| 3 | UNSUPPORTED — outside supported dialect or policy |
| 4 | LIMIT — logical resource cap exceeded |

All nonzero results fail the evidence gate. The advisory assertion tool uses `NO_SIGNALS` and `REVIEW` for exits 0 and 1 instead; these are not correctness verdicts. Invalid command syntax uses standard argparse behavior.

## Documentation

- [Supported inputs, limits and matrix contract](docs/FORMATS.md)
- [Regression approvals, CI and assertion signals](docs/USER_GUIDE.md)
- [Security and trust boundaries](SECURITY.md)
- [Contribution guide](CONTRIBUTING.md)
- [Conformance corpus](benchmark/README.md)
- [Changelog](CHANGELOG.md)

## Verification

```sh
python -m unittest discover -s tests -v
python tests/qualify_oss3a.py
python tests/qualify_oss3b.py
python tests/qualify_consolidated.py
python guardian_benchmark.py
```

The optional real-pytest probes use pytest if already installed and otherwise explicitly report a synthetic substitute or skip. The corpus is transparent conformance evidence, not a speed comparison or a hidden evaluation. Hosted Linux CI passed for the identical verification modules and tests before the Testrivex rename. Optional real-pytest probes were skipped on that runner; those probes passed locally. Cross-platform execution remains unverified.

## What a PASS does not mean

Reports and labels can be fabricated. Testrivex does not authenticate execution, prove freshness, measure coverage, establish test correctness, or guarantee security. Its logical limits are not process isolation. The assertion analyzer does not run analyzed source and does not prove semantic equivalence. Use trusted local paths, separately protected contracts and resource-limited runners. No telemetry or network access in the toolkit itself.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Zalmen Cozocaru.
