#!/usr/bin/env bash
# Run every generated task through the real Harbor oracle (needs Docker + network for the python base image).
#   pip install harbor==0.25.0 && ./scripts/run_oracle_all.sh
set -euo pipefail
cd "$(dirname "$0")/.."
harbor lint generated_tasks/click-*
harbor run --path generated_tasks --agent oracle --jobs-dir jobs -y
echo "Expect: Mean 1.000 across all tasks. Try a real model agent, e.g.:"
echo "  harbor run --path generated_tasks --agent claude-code --model anthropic/claude-sonnet-4-5 -y"
