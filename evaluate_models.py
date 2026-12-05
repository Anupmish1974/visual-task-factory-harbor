#!/usr/bin/env python3
"""Measure how multimodal models do on the generated tasks - and *why* they fail.

Every task is sent exactly as an agent sees it (instruction.md + PNG files) and scored with the same field rules
as tests/test_outputs.py (ints exact, floats +-0.01, sorted lists order-free, numbers must be JSON numbers).

Perception ablation (--modality both): each task is also sent with the image(s) replaced by the exact data drawn
in them (eval/text_views/<task>.md). A task the model solves from text but fails from the image is a
*perception* failure; failing both is a *reasoning* failure. This separates "cannot read the chart" from
"cannot do the maths".

Providers (stdlib HTTP only - no SDK needed):
    anthropic   ANTHROPIC_API_KEY     e.g. --model claude-sonnet-5-5
    openai      OPENAI_API_KEY        e.g. --model gpt-5
    gemini      GEMINI_API_KEY        e.g. --model gemini-2.5-flash   (free tier at aistudio.google.com)
    openrouter  OPENROUTER_API_KEY    e.g. --model qwen/qwen2.5-vl-72b-instruct
    compat      any OpenAI-compatible endpoint: --base-url URL --api-key-env VAR

Examples:
    python evaluate_models.py --dry-run                                   # oracle answers, must be 100%
    python evaluate_models.py --provider gemini --model gemini-2.5-flash --modality both --runs 3
    python evaluate_models.py --report results/*.json                     # findings.md + findings.png
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import time
import tomllib
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOL = 0.01
PROVIDERS = {
    "anthropic": (os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com"), "ANTHROPIC_API_KEY"),
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "compat": (None, None),
}


# ------------------------------------------------------------------ scoring (mirrors tests/test_outputs.py)
def field_ok(kind, got, want):
    num = isinstance(got, (int, float)) and not isinstance(got, bool)
    try:
        if kind == "int":
            return num and float(got).is_integer() and int(got) == want
        if kind == "float":
            return num and abs(float(got) - want) <= TOL + 1e-9
        if kind == "str":
            return isinstance(got, str) and got.strip() == want
        if kind == "bool":
            return isinstance(got, bool) and got is want
        if kind == "sorted_list":
            return isinstance(got, list) and all(isinstance(x, str) for x in got) and sorted(x.strip() for x in got) == want
        if kind == "list":
            return isinstance(got, list) and [str(x).strip() for x in got] == want
    except Exception:  # noqa: BLE001
        return False
    return False


def parse_json(text, keys):
    """Best JSON object in a reply: prefer fenced blocks, else any decodable object; most expected keys wins."""
    if not text:
        return None
    dec, cands = json.JSONDecoder(), []
    for block in re.findall(r"```(?:json)?\s*(.*?)```", text, re.S):
        try:
            cands.append(json.loads(block))
        except json.JSONDecodeError:
            pass
    if not cands:
        for i, ch in enumerate(text):
            if ch == "{":
                try:
                    obj, _ = dec.raw_decode(text[i:])
                    cands.append(obj)
                except json.JSONDecodeError:
                    continue
    cands = [c for c in cands if isinstance(c, dict)]
    return max(cands, key=lambda c: len(set(c) & set(keys)), default=None)


def score(spec, ans):
    if not isinstance(ans, dict):
        return {k: False for k in spec["fields"]}
    return {k: field_ok(v["kind"], ans.get(k), v["value"]) for k, v in spec["fields"].items()}


def diagnose(spec, ans):
    """Short label per wrong field: missing / type / off-by-N / wrong-item etc."""
    out = {}
    for k, v in spec["fields"].items():
        if not isinstance(ans, dict) or k not in ans:
            out[k] = "missing"
            continue
        got, want, kind = ans[k], v["value"], v["kind"]
        if field_ok(kind, got, want):
            continue
        if kind in ("int", "float") and isinstance(got, str):
            out[k] = "number-as-string"
        elif kind in ("int", "float") and isinstance(got, (int, float)) and not isinstance(got, bool):
            out[k] = f"off by {round(float(got) - want, 2):+g}"
        elif kind in ("sorted_list", "list") and isinstance(got, list):
            g, w = set(map(str, got)), set(want)
            out[k] = f"missed {sorted(w - g)} extra {sorted(g - w)}"
        else:
            out[k] = f"got {got!r}"
    return out


# ------------------------------------------------------------------ prompts
def build_prompt(task_dir: Path, modality: str):
    instr = (task_dir / "instruction.md").read_text(encoding="utf-8")
    instr = instr.replace("Write your final answers to `/workspace/answer.json` as", "Reply with ONLY, in a ```json block,")
    parts = []
    if modality == "image":
        for png in sorted((task_dir / "environment").glob("*.png")):
            parts.append(("text", f"Image `{png.name}`:"))
            parts.append(("image", base64.b64encode(png.read_bytes()).decode()))
    else:
        tv = ROOT / "eval" / "text_views" / f"{task_dir.name}.md"
        instr = instr.replace("Use only the information in the provided image(s); the answer must be derivable from them.",
                              "The image(s) are replaced by the exact data they show, given above; use only that data.")
        parts.append(("text", "The chart image(s) for this task are given as the exact underlying data instead:\n\n" + tv.read_text(encoding="utf-8")))
    parts.append(("text", instr))
    return parts


# ------------------------------------------------------------------ HTTP clients (stdlib only)
def _post(url, headers, body, timeout=300):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"content-type": "application/json", **headers})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (408, 409, 429, 500, 502, 503, 504, 529) and attempt < 5:
                time.sleep(min(60, 4 * 2 ** attempt))
                continue
            raise RuntimeError(f"HTTP {e.code}: {e.read()[:400]!r}") from None
        except (urllib.error.URLError, TimeoutError):
            if attempt < 5:
                time.sleep(min(60, 4 * 2 ** attempt))
                continue
            raise


def ask(args, parts):
    base, key_env = PROVIDERS[args.provider]
    base = (args.base_url or base or "").rstrip("/")
    key = os.environ.get(args.api_key_env or key_env or "", "")
    if not base or not key:
        sys.exit(f"set {args.api_key_env or key_env} (and --base-url for compat)")
    if args.provider == "anthropic":
        content = [{"type": "text", "text": v} if t == "text" else
                   {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": v}} for t, v in parts]
        body = {"model": args.model, "max_tokens": args.max_tokens, "messages": [{"role": "user", "content": content}]}
        if args.temperature is not None:
            body["temperature"] = args.temperature
        r = _post(f"{base}/v1/messages", {"x-api-key": key, "anthropic-version": "2023-06-01"}, body)
        return "".join(b.get("text", "") for b in r.get("content", []) if b.get("type") == "text")
    content = [{"type": "text", "text": v} if t == "text" else
               {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{v}"}} for t, v in parts]
    body = {"model": args.model, "messages": [{"role": "user", "content": content}]}
    body["max_completion_tokens" if args.provider == "openai" else "max_tokens"] = args.max_tokens
    if args.temperature is not None:
        body["temperature"] = args.temperature
    r = _post(f"{base}/chat/completions", {"authorization": f"Bearer {key}"}, body)
    msg = r["choices"][0]["message"]["content"]
    return msg if isinstance(msg, str) else "".join(p.get("text", "") for p in msg or [])


# ------------------------------------------------------------------ run
def run(args):
    tasks = sorted(p for p in args.tasks.iterdir() if p.is_dir() and (p / "task.toml").exists())
    if args.only:
        tasks = [t for t in tasks if any(s in t.name for s in args.only)]
    modalities = ["image", "text"] if args.modality == "both" else [args.modality]
    name = "dry-run" if args.dry_run else f"{args.provider}_{args.model}".replace("/", "_").replace(":", "_")
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    raw_path = out / f"{name}.json"
    rows = []
    for d in tasks:
        spec = json.loads((d / "tests/expected.json").read_text())
        meta = tomllib.loads((d / "task.toml").read_text())
        for modality in modalities:
            for run_i in range(args.runs):
                t0 = time.time()
                if args.dry_run:
                    reply, ans = "(oracle)", {k: v["value"] for k, v in spec["fields"].items()}
                else:
                    try:
                        reply = ask(args, build_prompt(d, modality))
                    except Exception as e:  # noqa: BLE001 - one failed call must not kill the sweep
                        reply = f"ERROR: {e}"
                    ans = parse_json(reply, spec["fields"])
                per = score(spec, ans)
                rows.append({"task": d.name, "family": meta["metadata"]["family"], "difficulty": meta["metadata"]["difficulty"],
                             "skills": meta["task"]["keywords"][6:], "modality": modality, "run": run_i,
                             "fields": per, "errors": diagnose(spec, ans), "reward": float(all(per.values())),
                             "field_acc": sum(per.values()) / len(per), "seconds": round(time.time() - t0, 1),
                             "reply": reply[-4000:]})
                r = rows[-1]
                print(f"{d.name:36s} {modality:5s} run{run_i} reward={r['reward']:.0f} fields={sum(per.values())}/{len(per)} "
                      f"{'; '.join(f'{k}: {v}' for k, v in r['errors'].items())[:110]}")
                raw_path.write_text(json.dumps({"model": name, "runs": args.runs, "rows": rows}, indent=2))
    md = summarize({name: rows})
    (out / f"{name}.md").write_text(md)
    print("\n" + md.split("\n## ")[0])
    return 0


# ------------------------------------------------------------------ reporting
def _agg(rows, key):
    g = defaultdict(list)
    for r in rows:
        g[r[key]].append(r)
    return {k: (sum(x["reward"] for x in v) / len(v), sum(x["field_acc"] for x in v) / len(v), len(v)) for k, v in sorted(g.items())}


def summarize(by_model: dict) -> str:
    md = ["# Model evaluation findings\n",
          "Reward = all fields of a task correct (binary, as in Harbor). Field acc = share of individual answers correct.\n",
          "## Overall\n", "| model | modality | task reward | field acc | n |", "|---|---|---|---|---|"]
    for m, rows in by_model.items():
        for mod, (rw, fa, n) in _agg(rows, "modality").items():
            md.append(f"| {m} | {mod} | {rw:.0%} | {fa:.0%} | {n} |")
    for key in ("difficulty", "family", "task"):
        md += [f"\n## By {key}\n", f"| model | {key} | image reward | text reward | perception gap |", "|---|---|---|---|---|"]
        for m, rows in by_model.items():
            img = _agg([r for r in rows if r["modality"] == "image"], key)
            txt = _agg([r for r in rows if r["modality"] == "text"], key)
            for k in sorted(set(img) | set(txt)):
                a = img.get(k, (None,))[0]
                b = txt.get(k, (None,))[0]
                gap = f"{(b - a) * 100:+.0f} pts" if a is not None and b is not None else "-"
                md.append(f"| {m} | {k} | {'-' if a is None else f'{a:.0%}'} | {'-' if b is None else f'{b:.0%}'} | {gap} |")
    md += ["\n## Failure attribution (per task, majority over runs)\n",
           "*perception*: solved from the data table but not from the image. *reasoning*: failed even with the data table.\n",
           "| model | task | verdict |", "|---|---|---|"]
    for m, rows in by_model.items():
        byt = defaultdict(lambda: defaultdict(list))
        for r in rows:
            byt[r["task"]][r["modality"]].append(r["reward"])
        for t, mods in sorted(byt.items()):
            ok = {mod: sum(v) / len(v) >= 0.5 for mod, v in mods.items()}
            if "image" in ok and "text" in ok:
                verdict = ("solved" if ok["image"] else "perception failure") if ok["text"] else ("reasoning failure" if not ok["image"] else "solved (image only)")
            else:
                verdict = "solved" if all(ok.values()) else "failed"
            md.append(f"| {m} | {t} | {verdict} |")
    md += ["\n## Most frequent wrong fields\n", "| model | task.field | times wrong | example error |", "|---|---|---|---|"]
    for m, rows in by_model.items():
        cnt, ex = Counter(), {}
        for r in rows:
            for f, e in r["errors"].items():
                cnt[f"{r['task']}.{f} ({r['modality']})"] += 1
                ex.setdefault(f"{r['task']}.{f} ({r['modality']})", e)
        for k, c in cnt.most_common(12):
            md.append(f"| {m} | {k} | {c} | {ex[k][:80]} |")
    return "\n".join(md) + "\n"


def findings_chart(by_model: dict, path: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    IMG, TXT, INK, MUTED, GRID = "#257de0", "#f47230", "#1f2933", "#5f6b7a", "#e6e9ed"
    models = list(by_model)
    fig, axes = plt.subplots(1, len(models), figsize=(6.2 * len(models), 4.4), squeeze=False, sharey=True)
    for ax, m in zip(axes[0], models):
        rows = by_model[m]
        img = _agg([r for r in rows if r["modality"] == "image"], "family")
        txt = _agg([r for r in rows if r["modality"] == "text"], "family")
        fams = sorted(set(img) | set(txt))
        xs = range(len(fams))
        w = 0.38 if txt else 0.6
        ax.bar([x - (w / 2 + 0.01 if txt else 0) for x in xs], [img.get(f, (0,))[0] * 100 for f in fams], w, color=IMG, label="Image (as benchmarked)")
        if txt:
            ax.bar([x + w / 2 + 0.01 for x in xs], [txt.get(f, (0,))[0] * 100 for f in fams], w, color=TXT, label="Same data as text")
        ax.set_xticks(list(xs), [f.replace("-", "\n", 1) for f in fams], fontsize=8.5, color=INK)
        ax.set_title(m, fontsize=11, color=INK, loc="left")
        ax.set_ylim(0, 100)
        ax.grid(axis="y", color=GRID)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.spines["left"].set_color(MUTED)
        ax.spines["bottom"].set_color(MUTED)
        ax.tick_params(colors=MUTED)
    axes[0][0].set_ylabel("Task reward (%)", color=INK)
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=9, loc="upper left", bbox_to_anchor=(0.005, 0.925), ncol=2)
    fig.suptitle("Where models fail: reading the chart vs. reasoning over it", fontsize=12, color=INK, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.86))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def report(paths):
    by_model = {}
    for p in paths:
        d = json.loads(Path(p).read_text())
        by_model.setdefault(d["model"], []).extend(d["rows"])
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "findings.md").write_text(summarize(by_model))
    findings_chart(by_model, out / "findings.png")
    print(f"wrote {out / 'findings.md'} and {out / 'findings.png'}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", choices=list(PROVIDERS), default="anthropic")
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--base-url")
    ap.add_argument("--api-key-env")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--modality", choices=["image", "text", "both"], default="image")
    ap.add_argument("--only", nargs="*", help="substrings of task names to run")
    ap.add_argument("--max-tokens", type=int, default=8000)
    ap.add_argument("--temperature", type=float)
    ap.add_argument("--tasks", type=Path, default=ROOT / "generated_tasks")
    ap.add_argument("--dry-run", action="store_true", help="feed oracle answers (must score 100%%)")
    ap.add_argument("--report", nargs="+", metavar="RESULTS_JSON", help="combine result files into results/findings.{md,png}")
    args = ap.parse_args()
    return report(args.report) if args.report else run(args)


if __name__ == "__main__":
    sys.exit(main())
