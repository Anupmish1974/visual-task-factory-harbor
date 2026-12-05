#!/bin/bash
# Oracle solution: writes the reference answer so `harbor run --agent oracle` must score 1.0.
set -euo pipefail

cat > /workspace/answer.json <<'JSON'
{
  "modules_with_more_classes_than_functions": [
    "core.py",
    "exceptions.py",
    "testing.py"
  ],
  "count": 3,
  "total_symbols_shown": 114
}
JSON
