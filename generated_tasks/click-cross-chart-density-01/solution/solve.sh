#!/bin/bash
# Oracle solution: writes the reference answer so `harbor run --agent oracle` must score 1.0.
set -euo pipefail

cat > /workspace/answer.json <<'JSON'
{
  "highest_density_module": "decorators.py",
  "highest_density_symbols_per_100_loc": 3.36,
  "lowest_density_module": "core.py",
  "lowest_density_symbols_per_100_loc": 0.29
}
JSON
