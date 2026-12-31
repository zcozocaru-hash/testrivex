# Security policy

Report suspected vulnerabilities privately through GitHub: open the repository's Security tab, then Advisories and Report a vulnerability. If the private reporting button is unavailable, do not disclose vulnerability details publicly; request a private reporting route without technical details. Do not disclose credentials, private source or production test reports in public issues. Include version, minimal synthetic reproduction, expected and actual behavior, impact, and runtime. No response-time guarantee is made. The maintainer confirms private vulnerability reporting is enabled; the external reporter view and delivery have not been independently tested.

## Scope and trust model

Testrivex checks evidence conformance, not authenticated execution, provenance or freshness. A fabricated matching report may pass. Keep the contract, approval file, evaluation date, verifier and actual runner exit status under independent maintainer control. A candidate-controlled CI workflow is not a protected authority. Use disposable, least-privilege, resource-limited runners and trusted local directories. No network requests, credentials or telemetry are required by the toolkit. File limits are logical, not absolute CPU/RAM guarantees. Do not use the tool as the sole security or release gate.

JUnit parsing rejects DTDs/entities, non-UTF-8 encodings and unsupported dialects rather than granting success. Static assertion comparison is advisory and never imports the input source; it cannot prove reachability or semantic correctness. Reports concerning the 0.4.1 Alpha candidate, 0.4.0 and the earlier v0.3.1 alpha are welcome. No support-time guarantee is made.
