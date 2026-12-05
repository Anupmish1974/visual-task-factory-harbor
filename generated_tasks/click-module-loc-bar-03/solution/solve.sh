#!/bin/bash
# Oracle solution: writes the reference answer so `harbor run --agent oracle` must score 1.0.
set -euo pipefail

cat > /workspace/answer.json <<'JSON'
{
  "smallest_module": "_utils.py",
  "smallest_lines": 45,
  "largest_shown_module": "exceptions.py",
  "largest_shown_lines": 378,
  "ratio_largest_to_smallest": 8.4
}
JSON
