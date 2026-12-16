# Security policy (proposed)

Report suspected vulnerabilities privately through the repository's private vulnerability reporting feature, once enabled. Do not disclose credentials, private source or production test reports in public issues. Include version, minimal synthetic reproduction, expected and actual behavior, impact, and runtime. No response-time guarantee is made. The maintainer must enable and verify a private reporting channel before launch.

## Scope and trust model

Guardian Evidence Check checks evidence conformance, not authenticated execution, provenance or freshness. A fabricated matching report may pass. Keep the contract, approval file, evaluation date, verifier and actual runner exit status under independent maintainer control. A candidate-controlled CI workflow is not a protected authority. Use disposable, least-privilege, resource-limited runners and trusted local directories. No network requests, credentials or telemetry are required by the toolkit. File limits are logical, not absolute CPU/RAM guarantees. Do not use the tool as the sole security or release gate.

JUnit parsing rejects DTDs/entities, non-UTF-8 encodings and unsupported dialects rather than granting success. Static assertion comparison is advisory and never imports the input source; it cannot prove reachability or semantic correctness. Supported versions and reporting availability will be established at launch; no version is publicly supported yet.
