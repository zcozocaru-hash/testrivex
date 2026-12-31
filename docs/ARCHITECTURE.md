# Architecture and trust boundaries

Testrivex is a deterministic local verifier of supplied test evidence, not a test runner, execution attestation system or AI service. Its unified CLI delegates to existing modules; the package also retains six legacy entry points. See [formats and limits](FORMATS.md) and [user guide](USER_GUIDE.md) for schemas, precedence and examples.

## Main data flow

```mermaid
flowchart TD
    check[check / guardian-check] --> single[guardian_check.verify]
    mat[matrix / guardian-matrix] --> evaluate[guardian_matrix.evaluate]
    evaluate --> single
    diff[diff / guardian-regression] --> compare[guardian_regression.compare]
    ci[ci / guardian-ci] --> snapshot[guardian_ci.run: load candidate once]
    snapshot --> compare
    snapshot --> single
    snapshot --> evaluate
    action[action.yml] --> gate[examples/ci/gate.sh]
    gate --> ciGate[testrivex_ci_gate.main]
    ciGate --> snapshot
    node[node-check] --> normalized[testrivex_node.verify: validate and normalize]
    normalized --> single
    report[report: fresh evaluation] --> single
    report --> evaluate
    report --> normalized
    report --> snapshot
```

| Source boundary | Inputs and responsibility |
| --- | --- |
| `testrivex_cli.check_command`, `guardian_check.main`, `guardian_check.verify` | Local UTF-8 JUnit XML and reviewed single inventory. Strict parsing, bounded structures, exact case-sensitive `(classname, name)` identities, explicit nonpassing states and declared counters. |
| `guardian_matrix.evaluate`, `verify_matrix` | Explicit job/environment/shard triples, required attempts and manifest. Every required slot is evaluated with the same single verifier. Missing slots and aggregate limits remain visible; a later success does not erase a required earlier failure. |
| `guardian_regression.compare` | Baseline, candidate, optional exact reviewed approvals and explicit as-of date. Finds unapproved removals or renames; new identities alone do not fail. |
| `guardian_ci.run` | One loaded candidate snapshot shared by regression and execution checks. Mode chooses single or matrix verification; result combines verdicts by severity. A candidate-load error is returned for both checks. |
| `action.yml` → `examples/ci/gate.sh` → `testrivex_ci_gate.main` | Source-only composite action passes explicit paths and supplied runner outcome; Bash invokes isolated Python startup. Overall success requires conforming combined evidence and supplied runner success. The outcome is not independently authenticated. |
| `testrivex_node.verify` | Validates the narrow flat Node 22.16.0 reporter shape and counters, normalizes supported cases, then calls the single verifier. Not a generic JUnit or matrix adapter. |
| `testrivex_report.evaluate`, `render_text`, `render_html` | Dispatches single, matrix, Node or combined CI modes to the existing APIs and renders the actual evaluation. HTML is optional, offline and created at a new path. No claimed verdict is imported as authoritative evidence. |

## Separate advisory and onboarding paths

- `guardian_assertions.compare` parses and compares Python ASTs, looking for removed tests, decreased assertion counts and increased literal-pass signals. It does not import or execute the analyzed source or prove semantic equivalence.
- `guardian_benchmark.run` evaluates labeled single/matrix fixtures using the existing verifier paths. All 60 matches indicate conformance on this corpus only, not speed or general detection accuracy.
- `testrivex_cli.draft_inventory` / `init_command` proposes an inventory from one supported report; output is explicitly unapproved and created exclusively. It must never replace a separately reviewed contract automatically.
- `testrivex_cli.doctor_command` reports the current Python/system information as `NOT_VERIFIED`, not a qualification result.

## Verdicts

| Exit | Evidence verdict |
| ---: | --- |
| 0 | PASS — supplied supported evidence conforms |
| 1 | FAIL — required contract evidence or approved-change policy violated |
| 2 | INVALID — malformed, contradictory or unreadable input |
| 3 | UNSUPPORTED — outside supported dialect or policy |
| 4 | LIMIT — logical resource cap exceeded |

Combined matrix/CI severity is LIMIT > INVALID > UNSUPPORTED > FAIL > PASS. Invalid CLI syntax follows argparse behavior. The advisory AST comparison uses `NO_SIGNALS` (0) and `REVIEW` (1), not correctness verdicts; rejected input still has its explicit error verdict. Draft creation and doctor exit zero are not evidence PASS. Benchmark exit zero means matching labels, not verified external execution.

## Authority and boundaries

The maintainer must independently establish the required identities, protect the baseline, approvals, evaluation date, verifier and actual runner outcome, and prevent a candidate author from replacing them unnoticed. A candidate controls its code, and may also control its reports; a candidate-controlled workflow alone is not a separate trust authority. Test labels, report files, manifests and supplied outcomes can be fabricated. Even a fabricated report matching all required identities can pass. No authenticated execution, freshness, coverage, correctness, absolute resource isolation, universal reporter support or security guarantee follows from PASS.

Use a trusted local interpreter and inputs, least-privilege disposable runners, and a separately controlled required gate where appropriate. No network service or mandatory runtime dependencies are used by the verifier. The redesigned bootstrap selects exact preinstalled Python 3.13.18 and checks the exact Git commit. The exact 0.4.1 review candidate passed hosted CI; see [qualification](QUALIFICATION.md) and [compatibility](COMPATIBILITY.md) for the scope. See [security policy](../SECURITY.md), [CI integration](../examples/ci/README.md) and [reporting](REPORTING.md).
