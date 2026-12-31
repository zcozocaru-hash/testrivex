# Local verification reports

The `report` subcommand invokes the existing verifiers directly and presents their fresh results. It does not import or trust a claimed JSON verdict. It requires the same independently reviewed test contract and local evidence as the normal commands; keep both and the verifier under appropriate independent control.

## Quick start

From the source root (or replace `python testrivex_cli.py` with `testrivex` after installing its local wheel):

```sh
python testrivex_cli.py report --evidence examples/passing.xml --contract examples/contract.json
python testrivex_cli.py report --evidence examples/missing.xml --contract examples/contract.json --html missing-report.html
```

The first command exits 0. The second intentionally exits 1 and creates a local HTML report, provided the target path does not exist. Open the new file yourself in a browser. The report includes the exact verdict, required and observed identities, counter mismatches, listed findings and proposed corrective actions. These examples use synthetic XML, not execution evidence. The [generated example HTML report](examples/missing-report.html) can be downloaded and opened locally.

## Modes

| `--mode` | `--evidence` | `--contract` | Additional inputs |
| --- | --- | --- | --- |
| `single` (default) | JUnit XML | reviewed test inventory | none |
| `node` | qualified flat Node JUnit XML | reviewed test inventory | none |
| `matrix` | matrix manifest JSON | reviewed matrix contract | none |
| `ci-single` | JUnit XML | candidate inventory | `--baseline`, `--as-of`, optional `--approvals` |
| `ci-matrix` | matrix manifest JSON | candidate matrix contract | `--baseline`, `--as-of`, optional `--approvals` |

```sh
python testrivex_cli.py report --mode matrix --evidence examples/matrix/missing.json --contract examples/matrix/contract.json
python testrivex_cli.py report --mode ci-single --evidence examples/passing.xml --contract examples/contract.json --baseline examples/contract.json --as-of 2026-12-16
```

These commands intentionally exit 1 and 0, respectively. CI modes show the underlying regression and execution checks separately. Supply a trusted current evaluation date for real approvals. These report modes do **not** replace the separate actual runner-outcome gate in [CI integration](../examples/ci/README.md). They do not measure test effectiveness or coverage, and cannot authenticate test execution. Node mode retains the [qualified subset restrictions](COMPATIBILITY.md). For advisory assertion comparisons use the existing `assertions` command; advisory signals are not evidence verification verdicts.

## Exit codes and safe output

The report command preserves the verification exit codes: 0 PASS, 1 FAIL, 2 INVALID, 3 UNSUPPORTED, 4 LIMIT. A failed HTML write returns 2 if evidence passed; otherwise it preserves the original nonzero exit. The printed evidence verdict still describes verification, not whether a file could be written. Inspect the exit status and stderr as well as the verdict. Rejected evidence may not have evaluated counts. Findings may be truncated by existing engine limits; the total and number omitted are explicit. Observed identities can include unexpected or nonpassing tests and are not a count of passed tests.

Terminal output is always emitted. Optional `--html NEW_PATH` creates a static, self-contained, responsive report, without scripts, external assets, telemetry or network requests. No existing file or symlink at that output path is overwritten. Select a trusted local directory; the path is not a sandbox and parent symlinks are not restricted. A write error or interruption may leave a partial new file. Existing outputs are never treated as a fresh report. The CLI does not open the file automatically. Delete partial files yourself or choose a new path. All report identities and messages are presented as escaped JSON text; HTML escapes the same text. Non-ASCII characters are represented with JSON escape sequences to avoid terminal controls and bidirectional spoofing. Reports can reveal test names and diagnostics: review their contents before sharing publicly.

Reports use the original bounded engines, no third-party runtime dependencies, and no external proprietary runtime components. The existing platform qualification limits apply. No hosted service, report import, report authenticity, semantic analysis, test execution or automatic repair is provided by this command.
