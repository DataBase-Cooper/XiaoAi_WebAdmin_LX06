#!/bin/sh
# Full-shell regression: cleanup reaps only recorder-owned processes and
# removes its marker after cue failure; success obeys ready/cue/gate order.
set -eu
: "${WW_TEST_ROOT:?set WW_TEST_ROOT to a local POSIX scratch directory}"
repo=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
exec env LX06_TEST_SCRATCH="$WW_TEST_ROOT" python3 "$repo/tests/test_ww_enrollment_prompt.py"
