#!/bin/bash
# Oracle solution: writes the reference answer so `harbor run --agent oracle` must score 1.0.
set -euo pipefail

cat > /workspace/answer.json <<'JSON'
{
  "largest_module": "core.py",
  "largest_lines": 3825,
  "second_largest_module": "types.py",
  "second_largest_lines": 1437,
  "line_difference": 2388,
  "total_lines": 7256
}
JSON
