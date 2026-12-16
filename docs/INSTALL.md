# Installation

## Choose the exact source

This guide applies to **0.4.0**. Obtain the exact versioned source ZIP and its separately published SHA-256 digest from the maintainer. No PyPI publication is assumed. The [v0.3.1 snapshot](https://github.com/zcozocaru-hash/testrivex/tree/v0.3.1) is the earlier release and has only the six legacy commands. Do not confuse builds with that earlier snapshot.

For the versioned source ZIP, verify the supplied external SHA-256 before extracting. In the extracted source ZIP, run `sha256sum -c SHA256SUMS` on Linux. That manifest covers tracked source files, not generated distributions; it checks consistency, not authenticity. A separately built sdist or wheel has its own external archive digest. Do not expect `SHA256SUMS` in a built sdist or installed wheel.

## Run from source (no installation needed)

With Python 3.13.5 on Linux x86-64, open a terminal in the source root:

```sh
python testrivex_cli.py doctor
python testrivex_cli.py check --report examples/passing.xml --contract examples/contract.json
python testrivex_cli.py benchmark
```

All three should exit 0. The doctor is informational, not a qualification verdict. No runtime dependencies are required. Other OS/runtime combinations remain unqualified; the package metadata permits Python 3.13.x only.

## Local wheel

Obtain the exact reviewed `testrivex-0.4.0-py3-none-any.whl` and verify its external digest. Alternatively, with trusted build tools already installed (setuptools >=77 and wheel), build the source with `python -m pip wheel --no-index --no-deps --no-build-isolation . -w dist`. If build tooling is unavailable, use the source commands instead; do not silently download dependencies. Install the resulting wheel in a new virtual environment:

```sh
python -m venv .venv
.venv/bin/python -m pip install --no-index --no-deps dist/testrivex-0.4.0-py3-none-any.whl
.venv/bin/testrivex doctor
.venv/bin/guardian-benchmark
```

For a supplied wheel, substitute its actual local path. The wheel includes seven console entry points and the benchmark corpus; source examples and tests are not installed into the wheel environment. No PyPI publication is claimed.

## Source distribution

Verify the separate external digest of `testrivex-0.4.0.tar.gz`. With trusted build tools already installed in a dedicated environment, use `python -m pip install --no-index --no-deps --no-build-isolation /path/to/testrivex-0.4.0.tar.gz`. Build dependencies are separate from runtime dependencies. The sdist contains source, documentation, examples and tests, but not the tracked-source ZIP manifest. Verify the archive digest rather than expecting a source ZIP manifest inside the sdist.
