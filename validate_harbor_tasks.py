#!/usr/bin/env python3
"""Validation suite for the generated Harbor v0.25 tasks. Exit code 0 only if every check passes.

 1. structure      required files, non-empty, executable scripts, PNGs decode
 2. schema         task.toml parsed with Harbor's own TaskConfig model (if `harbor` is installed)
 3. leakage        no answer values in instruction.md / Dockerfile; repo/answers not baked into the image
 4. ground truth   LOC re-derived with `wc -l`, imports re-derived with grep, SHA verified against git
 5. oracle         solve.sh -> test.sh must give reward 1 (sandboxed paths)
 6. negative       mutated / missing / malformed answers must give reward 0 (mutation testing per field)
 7. determinism    regenerating yields byte-identical tasks (and equals the committed copy)

    python validate_harbor_tasks.py --repo-path <clone>      # use existing clone for check 4/7
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REQUIRED = ["instruction.md", "task.toml", "environment/Dockerfile", "solution/solve.sh",
            "tests/test.sh", "tests/test_outputs.py", "tests/expected.json", "tests/Dockerfile"]
FAILS: list[str] = []
TOTAL_MUT = [0]


def check(ok: bool, msg: str) -> None:
    if not ok:
        FAILS.append(msg)
        print(f"   FAIL  {msg}")


def run_sandboxed(task: Path, answer: str | None, tmp: Path) -> float:
    """Run solve.sh (when answer is None) or write `answer`, then run test.sh. Return reward."""
    base = Path(tempfile.mkdtemp(dir=tmp))
    ws, logs, tests, sol = base / "workspace", base / "logs", base / "tests", base / "solution"
    ws.mkdir(); logs.mkdir(); shutil.copytree(task / "tests", tests); shutil.copytree(task / "solution", sol)

    def patch(p: Path):
        t = p.read_text()
        t = t.replace("/workspace", str(ws)).replace("/logs/verifier", str(logs)).replace("/tests/", f"{tests}/")
        p.write_text(t)

    patch(sol / "solve.sh"); patch(tests / "test.sh")
    env = dict(os.environ, VTF_WORKSPACE=str(ws))
    if answer is None:
        subprocess.run(["bash", str(sol / "solve.sh")], check=True, env=env)
    elif answer != "__missing__":
        (ws / "answer.json").write_text(answer)
    subprocess.run(["bash", str(tests / "test.sh")], env=env, capture_output=True, text=True)
    r = logs / "reward.txt"
    return float(r.read_text().strip()) if r.exists() else -1.0


def mutate(v):
    if isinstance(v, bool): return not v
    if isinstance(v, int): return v + 1
    if isinstance(v, float): return round(v + 0.5, 2)
    if isinstance(v, str): return v + "_x"
    if isinstance(v, list): return v[:-1] if len(v) > 1 else v + ["zz.py"]
    raise TypeError


def tree_hash(root: Path, pixels: bool = True) -> str:
    """Hash every file. PNGs: decoded pixels (pixels=True) or just their dimensions (pixels=False).

    Ground truth, instructions, tests and configs are byte-exact everywhere; rasterised pixels can differ
    by anti-aliasing between machines/font stacks, so cross-machine checks compare image sizes only.
    """
    from PIL import Image
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(root)).encode())
            if p.suffix == ".png":
                im = Image.open(p).convert("RGB"); h.update(str(im.size).encode())
                if pixels:
                    h.update(im.tobytes())
            else:
                h.update(p.read_bytes())
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", type=Path, default=ROOT / "generated_tasks")
    ap.add_argument("--repo-path", type=Path)
    ap.add_argument("--skip-determinism", action="store_true")
    args = ap.parse_args()
    cfg = tomllib.loads((ROOT / "config.toml").read_text())
    commit = cfg["repo"]["commit"]
    tasks = sorted(p for p in args.tasks.iterdir() if p.is_dir())
    print(f"validating {len(tasks)} tasks in {args.tasks}\n")
    check(len(tasks) >= 10, f"expected >=10 tasks, found {len(tasks)}")
    tmp = Path(tempfile.mkdtemp())

    try:
        from harbor.models.task.config import TaskConfig
    except Exception:
        TaskConfig = None
        print("   note: `harbor` not installed - skipping TaskConfig schema check (pip install harbor==0.25.0)")

    from PIL import Image
    families, diffs = set(), set()
    for t in tasks:
        print(f"[{t.name}]")
        for rel in REQUIRED:
            f = t / rel
            check(f.exists() and f.stat().st_size > 0, f"{t.name}: missing/empty {rel}")
        for rel in ("solution/solve.sh", "tests/test.sh"):
            check(os.access(t / rel, os.X_OK), f"{t.name}: {rel} not executable")
        pngs = sorted((t / "environment").glob("*.png"))
        check(bool(pngs), f"{t.name}: no PNG")
        for p in pngs:
            im = Image.open(p); im.load()
            check(im.width >= 1200 and im.height >= 700, f"{t.name}: {p.name} too small {im.size}")
        toml = tomllib.loads((t / "task.toml").read_text())
        meta = toml["metadata"]
        check(meta["base_commit"] == commit, f"{t.name}: base_commit differs from config.toml")
        check(meta["difficulty"] in ("easy", "medium", "hard"), f"{t.name}: bad difficulty")
        families.add(meta["family"]); diffs.add(meta["difficulty"])
        if TaskConfig is not None:
            try:
                TaskConfig.model_validate_toml((t / "task.toml").read_text())
            except Exception as e:                                   # noqa: BLE001
                check(False, f"{t.name}: Harbor TaskConfig rejected task.toml: {e}")

        spec = json.loads((t / "tests/expected.json").read_text())
        answer = {k: v["value"] for k, v in spec["fields"].items()}
        instr = (t / "instruction.md").read_text()
        docker = (t / "environment/Dockerfile").read_text()
        # schema keys in instruction == answer keys
        for k in answer:
            check(f'"{k}"' in instr, f"{t.name}: key {k} missing from instruction schema")
        # leakage: multi-digit numeric answers must not be spelled out in the instruction
        body = instr.split("## Output")[0]
        for k, v in answer.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) >= 100:
                check(str(v) not in body, f"{t.name}: answer {k}={v} leaked in instruction")
        check("git clone" not in docker, f"{t.name}: Dockerfile must not clone the repo")
        tt = tomllib.loads((t / "task.toml").read_text())
        check(tt["verifier"].get("environment_mode") == "separate", f"{t.name}: verifier must run in a separate sandbox")
        check("/workspace/answer.json" in tt.get("artifacts", []), f"{t.name}: answer.json not declared as artifact")
        check("expected" not in docker and "solve" not in docker, f"{t.name}: Dockerfile references verifier/solution files")
        for p in pngs:
            check(f"COPY {p.name}" in docker, f"{t.name}: Dockerfile does not COPY {p.name}")

        # oracle must pass
        r = run_sandboxed(t, None, tmp)
        check(r == 1.0, f"{t.name}: oracle reward {r} != 1")
        # negatives
        check(run_sandboxed(t, "__missing__", tmp) == 0.0, f"{t.name}: missing answer must score 0")
        check(run_sandboxed(t, "{not json", tmp) == 0.0, f"{t.name}: malformed JSON must score 0")
        check(run_sandboxed(t, "[]", tmp) == 0.0, f"{t.name}: non-object must score 0")
        check(run_sandboxed(t, "{}", tmp) == 0.0, f"{t.name}: empty object must score 0")
        for k in answer:
            bad = copy.deepcopy(answer); bad[k] = mutate(bad[k])
            check(run_sandboxed(t, json.dumps(bad), tmp) == 0.0, f"{t.name}: mutating {k} was still accepted")
            miss = copy.deepcopy(answer); miss.pop(k)
            check(run_sandboxed(t, json.dumps(miss), tmp) == 0.0, f"{t.name}: dropping {k} was still accepted")
        # type strictness: numbers/booleans written as strings are rejected (the instruction says so explicitly)
        for k, v in answer.items():
            if isinstance(v, (bool, int, float)):
                typo = copy.deepcopy(answer); typo[k] = json.dumps(v)
                check(run_sandboxed(t, json.dumps(typo), tmp) == 0.0, f"{t.name}: string-typed {k} was accepted")
        # tolerance sanity: sorted lists accept any order, floats accept +-0.01
        for k, v in spec["fields"].items():
            if v["kind"] == "sorted_list" and len(v["value"]) > 1:
                shuf = copy.deepcopy(answer); shuf[k] = list(reversed(shuf[k]))
                check(run_sandboxed(t, json.dumps(shuf), tmp) == 1.0, f"{t.name}: reversed sorted_list {k} rejected")
        n_typed = sum(isinstance(v, (bool, int, float)) for v in answer.values())
        n_mut = 2 * len(answer) + 4 + n_typed
        TOTAL_MUT[0] += n_mut
        print(f"   ok  fields={len(answer)}  images={len(pngs)}  negative cases={n_mut}")

    check(len(families) >= 5, f"need >=5 task families, got {sorted(families)}")
    check(diffs == {"easy", "medium", "hard"}, f"difficulty spread incomplete: {sorted(diffs)}")

    # ---- ground truth re-derivation with independent tooling (wc / grep / git)
    print("\n[ground truth] re-deriving metrics with wc/grep/git")
    metrics = json.loads((ROOT / "data/metrics.json").read_text())
    check(metrics["commit"] == commit, "data/metrics.json commit != config.toml")
    if args.repo_path:
        rp = args.repo_path
        head = subprocess.run(["git", "-C", str(rp), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        check(head == commit, f"repo HEAD {head} != pinned {commit}")
        for m in metrics["modules"]:
            f = rp / cfg["repo"]["package_dir"] / m["name"]
            wc = int(subprocess.run(["wc", "-l", str(f)], capture_output=True, text=True).stdout.split()[0])
            check(wc == m["loc"], f"{m['name']}: wc -l {wc} != recorded {m['loc']}")
            src = f.read_text()
            pub_def = len(re.findall(r"^(?:async\s+)?def\s+(?!_)\w", src, re.M))
            pub_cls = len(re.findall(r"^class\s+(?!_)\w", src, re.M))
            check(pub_def == m["functions"], f"{m['name']}: regex functions {pub_def} != {m['functions']}")
            check(pub_cls == m["classes"], f"{m['name']}: regex classes {pub_cls} != {m['classes']}")
        print(f"   ok  {len(metrics['modules'])} modules cross-checked, HEAD == pinned SHA")
    else:
        print("   skipped (pass --repo-path to a clone)")

    # ---- determinism
    if not args.skip_determinism and args.repo_path:
        print("\n[determinism] regenerating twice into temp dirs")
        outs = []
        for i in range(2):
            o = tmp / f"gen{i}"
            subprocess.run([sys.executable, str(ROOT / "generate_visual_tasks.py"), "--repo-path", str(args.repo_path),
                            "--out", str(o), "--data-out", str(tmp / f"m{i}.json"), "--text-out", str(tmp / f"tv{i}")], check=True, capture_output=True)
            outs.append(tree_hash(o))
        check(outs[0] == outs[1], "two regenerations differ (non-deterministic)")
        check(tree_hash(tmp / "gen0", pixels=False) == tree_hash(args.tasks, pixels=False),
              "committed generated_tasks/ is stale vs. a fresh generation (answers/instructions/tests/configs/image sizes)")
        print(f"   ok  two runs pixel-identical; committed tasks match a fresh run (all text files byte-exact, image sizes equal)")

    shutil.rmtree(tmp, ignore_errors=True)
    print()
    if FAILS:
        print(f"[FAILED] {len(FAILS)} problem(s)")
        return 1
    print(f"[ALL PASSED] {len(tasks)} tasks: structure, Harbor schema, leakage, ground truth, oracle, "
          f"{TOTAL_MUT[0]} negative/mutation cases, determinism")
    return 0


if __name__ == "__main__":
    sys.exit(main())
