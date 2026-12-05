#!/bin/bash
# Oracle solution: writes the reference answer so `harbor run --agent oracle` must score 1.0.
set -euo pipefail

cat > /workspace/answer.json <<'JSON'
{
  "most_imported_module": "utils.py",
  "most_imported_in_degree": 6,
  "total_edges": 24,
  "core_imports": [
    "decorators.py",
    "exceptions.py",
    "parser.py",
    "shell_completion.py",
    "termui.py",
    "types.py",
    "utils.py"
  ]
}
JSON
