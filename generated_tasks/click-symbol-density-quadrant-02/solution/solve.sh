#!/bin/bash
# Oracle solution: writes the reference answer so `harbor run --agent oracle` must score 1.0.
set -euo pipefail

cat > /workspace/answer.json <<'JSON'
{
  "top_right_modules": [
    "shell_completion.py",
    "termui.py",
    "types.py"
  ],
  "top_right_count": 3,
  "bottom_left_count": 6,
  "top_right_symbol_total": 62
}
JSON
