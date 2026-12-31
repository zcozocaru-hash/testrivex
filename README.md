# Testrivex

[![Review branch CI](https://github.com/zcozocaru-hash/testrivex/actions/workflows/qualification.yml/badge.svg?branch=testrivex-p1-hosted-review)](https://github.com/zcozocaru-hash/testrivex/actions/workflows/qualification.yml) [![0.4.1 Alpha candidate](https://img.shields.io/badge/0.4.1-alpha-orange)](CHANGELOG.md) [![Python 3.13](https://img.shields.io/badge/Python-3.13-blue)](docs/COMPATIBILITY.md) [![MIT License](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

[Quick start](#quick-start) · [Report example](#readable-reporting) · [Architecture](docs/ARCHITECTURE.md) · [Qualification evidence](docs/QUALIFICATION.md) · [Contributing](CONTRIBUTING.md)

**A green test run is not necessarily a complete test run.**

Testrivex is a local, MIT-licensed Python toolkit that checks JUnit test evidence against a separately reviewed contract. It detects missing required test identities, nonpassing results, inconsistent report counters, missing matrix slots and unapproved contract removals. It complements a test runner rather than replacing it.

**Verified 0.4.1 review:** [213 unit tests · 3 integration scripts · 60/60 conformance cases](https://github.com/zcozocaru-hash/testrivex/actions/runs/52960545306). See the [exact revision and coverage limits](docs/QUALIFICATION.md).

| Real-runner example: NetworkX 3.6.1 / pytest 9.0.2 | Runner exit | Required tests observed | Testrivex |
| --- | ---: | ---: | --- |
| All three selected tests | 0 | 3/3 | PASS (0) |
| One required test deliberately deselected | 0 | 2/3 | FAIL (1) |

Both runner results were correct for their selected tests. The verifier used the same experimental contract throughout. [Reproduce the controlled experiment](docs/EXTERNAL_QUALIFICATION.md#reproduce-a-representative-external-project-experiment). This is not an upstream bug, endorsement or general accuracy measurement.

## Quick start

**0.4.1 Alpha.** Testrivex runs locally with no mandatory runtime dependencies, server or AI account. The qualified Linux x86-64 environments are CPython 3.13.5 (local) and 3.13.18 (hosted review); see [qualification evidence](docs/QUALIFICATION.md).

**Choose your source.** For the published 0.4.1 release, once its tag exists, check out `v0.4.1`. Until then, the following commands retrieve the exact 0.4.1 review revision that passed hosted CI. The commands require GitHub connectivity; if using an existing reviewed checkout or verified source archive, start there instead.

```sh
git clone https://github.com/zcozocaru-hash/testrivex.git
cd testrivex
git checkout --detach fbccb0a526abfd8cd3cf61f5d23c4904b0224e4d
sha256sum -c SHA256SUMS
```

Run the following from the source root using a qualified Python version. The second command is expected to return a nonzero exit:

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

After installing a wheel built from this source, use `testrivex` in place of `python testrivex_cli.py`. The `matrix`, `diff`, `ci`, `assertions` and `benchmark` subcommands use the same positional arguments and exit semantics as their legacy equivalents; `testrivex COMMAND --help` shows options. The `check` command uses explicit named report and contract paths. `report` produces readable local verification reports. The original v0.3.1 release predates the unified CLI.

## Report compatibility

See [the tested compatibility matrix](docs/COMPATIBILITY.md) for real pytest xunit1/xunit2 probes and the opt-in flat Node.js 22.16.0 reporter adapter. The ordinary JUnit parser still rejects that dialect. Other frameworks and platforms remain unqualified. The declared Python range and existing verification behavior are unchanged.

For Node reports in the qualified subset, use `python testrivex_cli.py node-check --report report.xml --contract reviewed.json` (or `testrivex node-check` after installing the wheel). See the compatibility guide for the exact restrictions and separate runner exit gate.

## Readable reporting

```sh
python testrivex_cli.py report --evidence examples/missing.xml --contract examples/contract.json --html missing-report.html
```

This example intentionally exits 1. The optional offline HTML file is created only at a new path. Terminal and HTML reports preserve evidence verdicts and counts, indicate truncated findings and distinguish regression from execution checks. See [reporting documentation](docs/REPORTING.md) for supported modes and trust boundaries. The separate actual runner outcome must still be checked.

### Example output

Actual terminal output from the bundled synthetic missing-test example (excerpt):

```text
Testrivex verification report
Mode: single
Verdict: FAIL

Evidence: FAIL
Required identities: 2
Observed unique identities: 1
Observed counters: {"errors": 0, "failures": 0, "skipped": 0, "tests": 1}
Findings: 2 (showing 2)
```

[Download the actual generated HTML report](docs/examples/missing-report.html) and open it locally, or reproduce it using the command above. The report is static and uses synthetic test names; it is not a screenshot, production report or proof of real test execution.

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

The source-only composite action requires both a successful supplied runner outcome and conforming reviewed evidence. The 0.4.1 qualification workflow uses direct Git checkout and exact preinstalled CPython 3.13.18, without external checkout/setup actions. The [qualification record](docs/QUALIFICATION.md) links the exact 0.4.1 hosted review and its earlier baseline. Both passed the required CI checks; optional pytest probes were skipped or substituted on the hosted runner. The branch badge shows review-workflow status, not a main-release or compatibility guarantee. GitLab execution remains unverified. See the [CI integration guide](examples/ci/README.md#composite-action).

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

The optional real-pytest probes use pytest if already installed and otherwise explicitly report a synthetic substitute or skip. The 0.4.1 review candidate passed 213 unit tests, three integration scripts, 60 conformance labels and isolated package installation checks. Earlier actual pytest and Node reporter probes are recorded separately in [compatibility](docs/COMPATIBILITY.md).

See the [revision-specific qualification record](docs/QUALIFICATION.md) for current and historical CI links, local installation checks, and untested environments. The review candidate passed hosted CI; release and main-branch integration are distinct gates. Full browser accessibility and broader platform support remain unverified.

## What a PASS does not mean

Reports and labels can be fabricated. Testrivex does not authenticate execution, prove freshness, measure coverage, establish test correctness, or guarantee security. Its logical limits are not process isolation. The assertion analyzer does not run analyzed source and does not prove semantic equivalence. Use trusted local paths, separately protected contracts and resource-limited runners. No telemetry or network access in the toolkit itself.

## Maintainer

[Zalmen Cozocaru](https://github.com/zcozocaru-hash) maintains Testrivex and directs its scope, acceptance criteria and release decisions. The project is developed with AI-assisted implementation and verification. See the [engineering decisions](docs/DECISIONS.md) for design trade-offs and [contribution guide](CONTRIBUTING.md) for reproducing and reporting issues.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Zalmen Cozocaru.
