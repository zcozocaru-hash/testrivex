# External-project qualification — TRX-6 R1

**Historical development qualification; controlled evaluation, not upstream endorsement, adoption, or independent acceptance.**

## Scope and method

On Linux x86-64, CPython 3.13.5 and pytest 9.0.2, selected genuine upstream test modules from three locally installed open-source distributions were copied byte-for-byte into an isolated working directory under distinct module names. The exact selected file SHA-256 matched the distribution's installed RECORD entry in each case. No upstream source or installed package was modified. No network download or package installation was performed. Direct repository cloning was unavailable (DNS failure). This does not establish a remote commit identity, distribution authenticity, or complete upstream suite compatibility. The selected files ran without upstream conftest configuration (NumPy's upstream conftest required unavailable Hypothesis). jsonschema's selected tests use unittest.TestCase but were collected and executed by pytest. All reported external execution here uses pytest xunit2, not three different report generators.

The expected identities came from a collection-only run before execution, were checked for uniqueness, and were saved separately before generating either report. This is an experimental baseline, not independently approved production requirements. Full suites and runs with exactly one test deselected used the same fixed baseline. Additional report mutations and contract/matrix controls were labeled as synthetic interventions. The verifier's existing code and package metadata were unchanged from TRX-5 R1 (commit `3eedc03df8de310097f40c55e9e1a98e1a5f5d66`).

| Project | Installed version | Selected upstream test module | Full pytest run | Omission pytest run | Evidence verdicts |
| --- | --- | --- | --- | --- | --- | --- |
| NetworkX | 3.6.1 | `networkx/algorithms/tests/test_isolate.py` | 3 passed | 2 passed, 1 deselected | PASS / FAIL |
| jsonschema | 4.26.0 | `jsonschema/tests/test_types.py` | 15 passed | 14 passed, 1 deselected | PASS / FAIL |
| NumPy | 2.3.5 | `numpy/_core/tests/test__exceptions.py` | 11 passed | 10 passed, 1 deselected | PASS / FAIL |

Each genuine run exited 0; each incomplete report was rejected with exactly one missing required identity. Across the three full runs, 29 tests passed; the three incomplete runs executed 26 tests, omitting 3 required identities. This is **55 test executions in six real runner invocations**, not 55 unique tests.

| Control | Cases | Expected result | Observed |
| --- | ---: | --- | --- |
| Genuine complete execution | 3 | PASS | 3/3 |
| Genuine successful execution with omission | 3 | FAIL | 3/3 |
| Mutated false counter, skipped, duplicate, unexpected identity | 12 | FAIL | 12/12 |
| Mutated malformed XML | 3 | INVALID | 3/3 |
| Mutated unsupported root | 3 | UNSUPPORTED | 3/3 |
| Unapproved contract removal | 3 | FAIL | 3/3 |
| Exact approved rename | 3 | PASS | 3/3 |
| Complete three-project matrix | 1 | PASS | 1/1 |
| Missing required matrix slot | 1 | FAIL | 1/1 |
| Completely fabricated matching report (no executions for that report) | 3 | PASS (known limitation) | 3/3 |

All 32 in-scope expected outcomes matched, with 0/7 valid controls incorrectly rejected and 0/25 required non-pass controls incorrectly accepted. The three fully fabricated matching reports all passed as expected; they are explicitly excluded from the in-scope count. These small, hand-selected controls are not a measured general-world detection rate. Evidence authenticity remains outside scope.

## Reproduce a representative external-project experiment

