#!/usr/bin/env python3
"""Visual Task Factory: pinned repo -> AST metrics -> charts -> verified Q&A -> Harbor v0.25 task packages.

    python generate_visual_tasks.py                      # clone + generate
    python generate_visual_tasks.py --repo-path ~/click  # use an existing clone
    python generate_visual_tasks.py --commit <40-char sha>
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tomllib
from pathlib import Path

from vtf import families, metrics, packager, repo

ROOT = Path(__file__).resolve().parent


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=ROOT / "config.toml")
    ap.add_argument("--commit", help="override baseline commit (full 40-char SHA)")
    ap.add_argument("--repo-path", type=Path, help="use this existing clone instead of cloning")
    ap.add_argument("--workspace", type=Path, default=ROOT / "workspace" / "click")
    ap.add_argument("--out", type=Path, default=ROOT / "generated_tasks")
    ap.add_argument("--data-out", type=Path, default=ROOT / "data" / "metrics.json")
    ap.add_argument("--text-out", type=Path, default=ROOT / "eval" / "text_views",
                    help="text rendering of each chart's data, used only by evaluate_models.py --modality text")
    args = ap.parse_args(argv)

    cfg = tomllib.loads(Path(args.config).read_text(encoding="utf-8"))
    commit = args.commit or cfg["repo"]["commit"]

    print(f"[1/5] checkout {cfg['repo']['name']} @ {commit}")
    rp = repo.checkout(cfg["repo"]["url"], commit, args.workspace, args.repo_path)
    describe = cfg["repo"].get("tag") or commit[:7]      # machine-independent (git describe depends on which tags were fetched)

    print("[2/5] AST metrics")
    ms = metrics.extract(rp, cfg["repo"]["package_dir"], cfg["repo"]["package"])
    args.data_out.parent.mkdir(parents=True, exist_ok=True)
    args.data_out.write_text(json.dumps({"repo": cfg["repo"]["name"], "commit": commit, "describe": describe,
                                         "modules": [m.to_json() for m in ms]}, indent=2) + "\n", encoding="utf-8")
    print(f"      {len(ms)} modules, {sum(m.loc for m in ms)} LOC, {sum(len(m.imports) for m in ms)} import edges")

    src = f"{cfg['repo']['name']} @ {commit[:7]}"
    print("[3/5] building task families + ground truth")
    tasks = families.build_all(ms, src)

    print("[4/5] rendering charts and packaging Harbor tasks")
    if args.out.exists():
        shutil.rmtree(args.out)
    args.out.mkdir(parents=True)
    manifest = []
    if args.text_out.exists():
        shutil.rmtree(args.text_out)
    args.text_out.mkdir(parents=True)
    for t in tasks:
        d = packager.write_task(t, args.out, cfg, commit, describe)
        (args.text_out / f"{d.name}.md").write_text(t.text_view, encoding="utf-8")
        manifest.append({"task": d.name, "family": t.family, "difficulty": t.difficulty, "images": list(t.images), "fields": list(t.answer)})
        print(f"      + {d.name:42s} {t.difficulty:7s} {len(t.answer)} fields")
    (args.out / "manifest.json").write_text(json.dumps({"commit": commit, "tasks": manifest}, indent=2) + "\n", encoding="utf-8")

    print(f"[5/5] done: {len(tasks)} tasks in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
