#!/bin/bash
# Oracle solution: writes the reference answer so `harbor run --agent oracle` must score 1.0.
set -euo pipefail

cat > /workspace/answer.json <<'JSON'
{
  "shortest_path_length": 3,
  "reachable_from_termui_count": 10,
  "formatting_can_reach_utils": true
}
JSON
