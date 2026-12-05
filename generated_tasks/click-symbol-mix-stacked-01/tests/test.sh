#!/bin/bash
# Harbor verifier entrypoint: runs the pytest suite and writes a binary reward.
set -uo pipefail

mkdir -p /logs/verifier

if python3 -m pytest /tests/test_outputs.py -rA -q --tb=short; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
exit 0
