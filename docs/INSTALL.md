# Installation

## Source (no installation needed)

Extract the reviewed source archive. Run any `guardian_*.py` script with Python 3.13.5. No runtime dependencies are required. Verify the supplied SHA-256 before extracting. The distribution is `guardian-evidence-check`; PyPI availability is not confirmed.

## Local wheel

Create a virtual environment with Python 3.13.5. Install the exact reviewed wheel from disk, with no index lookup:

```sh
python -m venv .venv
.venv/bin/python -m pip install --no-index --no-deps /path/to/guardian_evidence_check-0.3.1-py3-none-any.whl
.venv/bin/guardian-benchmark
```

On Windows the virtual environment executables are under `Scripts`; Windows qualification is outstanding. The wheel includes six console commands and the benchmark corpus. Examples and tests are in the source archive. Do not confuse local installation with a published PyPI package. To build from source, use a trusted locally installed setuptools (77 or newer) and wheel: `python -m pip wheel --no-index --no-deps --no-build-isolation . -w dist`. The build tooling is separate from runtime dependencies.
