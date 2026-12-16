#!/usr/bin/env bash
# Use only a maintainer-controlled checkout, interpreter and environment.
set -eu
if [[ -z "${TRX_ACTION_PATH:-}" ]]; then
  printf '%s\n' 'Overall gate: INVALID (missing trusted action path)'
  exit 2
fi
exec python -I -S -c 'import sys; sys.path.insert(0, sys.argv[1]); from testrivex_ci_gate import main; sys.exit(main())' "$TRX_ACTION_PATH"
