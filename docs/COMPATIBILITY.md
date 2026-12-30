# Report and platform compatibility

Version 0.4.0 incorporates the TRX-3 compatibility work. The package metadata still permits Python 3.13.x only; local qualification was performed on Linux x86-64, CPython 3.13.5. This does not establish compatibility with every Python patch release, operating system, test runner configuration or XML dialect.

| Emitter / configuration | Executed qualification | Status |
| --- | --- | --- |
| pytest 9.0.2, `junit_family=xunit1` | 7 controlled scenarios | Matched |
| pytest 9.0.2, `junit_family=xunit2` | 7 controlled scenarios | Matched |
| Node.js 22.16.0 built-in `--test-reporter=junit` (ordinary JUnit check) | clean, skipped, failing reports | Incompatible; INVALID (2) in all three R1 probes |
| Node.js 22.16.0 built-in JUnit reporter (explicit `node-check`) | 8 real scenarios | Flat subset qualified; nested/TODO rejected |
| Jest / Vitest / Playwright | Not executed | Unqualified |
| Maven Surefire / Gradle / gotestsum | Not executed | Unqualified |
| Python 3.12 / 3.14; Windows / macOS | Not executed | Unqualified |

The pytest probes exercise complete execution, deselection, skips, assertion failure, setup error, xfail and strict xpass with fixed independently specified identities. An expected failure is still nonpassing under the current strict contract. Runner and verifier exit codes are separate gates. An XML report from the Node reporter places `testcase` directly under `testsuites`, outside the supported structural contract. R2 adds an explicit bounded adapter; the original parser remains unchanged. See below.

## Evidence scope by revision

| Qualification | Historical evidence | Fresh local evidence (2026-12-29) |
| --- | --- | --- |
| Linux x86-64 / CPython 3.13.5 | v0.3.1 hosted; R4 reported hosted success | 213 unit tests, three integration scripts, 60 corpus cases on v0.4.0 payload and local CI candidate |
| pytest 9.0.2 xunit1 / xunit2 | Local probes; optional hosted probes skipped or substituted | 7/7 and 7/7 real scenarios |
| Ordinary parser with Node 22.16.0 reporter | R1 three rejections | 3/3 rejection controls |
| Explicit flat Node adapter | R2 eight scenarios | 8/8 real scenarios |
| Isolated package installation | Original R6 artifacts | Three wheel installations, seven entry points each, source/installed corpus parity |
| Current candidate hosted workflow / CPython 3.13.18 | Earlier runs do not qualify it | Target selected; not executed or qualified |

These are controlled local results on the stated executable payload, not final requalification of later documentation revisions. Optional historical substitutes and skips do not count as real emitter execution. The representative NetworkX experiment is described [separately](EXTERNAL_QUALIFICATION.md). HTML content checks are not full browser accessibility qualification.

## Reproduce

From this development source root, with trusted pytest 9.0.2 and Node 22.16.0 already installed, run each command separately. The output directories must not exist and their parent directory must exist. The harness is optional, for synthetic qualification; no additional runtime dependencies are introduced. It runs local fixture code, not arbitrary user projects. It requires a normal Python process with assertions enabled for the existing project test suites.

```sh
python examples/compatibility/qualify.py --family xunit1 --skip-node --output compat-xunit1
python examples/compatibility/qualify.py --family xunit2 --skip-node --output compat-xunit2
python examples/compatibility/qualify.py --family none --output compat-node
python examples/compatibility/acceptance.py
```

Expected results: 7/7, 7/7, 3/3 matches, then 3 output-safety tests (symlink test may be skipped on systems where symlink creation is unavailable). The harness records actual stdout/stderr, raw XML, expected runner and gate exit codes, findings and match status. A mismatch exits nonzero. A missing required tool is an error; explicit `--skip-node` marks Node untested, not passed. Results are controlled experiments, not universal compatibility certification or evidence authentication.

For your own report, maintain an independently reviewed test inventory and use `guardian-check` (or the development `testrivex check` command). Consult [format requirements](FORMATS.md). Never treat a rejected report as a successful verification. Report novel dialects with minimal synthetic examples, without sharing confidential data.

The inactive [qualification template](../examples/ci/compatibility-matrix.yml) now targets Linux (ubuntu-24.04) with Python 3.13.5 only. It runs the entire suite, including the Bash CI gate that requires Python 3.13.x. This particular inactive template has not been dispatched. Historical R4 records describe hosted Linux x86-64 CPython 3.13.5 qualification of the same executable payload. The subsequent candidate workflow remains undispatched. It removes the external action pins and selects exact preinstalled CPython 3.13.18; actual availability and compatibility require hosted qualification. The earlier proposed Python 3.12/3.14 and Windows/macOS combinations remain separate future qualification work, not supported release lanes. No tests are skipped to claim those environments work. Installation metadata permits Python 3.13.x, but actual local qualification is limited to Linux x86-64 and Python 3.13.5. Review actions, dependencies and runner policy before enabling. No compatibility claim follows merely from a configured workflow.

## TRX-3 R2: explicit Node flat reporter adapter

The `node-check` command supports a deliberately narrow subset of the built-in Node 22.16.0 reporter. It is not a generic JUnit adapter. The supported shape has a UTF-8 XML 1.0 attribute-free `testsuites` root, direct `testcase` entries and exactly eight root summary comments in reporter order (`tests`, `suites`, `pass`, `fail`, `cancelled`, `skipped`, `todo`, `duration_ms`). Case identities are exact emitted `classname`/`name`; per-case `time` is the reporter's six-decimal form. Ordinary failures must have a consistent `failure` attribute and failure child; ordinary skips retain their nonpassing status. Summary counters must agree with the entries; inconsistent/missing/duplicate counters are INVALID. Extra diagnostic comments, nested suites, TODO, cancellation, unknown structure or metadata are rejected. The unchanged parser's byte, depth, attribute, entity and identity limits also apply. The adapter discards only diagnostic text and duration after validating the supported structure, and checks the normalized evidence with the existing contract verifier. A normalized representation exceeding existing limits is rejected.

Node reporter name escaping may be lossy; the adapter verifies emitted identities, not original runtime names. Use simple, unique test names and review the expected identities separately. No evidence authentication, test-runner replacement, matrix normalization or draft generation for this dialect. Reports that fully fabricate matching evidence can still pass. Always preserve the runner exit status independently.

```sh
node --test --test-reporter=junit your-tests.cjs > report.xml
python testrivex_cli.py node-check --report report.xml --contract reviewed.json
```

Run the second command even if the first fails, but require both exit codes to be zero for a successful gate. Do not copy an automatically generated report inventory into an approved contract without independent review.

Reproduce the eight real synthetic probes (requires exactly Node 22.16.0, already installed):

```sh
python examples/node_compatibility/qualify.py --output node-r2-evidence
python -m unittest discover -s tests -p test_node_adapter.py -v
```

Expected: complete PASS; omitted, skipped, failed, duplicate, unexpected identities FAIL; TODO and nested reports UNSUPPORTED. Synthetic negative controls also verify false totals, malformed/oversized input, DTD rejection, and unchanged legacy behavior. No compatibility with other Node versions, Jest, Vitest or Playwright is claimed.
