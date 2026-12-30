# Development roadmap

Testrivex verifies supplied test evidence against independently maintained contracts. It does not authenticate execution, replace the test runner or measure test correctness. The following are plans, not delivered features or deadlines.

| Milestone | Intended outcome |
| --- | --- |
| TRX-1 | Accurate public docs and reproducible demonstration |
| TRX-2 | Unified CLI and explicitly reviewed draft contracts |
| TRX-3 | Qualified additional framework and OS/runtime compatibility |
| TRX-4 | Reusable CI integration with explicit trust boundaries |
| TRX-5 | Readable local reports |
| TRX-6 | Reproducible external-project experiments and community feedback |
| TRX-7 | Consolidated v0.4.0 release qualification |

Prioritize compatibility, deterministic verdicts, explicit limits, and no mandatory runtime dependencies. New capabilities require tests and review. Report unsupported formats and untested environments honestly. The six legacy CLI names are retained in 0.4.0. Additional qualification and adoption work remains planned.

## Current priorities (unreleased work)

The existing 0.4.0 alpha already includes the unified CLI, explicit draft contracts, source-only CI gate, offline reporting, bounded Node adapter and external-project experiments. The subsequent local candidate adds a bounded qualification workflow and repeats the existing representative NetworkX experiment; it has no new verification engine.

Open work: qualify the redesigned hosted bootstrap on exact CPython 3.13.18 and verify an actual hosted candidate run; requalify final source and distributions; improve newcomer instructions and gather independent usability feedback; expand reporter and platform qualification only with concrete tests. Authentic execution provenance is not provided by the current tool. Any future provenance capability requires a separate design and explicit trust model, not an assumption that a green contract check authenticates a report. Community adoption and independent acceptance remain unmeasured. No dates or support commitments are promised.
