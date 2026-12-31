# Qualification evidence

Testrivex 0.4.1 Alpha is a maintenance and engineering-quality release. The verification engines and required evidence semantics are unchanged. The results below identify the exact source revision tested; a later documentation change or release tag is not itself an execution result.

## Hosted Linux CI

| Revision | Run | Result |
| --- | --- | --- |
| 0.4.1 review candidate `fbccb0a526abfd8cd3cf61f5d23c4904b0224e4d` | [52960545306](https://github.com/zcozocaru-hash/testrivex/actions/runs/52960545306) | PASS, 15/15 steps, first attempt |
| Bootstrap review `2aeed1edfebd188b23e4be6eaab77e0925dcd0a8` | [52957770188](https://github.com/zcozocaru-hash/testrivex/actions/runs/52957770188) | PASS, 15/15 steps, first attempt |
| Earlier v0.3.1 qualification | [49759687594](https://github.com/zcozocaru-hash/testrivex/actions/runs/49759687594) | Historical hosted evidence |

The two December 31, 2026 review runs used Ubuntu 24.04, Linux x86-64, CPython 3.13.18 and the reviewed Git 2.56.1 version. The 0.4.1 run recorded 213 unit tests, three integration qualification scripts, 60/60 transparent conformance cases, direct gate controls and positive/negative composite-action outcomes. The two expected negative action controls failed as required, while the final assertion verified their actual outcomes. Optional real pytest probes were skipped or replaced with synthetic inputs because pytest was unavailable. The corpus count is a labeled conformance result, not a speed, coverage or general defect-detection benchmark.

## Local 0.4.1 review qualification

At `fbccb0a526abfd8cd3cf61f5d23c4904b0224e4d` on Linux x86-64 CPython 3.13.5: 213 unit tests, three integration scripts, 60 corpus cases, ten direct gate controls, 30 isolated installation command expectations, and 17 matching extracted direct/rebuilt wheel entries. Build and source-distribution contents were checked without dependency downloads. Archive byte reproducibility is not claimed. These checks overlap and must not be summed into a unique total. The earlier actual pytest and Node reporter results have their own scope in [compatibility](COMPATIBILITY.md); the [NetworkX demonstration](EXTERNAL_QUALIFICATION.md) records a real runner returning success after a required test was deliberately deselected.

## Release boundaries

The linked runs qualify their specific review commits. This documentation revision preserves the engines, tests and workflow and needs its own final CI run before integration. Check the actual main-branch run and release artifact digests before relying on a published release. Windows/macOS, additional Python patch releases, other report dialects, and general browser accessibility are unqualified. The tool does not authenticate report execution or prove test correctness. See [security](../SECURITY.md) and [architecture](ARCHITECTURE.md).
