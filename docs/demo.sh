#!/usr/bin/env bash
# Narrated demo run. Usage: ./docs/demo.sh
set -e
cd "$(dirname "$0")/.."
pause() { sleep "${DEMO_PAUSE:-2}"; }
echo "### 1. Pinned baseline"; cat config.toml | sed -n '1,9p'; pause
echo "### 2. Generate"; python generate_visual_tasks.py; pause
echo "### 3. One task"; ls -R generated_tasks/click-import-graph-02 | head -30; cat generated_tasks/click-import-graph-02/instruction.md; pause
echo "### 4. Validate"; python validate_harbor_tasks.py --repo-path workspace/click; pause
if command -v harbor >/dev/null && docker info >/dev/null 2>&1; then
  echo "### 5. Harbor oracle"; harbor run --path generated_tasks --agent oracle --jobs-dir jobs -y
fi