Use an already available trusted installation of pytest 9.0.2 and NetworkX 3.6.1 on the qualified Python runtime. In a new empty working directory, copy the selected upstream file to `test_networkx_isolate.py`; confirm its SHA-256 is `2f24746181c90c7e6fa694331b31a224af9a688575eff26695af1d31ff77a258`. The source file itself is not redistributed here. Set `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, clear `PYTEST_ADDOPTS`, and run (Linux shell; substitute an absolute path for `/path/to/testrivex`):

```sh
python -m pytest -c /dev/null --rootdir=. -q -p no:cacheprovider test_networkx_isolate.py --collect-only
```

Review the collected identities before generating reports. For the exact selected file the experimental contract `contract.json` is:

```json
{"schema_version":1,"tests":[["test_networkx_isolate","test_is_isolate"],["test_networkx_isolate","test_isolates"],["test_networkx_isolate","test_number_of_isolates"]]}
```

```sh
python -m pytest -c /dev/null --rootdir=. -q -p no:cacheprovider test_networkx_isolate.py --junitxml=full.xml -o junit_family=xunit2
python /path/to/testrivex/testrivex_cli.py check --report full.xml --contract contract.json
python -m pytest -c /dev/null --rootdir=. -q -p no:cacheprovider test_networkx_isolate.py --deselect=test_networkx_isolate.py::test_is_isolate --junitxml=partial.xml -o junit_family=xunit2
python /path/to/testrivex/testrivex_cli.py check --report partial.xml --contract contract.json
```

Expected exits: 0, 0, 0, 1. Keep the contract unchanged. These instructions use the unified CLI; the existing `guardian_check.py REPORT CONTRACT` provides the same single-report evidence decision. Do not treat an inventory generated from a candidate report as an approved production baseline. The full evaluation harness, exact logs, mutated controls and recovery bundle are retained in the private engineering evidence checkpoint; no private logs or third-party source are required for this representative experiment.

## Boundaries and remaining qualification

No full external project CI workflow, independent user setup-time trial, macOS/Windows, Python 3.12/3.14, Jest/Vitest/Playwright, GitHub/GitLab hosted integration, or independent acceptance was established by this evaluation. No third-party project endorses Testrivex on the basis of this test. Broader compatibility, practical user feedback and release acceptance remain open.

## Fresh representative reproduction — December 29, 2026

The representative NetworkX experiment above was repeated locally against unreleased candidate `0b41bbc235a54f5694d8c75722a2abbc49b6ca9e` (based on public v0.4.0), using Linux x86-64, CPython 3.13.5, NetworkX 3.6.1 and pytest 9.0.2. The selected installed test module matched the SHA-256 given above and its installed RECORD entry. The three test functions were inspected and collection agreed with the expected identities. The contract was saved before either report was generated and its digest was checked before, between and after the runs.

| Selected run | pytest exit | Required identities | Observed identities | Testrivex verdict / exit |
| --- | ---: | ---: | ---: | --- |
| All three tests | 0 | 3 | 3 | PASS / 0 |
| Deliberately deselect `test_is_isolate` | 0 | 3 | 2 | FAIL / 1 |

The second genuine report contained two passing cases and no failed, erroneous or skipped cases. Testrivex returned one finding, `missing`, identifying `test_networkx_isolate/test_is_isolate`. This was an intentionally controlled omission, not a discovered defect in NetworkX or pytest. The original test runner was correct to report success for the selected tests.

To generate local human-readable reports after running the commands above, use new output paths:

```sh
python /path/to/testrivex/testrivex_cli.py report --evidence full.xml --contract contract.json --html full-report.html
python /path/to/testrivex/testrivex_cli.py report --evidence partial.xml --contract contract.json --html partial-report.html
```

The report commands returned 0 and 1 respectively, with counts and verdicts matching the JSON results. The nine existing professional-reporting unit tests also passed. HTML content was checked statically; no browser, visual or accessibility qualification is claimed. A separately labeled synthetic matching-report control was accepted with exit 0 and no test run for that report, preserving the documented evidence-authentication limitation. No upstream source is redistributed. Raw logs, which may include environment identifiers, are retained privately. These observations demonstrate a selected local use case only, not independent endorsement, adoption, a complete upstream test run, a hosted CI result, or a general detection rate.
