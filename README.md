# Testrivex

**A green test run is not necessarily a complete test run.**

Testrivex is a local, MIT-licensed Python toolkit that checks JUnit test evidence against a separately reviewed contract. It detects missing required test identities, nonpassing results, inconsistent report counters, missing matrix slots and unapproved contract removals. It complements a test runner rather than replacing it.

| Real-runner example: NetworkX 3.6.1 / pytest 9.0.2 | Runner exit | Required tests observed | Testrivex |
| --- | ---: | ---: | --- |
| All three selected tests | 0 | 3/3 | PASS (0) |
| One required test deliberately deselected | 0 | 2/3 | FAIL (1) |

Both runner results were correct for their selected tests. The verifier used the same experimental contract throughout. [Reproduce the controlled experiment](docs/EXTERNAL_QUALIFICATION.md#reproduce-a-representative-external-project-experiment). This is not an upstream bug, endorsement or general accuracy measurement.

## Quick start

**0.4.1 Alpha candidate.** No mandatory runtime dependencies, server, AI account or network connection is needed for local verification. Prior local qualification used Linux x86-64 with CPython 3.13.5; hosted review used 3.13.18. See the exact evidence scope below. Other patch releases and platforms remain unqualified.

The public [v0.4.0 source](https://github.com/zcozocaru-hash/testrivex/tree/v0.4.0) is the released baseline. This source prepares the 0.4.1 Alpha; see the [changelog](CHANGELOG.md). To obtain the exact public baseline where GitHub is reachable:

```sh
git clone https://github.com/zcozocaru-hash/testrivex.git
cd testrivex
git checkout --detach ce4fc6eda815e52032fb4524952ed5af3b731496
sha256sum -c SHA256SUMS
```

For an already reviewed development checkout, stay on its exact reviewed revision instead. The public acquisition commands require network access; a maintainer-provided, separately verified source archive is another option. See [installation and offline builds](docs/INSTALL.md).

From the source root, confirm `python --version` is 3.13.5. Run the following separately (the second is an intentional nonzero result):

```sh
python guardian_check.py examples/passing.xml examples/contract.json
python guardian_check.py examples/missing.xml examples/contract.json
python guardian_matrix.py examples/matrix/contract.json examples/matrix/manifest.json
python guardian_benchmark.py
```

Expected exits: **0, 1, 0, 0**. The first two examples are synthetic reports, not actual runner executions. The second lacks a required test and has an inconsistent counter. The corpus contains 60 transparent labeled cases, not a speed benchmark. No installation is required. For installed console commands, see [installation](docs/INSTALL.md).

| Tool | Purpose |
| --- | --- |
| `testrivex` | Unified CLI: inspect environment, draft, verify and report |
| `guardian-check` | Exact single-report identities and counters |
| `guardian-matrix` | Required job/environment/shard and attempt slots |
| `guardian-regression` | Unapproved test removal or rename |
| `guardian-ci` | Combine contract regression and execution conformance |
| `guardian-assertions` | Advisory Python AST-based risk signals |
| `guardian-benchmark` | Transparent labeled conformance corpus |

[Architecture and trust boundaries](docs/ARCHITECTURE.md) · [Report formats and compatibility](docs/COMPATIBILITY.md) · [Optional synthetic 378-test demonstration](examples/demo_378/README.md)

## Unified CLI

The unified CLI provides a single command without replacing the six existing commands. From the source root:

```sh
python testrivex_cli.py doctor
python testrivex_cli.py init --report examples/passing.xml --output draft.json
python testrivex_cli.py check --report examples/passing.xml --contract draft.json
```

`init` creates a **draft**, not an approved baseline. Use a known-good report, review its identities against independently established requirements, and protect the approved contract from candidate changes. The draft path must not already exist. For a second run choose a different output path. Do not use `init` to make a failing check pass. A report with all required identities fabricated may still pass verification; neither command establishes execution authenticity. The example uses a synthetic report, not proof of an executed test suite. `doctor` prints environment information, not a qualification verdict.

After installing a wheel built from this source, use `testrivex` in place of `python testrivex_cli.py`. The `matrix`, `diff`, `ci`, `assertions` and `benchmark` subcommands use the same positional arguments and exit semantics as their legacy equivalents; `testrivex COMMAND --help` shows options. The `check` command uses explicit named report and contract paths. `report` provides readable local verification reports in 0.4.0. v0.3.1's original release does not include these additions.

## Report compatibility

See [the tested compatibility matrix](docs/COMPATIBILITY.md) for real pytest xunit1/xunit2 probes and the opt-in flat Node.js 22.16.0 reporter adapter. The ordinary JUnit parser still rejects that dialect. Other frameworks and platforms remain unqualified. The declared Python range and existing verification behavior are unchanged.

For Node reports in the qualified subset, use `python testrivex_cli.py node-check --report report.xml --contract reviewed.json` (or `testrivex node-check` after installing the wheel). See the compatibility guide for the exact restrictions and separate runner exit gate.

## Readable reporting

```sh
python testrivex_cli.py report --evidence examples/missing.xml --contract examples/contract.json --html missing-report.html
```

This example intentionally exits 1. The optional offline HTML file is created only at a new path. Terminal and HTML reports preserve evidence verdicts and counts, indicate truncated findings and distinguish regression from execution checks. See [reporting documentation](docs/REPORTING.md) for supported modes and trust boundaries. The separate actual runner outcome must still be checked.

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

The source-only composite action requires both a successful supplied runner outcome and conforming reviewed evidence. The 0.4.1 qualification workflow uses direct Git checkout and exact preinstalled CPython 3.13.18, without external checkout/setup actions. On December 31, 2026, the [hosted review run](https://github.com/zcozocaru-hash/testrivex/actions/runs/52957770188) passed at `2aeed1edfebd188b23e4be6eaab77e0925dcd0a8` on Linux x86-64 with CPython 3.13.18 and Git 2.56.1: 213 unit tests, three integration qualification scripts, 60 labeled corpus cases and the synthetic CI outcome controls. Optional real pytest probes were skipped or substituted because pytest was unavailable. This is evidence for that exact review commit, not the 0.4.1 candidate or a universal compatibility claim. GitLab execution remains unverified. See the [CI integration guide](examples/ci/README.md#composite-action).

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

- [Architecture and trust boundaries](docs/ARCHITECTURE.md)
- [Supported inputs, limits and matrix contract](docs/FORMATS.md)
- [Regression approvals, CI and assertion signals](docs/USER_GUIDE.md)
- [Security and trust boundaries](SECURITY.md)
- [Contribution guide](CONTRIBUTING.md)
- [Conformance corpus](benchmark/README.md)
- [Changelog](CHANGELOG.md)
- [Development roadmap](docs/ROADMAP.md)
- [Report a reproducible issue](https://github.com/zcozocaru-hash/testrivex/issues/new/choose)

## Verification

```sh
python -m unittest discover -s tests -v
python tests/qualify_oss3a.py
python tests/qualify_oss3b.py
python tests/qualify_consolidated.py
python guardian_benchmark.py
```

The optional real-pytest probes use pytest if already installed and otherwise explicitly report a synthetic substitute or skip. The preceding local qualification passed 213 unit tests, three integration scripts, 60 conformance labels, actual pytest and Node reporter probes, and isolated package installations on the environments in [compatibility](docs/COMPATIBILITY.md).

The released v0.3.1 snapshot passed [hosted Linux CI qualification](https://github.com/zcozocaru-hash/testrivex/actions/runs/49759687594). The later hosted review run is linked above. Final 0.4.1 qualification must be tied to the exact released revision, including the updated trigger configuration. Full browser accessibility and broader platform support remain unverified.

## What a PASS does not mean

Reports and labels can be fabricated. Testrivex does not authenticate execution, prove freshness, measure coverage, establish test correctness, or guarantee security. Its logical limits are not process isolation. The assertion analyzer does not run analyzed source and does not prove semantic equivalence. Use trusted local paths, separately protected contracts and resource-limited runners. No telemetry or network access in the toolkit itself.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Zalmen Cozocaru.
