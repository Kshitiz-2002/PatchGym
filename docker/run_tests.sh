#!/bin/sh
# usage: run_tests.sh SECONDS TARGET...     (a one-line nonce arrives on stdin)
# Output is cut at 200 kB, but still drained so pytest is not blocked by a full pipe.
seconds="$1"
shift
cd /work/project || exit 1
timeout -k 2 "$seconds" python -m pytest -c /opt/patchgym/pytest.ini \
    --rootdir=/work/project "$@" 3>&2 2>&1 | { head -c 200000; cat >/dev/null; }
