#!/bin/bash
# Oracle solution: writes the reference answer so `harbor run --agent oracle` must score 1.0.
set -euo pipefail

cat > /workspace/answer.json <<'JSON'
{
  "smallest_module": "_winconsole.py",
  "modules_above_reference": [
    "core.py",
    "decorators.py",
    "parser.py",
    "termui.py",
    "utils.py"
  ],
  "count_above_reference": 5,
  "mean_loc": 959.12
}
JSON
