#!/bin/bash
# Oracle solution: writes the reference answer so `harbor run --agent oracle` must score 1.0.
set -euo pipefail

cat > /workspace/answer.json <<'JSON'
{
  "top_right_modules": [
    "_compat.py",
    "core.py",
    "decorators.py",
    "shell_completion.py",
    "termui.py",
    "types.py"
  ],
  "top_right_count": 6,
  "top_left_count": 1,
  "bottom_right_count": 4,
  "bottom_left_count": 5,
  "highest_loc_per_symbol_module": "core.py",
  "highest_loc_per_symbol_value": 347.73
}
JSON
