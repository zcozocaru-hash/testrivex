# CI integration (inactive example)

`guardian_ci.py BASELINE CANDIDATE EVIDENCE --mode single|matrix --as-of YYYY-MM-DD [--approvals FILE] [--format json|markdown]`

The wrapper first loads the shared candidate contract. If that prerequisite fails, both checks stop and the load error is returned; the remaining inputs are not evaluated. After a successful load, the two checks run and the overall verdict is the most severe of their returned verdicts (LIMIT > INVALID > UNSUPPORTED > FAIL > PASS). For example, a malformed candidate contract can yield INVALID even if the unevaluated report would exceed its size limit. Every nonzero exit code fails the gate; Markdown is deliberately restricted to fixed labels, verdicts and counts. Do not treat JSON messages or identities as shell instructions or trusted HTML.

Local matrix demonstration:

```sh
python guardian_ci.py examples/matrix/contract.json examples/matrix/contract.json examples/matrix/manifest.json --mode matrix --as-of 2026-12-16
python guardian_ci.py examples/matrix/contract.json examples/matrix/contract.json examples/matrix/missing.json --mode matrix --as-of 2026-12-16
```

The second command exits 1. A real project must maintain the baseline independently, define expected tests and lanes before collecting results, use an explicit manifest for each required report, and ensure the real runner's exit status is preserved. For pytest, generate JUnit output using `python -m pytest --junitxml=report.xml`; keep the test command's exit status even when the verifier succeeds. Run verification after failed/skipped collection where the CI system permits; missing evidence must fail. Never use `continue-on-error` for the required gate.

The example `github-actions.yml` remains an inactive historical self-test template. The separate `.github/workflows/qualification.yml` selects exact preinstalled CPython 3.13.18 and retrieves the exact public commit directly with reviewed Git, without external checkout or setup actions. On December 31, 2026, the [hosted review run](https://github.com/zcozocaru-hash/testrivex/actions/runs/52957770188) passed at `2aeed1edfebd188b23e4be6eaab77e0925dcd0a8` on Linux x86-64 with CPython 3.13.18 and Git 2.56.1: 213 unit tests, three integration qualification scripts, 60 labeled corpus cases and the synthetic CI outcome controls. Optional real pytest probes were skipped or substituted because pytest was unavailable. This is evidence for that exact review commit, not the 0.4.1 candidate or a universal compatibility claim. The final candidate has main/review push and main-targeted pull-request triggers. Its exact commit and new triggers need qualification. On a protected project, use an independently controlled verifier, baseline, approvals and workflow. Required checks do not authenticate reports, and a PR-controlled workflow is not a trust boundary. Do not use `pull_request_target` to execute untrusted PR code with elevated permissions. Use disposable least-privilege execution and trusted collection; Testrivex does not access CI APIs or establish protected execution provenance.

## Composite action

The root [action metadata](../../action.yml) is a source-based composite action. It needs a caller-provisioned trusted Bash and CPython 3.13.x environment; it installs nothing. Local and hosted qualification of the R4 action payload is on Linux x86-64 with Python 3.13.5 only. Hosted synthetic positive, missing-evidence and failed-runner controls matched their expected outcomes. The final documentation-only delta preserves the action and executable payload. GitLab execution is unverified. The action is not available in the released v0.3.1 tag. For later use, replace `REPLACE_WITH_QUALIFIED_ACTION_FULL_SHA` with a reviewed full commit SHA after qualification; do not use a mutable branch/tag as a trust anchor.

See the inactive [GitHub consumer workflow](consumer-github.yml) and [GitLab job](gitlab-ci.yml). These are templates, not installed workflows. They assume your project has pytest and its own test dependencies installed, and an independently approved `.testrivex/contract.json` baseline. Replace placeholders and provision those dependencies and paths before enabling. For matrix mode, use the explicit reviewed matrix contract and evidence manifest instead of a single report. The action does not normalize Node reports or generate inventories; the Node adapter remains a separate explicit tool.

Inputs: `baseline`, `candidate`, `evidence`, `as-of` (trusted UTC date), `runner-outcome` (actual step outcome, required), `mode` (single by default or matrix), optional `approvals`. The gate succeeds only for runner outcome `success` **and** the combined evidence/regression verdict PASS. Missing or unknown outcome is INVALID (2). Failed, skipped or cancelled runner with conforming evidence returns FAIL (1). Evidence rejection retains its exit code (1–4). The evidence summary may say PASS while the separate overall gate says FAIL; the overall gate is authoritative for this wrapper. Do not set `continue-on-error` for the gate. The runner step must still independently fail the job when it fails; a cancelled job is not success.

Local source-only invocation (from a trusted checkout, example synthetic report; `success` is illustrative, not real execution evidence):

```sh
TRX_ACTION_PATH="$PWD" TRX_BASELINE=examples/contract.json \
TRX_CANDIDATE=examples/contract.json TRX_EVIDENCE=examples/passing.xml \
TRX_AS_OF=2026-12-16 TRX_MODE=single TRX_RUNNER_OUTCOME=success \
bash examples/ci/gate.sh
```

The launcher passes inputs as environment values, avoids shell interpolation of inputs, and uses isolated Python startup with the trusted source directory explicitly inserted. It emits only fixed labels, verdicts and counts; it does not write reports, modify contracts or upload data. The action launcher and its module are source artifacts, not installed wheel entry points.

**Trust boundary:** The caller controls the interpreter, `PATH`, shell, action path, baseline, approvals, workflow and evaluation date. The runner outcome is a supplied label, not authenticated execution evidence. Same-user jobs running candidate code can alter files, paths, environment and output; even a SHA-pinned action and checkout cannot prevent this. For a protected gate, perform collection and verification in separately controlled, least-privilege jobs/environments, with independent custody of contracts and artifacts. Never execute untrusted PR code with elevated permissions or secrets. Do not pass uncontrolled paths, rely on a candidate-controlled workflow, or treat PASS as proof of freshness, actual execution, or test correctness. The examples illustrate wiring only, not a secure execution boundary.
