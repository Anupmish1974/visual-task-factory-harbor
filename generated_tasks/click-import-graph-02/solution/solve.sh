#!/bin/bash
# Oracle solution: writes the reference answer so `harbor run --agent oracle` must score 1.0.
set -euo pipefail

cat > /workspace/answer.json <<'JSON'
{
  "mutual_import_pairs": [
    "core.py<->decorators.py",
    "core.py<->exceptions.py",
    "core.py<->globals.py",
    "core.py<->parser.py",
    "core.py<->shell_completion.py",
    "core.py<->types.py",
    "exceptions.py<->utils.py"
  ],
  "mutual_pair_count": 7,
  "modules_importing_utils": [
    "core.py",
    "decorators.py",
    "exceptions.py",
    "shell_completion.py",
    "termui.py",
    "testing.py",
    "types.py"
  ],
  "total_edges": 36
}
JSON
