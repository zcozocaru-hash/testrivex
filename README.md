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

Testrivex is MIT-licensed. This source is **Testrivex 0.4.0**, an alpha-quality evidence-verification toolkit. The public [v0.3.1 source snapshot](https://github.com/zcozocaru-hash/testrivex/tree/v0.3.1) remains the previous release and does not contain the new commands. Use the supplied versioned source archive for the examples on this page. Qualified on Linux x86-64 with Python 3.13.5; other OS and Python versions are not yet qualified. No third-party runtime dependencies, network service or AI account required.

**Five-minute example** (once Python is available): obtain the exact reviewed versioned source ZIP, extract it and open a terminal in the extracted directory. Run `python --version` to confirm Python 3.13.5, then:

```sh
python guardian_check.py examples/passing.xml examples/contract.json
python guardian_check.py examples/missing.xml examples/contract.json
python guardian_matrix.py examples/matrix/contract.json examples/matrix/manifest.json
python guardian_benchmark.py
```

Expected exits in order: **0, 1, 0, 0**. The second command intentionally reports FAIL because a required test identity is missing. The benchmark checks 60 labeled cases. Run the commands separately; a shell that stops on nonzero exits will stop at the second command.

[Try the 378-test demonstration](examples/demo_378/README.md) (optional pytest). It includes an intentionally fabricated report that passes, illustrating the trust boundary.

[Read the controlled external-project qualification](docs/EXTERNAL_QUALIFICATION.md) (controlled experiments; selected NetworkX, jsonschema and NumPy test modules, not independent adoption evidence).

No installation is required for the source examples. To install console commands, build a local wheel as described in [installation](docs/INSTALL.md). The distribution is `testrivex`; the six CLI names and Python module names are retained for compatibility. Install in a dedicated virtual environment to avoid conflicts with similarly named packages. No PyPI publication is claimed.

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

See [the tested compatibility matrix](docs/COMPATIBILITY.md) for real pytest xunit1/xunit2 probes and the opt-in flat Node.js 22.16.0 reporter adapter. The ordinary JUnit parser still rejects that dialect. Other frameworks and platforms remain unqualified. The supported Python range and six accepted verification engines are unchanged.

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

Version 0.4.0 includes a source-only composite action and GitLab example that require both a successful supplied runner outcome and conforming reviewed evidence. See the [CI integration guide](examples/ci/README.md#composite-action). The R4 executable payload passed hosted GitHub Actions qualification on Linux x86-64 with CPython 3.13.5, including positive and negative synthetic composite-action controls. The final release documentation was updated separately; the executable payload and tests are unchanged. GitLab execution remains unverified.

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

The optional real-pytest probes use pytest if already installed and otherwise explicitly report a synthetic substitute or skip. The corpus is transparent conformance evidence, not a speed comparison or a hidden evaluation. The released v0.3.1 snapshot passed [hosted Linux CI qualification](https://github.com/zcozocaru-hash/testrivex/actions/runs/49759687594) with 186 unit tests, 49 source checksum checks and 60 benchmark cases. That run qualifies the release snapshot, not every later change. Optional real-pytest probes were skipped on that runner; those probes passed locally. The 0.4.0 R4 payload also passed a private hosted Linux qualification: 213 unit tests, three integration qualifications and 60 benchmark cases; both intentionally negative action controls rejected with exit 1. Optional real-pytest probes were skipped or substituted on that runner and tested separately locally. The final documentation-only delta does not change code or tests. Mobile PASS and FAIL report examples were visually checked on one Android browser; full accessibility and cross-platform execution remain unverified.

## What a PASS does not mean

Reports and labels can be fabricated. Testrivex does not authenticate execution, prove freshness, measure coverage, establish test correctness, or guarantee security. Its logical limits are not process isolation. The assertion analyzer does not run analyzed source and does not prove semantic equivalence. Use trusted local paths, separately protected contracts and resource-limited runners. No telemetry or network access in the toolkit itself.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Zalmen Cozocaru.
