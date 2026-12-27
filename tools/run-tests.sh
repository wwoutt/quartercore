#!/bin/bash
# Runs all tests, several files at the same time; prints what failed
# Author: wwoutt (2026-12-27), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Usage: tools/run-tests.sh          (offscreen, needs no Corsair hardware and no OpenLinkHub)

cd "$(dirname "$0")/../tests" || exit 1
export QT_QPA_PLATFORM=offscreen PYTHONPATH=..
logs="$(mktemp -d)"
export logs
# test_edge.py takes the longest, so its two big classes run apart
{
  echo "test_edge.EdgeTest"
  echo "test_edge.EditorTest"
  python3 - <<'PY'
import re
names = re.findall(r"^class (\w+)\(unittest\.TestCase", open("test_edge.py", encoding="utf-8").read(), re.M)
print(" ".join("test_edge." + n for n in names if n not in ("EdgeTest", "EditorTest")))
PY
  ls test_*.py | sed 's/\.py$//' | grep -vx test_edge
} > "$logs/list"
i=0
while read -r modules; do
  i=$((i + 1))
  printf '%s\0' "$i $modules"
done < "$logs/list" | xargs -0 -P "${JOBS:-4}" -I{} sh -c '
  set -- {}; log="$logs/$1.log"; shift
  timeout 300 python3 -m unittest "$@" > "$log" 2>&1 || { echo "FAILED $*"; mv "$log" "$log.failed"; }'
cat "$logs"/*.log "$logs"/*.failed 2>/dev/null | awk '/^Ran /{n+=$2} END {print n" tests"}'
if ls "$logs"/*.failed >/dev/null 2>&1; then
  tail -n 60 "$logs"/*.failed
  rm -rf "$logs"
  exit 1
fi
rm -rf "$logs"
