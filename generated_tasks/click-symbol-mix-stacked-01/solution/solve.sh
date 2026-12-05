#!/bin/bash
# Oracle solution: writes the reference answer so `harbor run --agent oracle` must score 1.0.
set -euo pipefail

cat > /workspace/answer.json <<'JSON'
{
  "most_classes_module": "types.py",
  "most_classes_count": 22,
  "total_classes": 48,
  "total_functions": 77,
  "class_share_percent_of_most_classes_module": 84.62
}
JSON
