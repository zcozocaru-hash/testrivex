# CI integration (inactive example)

`guardian_ci.py BASELINE CANDIDATE EVIDENCE --mode single|matrix --as-of YYYY-MM-DD [--approvals FILE] [--format json|markdown]`

The wrapper reads the candidate contract once, checks reviewed-contract regression and execution conformance, and returns the most severe verdict (LIMIT > INVALID > UNSUPPORTED > FAIL > PASS). Every nonzero exit code fails the gate; Markdown is deliberately restricted to fixed labels, verdicts and counts. Do not treat JSON messages or identities as shell instructions or trusted HTML.

Local matrix demonstration:

```sh
python guardian_ci.py examples/matrix/contract.json examples/matrix/contract.json examples/matrix/manifest.json --mode matrix --as-of 2026-12-16
python guardian_ci.py examples/matrix/contract.json examples/matrix/contract.json examples/matrix/missing.json --mode matrix --as-of 2026-12-16
```

The second command exits 1. A real project must maintain the baseline independently, define expected tests and lanes before collecting results, use an explicit manifest for each required report, and ensure the real runner's exit status is preserved. For pytest, generate JUnit output using `python -m pytest --junitxml=report.xml`; keep the test command's exit status even when the verifier succeeds. Run verification after failed/skipped collection where the CI system permits; missing evidence must fail. Never use `continue-on-error` for the required gate.

The example `github-actions.yml` is only a self-test template. It is NOT installed in `.github/workflows`, as part of this source snapshot. A bounded equivalent workflow passed on a separate private qualification branch before the Testrivex rename. It uses read-only permissions, pinned checkout and setup-python commits, Python 3.13.5 and no secrets. It targets Linux only; the optional pytest probes explicitly use synthetic controls or skip when pytest is unavailable. The six shell steps have been replayed locally; hosted Linux qualification also passed before the rename. Before enabling, review the action SHA, runner/Python compatibility and repository policy. On an actual protected project, arrange for a maintainer-controlled verifier, baseline, approvals and workflow that candidate authors cannot silently replace. Required checks alone do not authenticate a report, and a PR-controlled workflow or same-user runner is not a trust boundary. Do not use `pull_request_target` to execute untrusted PR code with elevated permissions. Use disposable least-privilege execution and trusted collection outside Testrivex; the tool does not access CI APIs or verify actual execution provenance. The hosted qualification does not establish protected evidence provenance.
