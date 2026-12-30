# Installation

## Choose the exact source

This guide applies to the 0.4.0 alpha baseline and its unreleased development descendants. Use the public [v0.4.0 snapshot](https://github.com/zcozocaru-hash/testrivex/tree/v0.4.0) at `ce4fc6eda815e52032fb4524952ed5af3b731496` (see the [source quick start](../README.md#quick-start)). For candidate work use the separately reviewed exact Git revision. The earlier [v0.3.1 snapshot](https://github.com/zcozocaru-hash/testrivex/tree/v0.3.1) has only the six legacy commands. Unreleased builds retain the distribution version 0.4.0; distinguish them by source revision and archive digest, not the filename alone.

For a maintainer-provided versioned source ZIP, verify its independently obtained external SHA-256 before safe extraction. In the source checkout or extracted source ZIP, run `sha256sum -c SHA256SUMS` on Linux. The manifest covers tracked source files, not generated distributions; it checks consistency, not authenticity. A separately built sdist or wheel has its own external digest. Do not expect this manifest in an sdist or installed wheel. No PyPI package or manually attached wheel is assumed to be publicly available.

## Run from source (no installation needed)

With Python 3.13.5 on Linux x86-64, open a terminal in the source root:

```sh
python testrivex_cli.py doctor
python testrivex_cli.py check --report examples/passing.xml --contract examples/contract.json
python testrivex_cli.py benchmark
```

All three should exit 0. The doctor is informational, not a qualification verdict. No runtime dependencies are required. Other OS/runtime combinations remain unqualified; the package metadata permits Python 3.13.x only.

## Local wheel

Obtain the exact reviewed `testrivex-0.4.0-py3-none-any.whl` and verify its external digest. Alternatively, with trusted build tools already installed (setuptools >=77 and a working wheel backend; standalone wheel or the verified integrated backend), build the source with `python -m pip wheel --no-index --no-deps --no-build-isolation . -w dist`. If build tooling is unavailable, use the source commands instead; do not silently download dependencies. Install the resulting wheel in a new virtual environment:

```sh
python -m venv .venv
.venv/bin/python -m pip install --no-index --no-deps dist/testrivex-0.4.0-py3-none-any.whl
.venv/bin/testrivex doctor
.venv/bin/guardian-benchmark
```

For a supplied wheel, substitute its actual local path. The wheel includes the `testrivex` entry point, six legacy `guardian-*` entry points and the benchmark corpus; source examples and tests are not installed into the wheel environment. No PyPI publication is claimed.

## Source distribution

Verify the separate external digest of `testrivex-0.4.0.tar.gz`. With trusted build tools already installed in a dedicated build environment, run `python -m pip wheel --no-index --no-deps --no-build-isolation /path/to/testrivex-0.4.0.tar.gz -w dist-from-sdist`, then install the resulting reviewed wheel into a fresh virtual environment as above. Use a fresh output directory and verify the package contents and digest before installation. Build dependencies are separate from runtime dependencies. The sdist contains source, documentation, examples and tests, but not the tracked-source ZIP manifest. Verify the archive digest rather than expecting a source ZIP manifest inside the sdist.

## Qualification evidence and boundaries

On December 29, 2026, the original R6 wheel, a wheel freshly built from the local CI candidate and a wheel rebuilt from a fresh sdist each passed isolated installation, all seven entry-point help checks, single-report fixture PASS/FAIL checks and all 60 conformance cases. The 17 extracted wheel entries and 83 sdist file contents matched the historical artifacts; archive hashes differed, so byte-identical reproducible builds are not claimed. The environment was CPython 3.13.5, pip 25.1.1 and setuptools 82.0.1 with its existing vendored wheel backend. These runs precede later documentation changes; final distributions must be rebuilt and rechecked. The migrated hosted qualification target is CPython 3.13.18, which has not yet been executed or qualified; local commands here retain the demonstrated 3.13.5 environment. They were limited to reviewed owned inputs, not a general approval to install untrusted packages with that toolchain.

pytest 9.0.2, NetworkX 3.6.1 and Node 22.16.0 are optional tools for particular [demonstrations and compatibility probes](COMPATIBILITY.md), not mandatory runtime or build dependencies. If they are unavailable or untrusted, use source examples and record the optional probes as unexecuted. Do not silently substitute or install tools to claim qualification.
