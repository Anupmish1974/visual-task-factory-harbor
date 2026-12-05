"""Write one Harbor v0.25 task directory per Task."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from .families import Task

TEMPLATES = Path(__file__).parent / "templates"

PLACEHOLDER = {"int": "<integer>", "float": "<number, 2 decimals>", "str": "<string>",
               "sorted_list": ["<string>", "..."], "list": ["<string>", "..."], "bool": "<true|false>"}


def _toml_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def _toml_list(xs) -> str:
    return "[" + ", ".join(_toml_str(x) for x in xs) + "]"


def instruction_md(t: Task) -> str:
    schema = {k: PLACEHOLDER[v] for k, v in t.kinds.items()}
    defs = "\n".join(f"- {d}" for d in t.definitions)
    qs = "\n".join(f"{i}. {q}" for i, q in enumerate(t.questions, 1))
    return f"""# {t.title}

{t.intro}

## Definitions
{defs}

## Questions
{qs}

## Output
Write your final answers to `/workspace/answer.json` as a single JSON object with exactly these keys:

```json
{json.dumps(schema, indent=2)}
```

Rules:
- Module names are file names including the `.py` extension (for example `core.py`).
- Lists of names must be sorted alphabetically.
- Integers and decimals must be JSON numbers (`3`, `12.5`), not strings (`"3"`). Booleans are the JSON literals `true` / `false`.
- Round decimals to 2 places. Do not add comments or extra text to the JSON file.
- Use only the information in the provided image(s); the answer must be derivable from them.
"""


def task_toml(t: Task, cfg: dict, commit: str, describe: str) -> str:
    h, r = cfg["harbor"], cfg["repo"]
    n = len(t.images)
    return f'''schema_version = {_toml_str(h["schema_version"])}
artifacts = ["/workspace/answer.json"]

[task]
name = {_toml_str(h["org"] + "/" + "click-" + t.slug)}
description = {_toml_str(t.title + " - visual reasoning over a chart rendered from " + r["name"] + " @ " + commit[:7])}
authors = [{{ name = {_toml_str(h["author_name"])}, email = {_toml_str(h["author_email"])} }}]
keywords = {_toml_list(["visual-qa", "multimodal", "benchmark", "harbor", r["package"], t.family] + t.tags)}

[metadata]
difficulty = {_toml_str(t.difficulty)}
difficulty_explanation = {_toml_str(t.why_hard)}
solution_explanation = {_toml_str(t.solution_note)}
verification_explanation = "Deterministic pytest verifier compares each JSON field with a ground truth computed by AST analysis of the pinned commit (ints exact, floats +-0.01, lists exact after sorting). Binary reward."
category = "visual-reasoning"
family = {_toml_str(t.family)}
num_images = {n}
source_repo = {_toml_str(r["url"].removesuffix(".git"))}
base_commit = {_toml_str(commit)}
baseline_describe = {_toml_str(describe)}

[verifier]
timeout_sec = 120.0
environment_mode = "separate"

[verifier.environment]
cpus = 1
memory_mb = 1024

[agent]
timeout_sec = 900.0

[environment]
build_timeout_sec = 600.0
os = "linux"
cpus = 1
memory_mb = 2048
storage_mb = 2048
'''


def dockerfile(t: Task) -> str:
    copies = "\n".join(f"COPY {name} /workspace/{name}" for name in t.images)
    return f"""FROM python:3.11-slim

WORKDIR /workspace

# The agent only receives the rendered chart image(s) - never the source repo or the answer.
{copies}
"""


def solve_sh(t: Task) -> str:
    return f"""#!/bin/bash
# Oracle solution: writes the reference answer so `harbor run --agent oracle` must score 1.0.
set -euo pipefail

cat > /workspace/answer.json <<'JSON'
{json.dumps(t.answer, indent=2)}
JSON
"""


def write_task(t: Task, out: Path, cfg: dict, commit: str, describe: str) -> Path:
    d = out / f"click-{t.slug}"
    if d.exists():
        shutil.rmtree(d)
    (d / "environment").mkdir(parents=True)
    (d / "solution").mkdir()
    (d / "tests").mkdir()
    t.render(d / "environment")
    (d / "instruction.md").write_text(instruction_md(t), encoding="utf-8")
    (d / "task.toml").write_text(task_toml(t, cfg, commit, describe), encoding="utf-8")
    (d / "environment" / "Dockerfile").write_text(dockerfile(t), encoding="utf-8")
    (d / "solution" / "solve.sh").write_text(solve_sh(t), encoding="utf-8")
    shutil.copy(TEMPLATES / "test.sh", d / "tests" / "test.sh")
    shutil.copy(TEMPLATES / "test_outputs.py", d / "tests" / "test_outputs.py")
    shutil.copy(TEMPLATES / "tests.Dockerfile", d / "tests" / "Dockerfile")
    spec = {"answer_file": "answer.json", "fields": {k: {"kind": t.kinds[k], "value": v} for k, v in t.answer.items()}}
    (d / "tests" / "expected.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    for p in (d / "solution" / "solve.sh", d / "tests" / "test.sh"):
        p.chmod(0o755)
    assert set(t.kinds) == set(t.answer), f"{t.slug}: schema/answer key mismatch"
    return d
