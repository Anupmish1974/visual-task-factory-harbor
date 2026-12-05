# Visual Task Factory — Harbor v0.25 · Innodata AI Hackathon 2026

**An automated pipeline that turns a pinned git commit of `pallets/click` into verified, containerised, multimodal benchmark tasks.**
Charts and diagrams are *rendered from the source code itself* (Python `ast` + `git`), every ground-truth answer is *computed from the same data*, and each task is packaged to Harbor's task format with an oracle solution and a deterministic verifier.

```
pinned SHA ──► AST/git metrics ──► deterministic charts ──► computed Q&A ──► Harbor task package ──► validator
 config.toml     vtf/metrics.py       vtf/charts.py         vtf/families.py     vtf/packager.py      validate_harbor_tasks.py
```

## What you get (generated at `cf19179e…` = click 8.5.1)

| # | Task | Family | Difficulty | What the model must do |
|---|------|--------|-----------|------------------------|
| 1 | `click-module-loc-bar-01` | bar chart | easy | read 6 labels, rank, subtract, sum |
| 2 | `click-module-loc-bar-02` | bar chart | medium | unsorted bars vs. reference line, count + mean |
| 3 | `click-module-loc-bar-03` | bar chart | medium | smallest modules, ratio max/min |
| 4 | `click-symbol-density-quadrant-01` | scatter quadrant (log-x) | medium | place dots vs. two thresholds, count quadrants, LOC/symbol |
| 5 | `click-symbol-density-quadrant-02` | scatter quadrant (zoomed) | hard | outlier removed, thin margins, sum symbols |
| 6 | `click-import-graph-01` | import graph (8 nodes) | medium | in-degree, edge count, out-neighbours |
| 7 | `click-import-graph-02` | import graph (11 nodes) | hard | mutual-import pairs, importers, edge count |
| 8 | `click-import-graph-03` | import graph (11 nodes) | hard | shortest path, reachability (multi-hop) |
| 9 | `click-symbol-mix-stacked-01` | stacked bars | medium | classes vs. functions sums + share % |
| 10 | `click-symbol-mix-stacked-02` | stacked bars | hard | per-bar comparison over 10 modules |
| 11 | `click-cross-chart-density-01` | two images | hard | match modules across two charts, compute density |

Every task directory follows Harbor's layout:

```
click-<task>/
├── instruction.md            metric definitions, questions, exact JSON schema
├── task.toml                 schema_version 1.4, [task], [metadata] (incl. baseline commit), separate verifier, artifacts
├── environment/
│   ├── Dockerfile            python:3.11-slim + the chart PNG(s) only — no repo, no answers
│   └── *.png
├── solution/solve.sh         oracle: writes the reference /workspace/answer.json
└── tests/
    ├── Dockerfile            dedicated verifier image (pytest pinned)
    ├── test.sh               runs pytest, writes /logs/verifier/reward.txt (1 or 0)
    ├── test_outputs.py       one test per answer field
    └── expected.json         ground truth (hidden from the agent)
```

## Quick start

```bash
pip install -r requirements.txt
python generate_visual_tasks.py          # clones pallets/click, checks out the pinned SHA, regenerates everything
python validate_harbor_tasks.py --repo-path workspace/click
python -m pytest -q tests                # 15 unit tests (incl. rendering every chart under the legibility contract)

# with Docker + Harbor 0.25.x installed (real end-to-end check):
harbor lint generated_tasks/click-*
harbor run --path generated_tasks --agent oracle -y        # expect Mean 1.000
harbor run --path generated_tasks --agent claude-code --model anthropic/claude-sonnet-4-5 -y   # evaluate a real model
```

### Changing the baseline commit
Edit `config.toml` (`[repo] commit`, a full 40-char SHA of a real, recent release) or pass `--commit`. Charts, answers, `task.toml` metadata and the validator all follow. If the SHA does not exist the pipeline **fails loudly** instead of silently using another revision.

## Practical impact
Engineers (and AI assistants) lean on module-size charts, metric scatter plots and dependency graphs for code review and refactoring. This suite measures whether a model reads them correctly — with exact, regenerable ground truth. See `docs/TECHNICAL_EXPLANATION.md`.

## Model evaluation: *where* models fail, not just *how often*
Every task can be run in two modalities:

* **image**: exactly what the Harbor agent sees (instruction + PNG);
* **text**: the same instruction, with the image replaced by the exact data drawn in it (`eval/text_views/`).

Same questions, same data, same verifier. So a task solved from text but failed from the image is a
**perception failure** (the model could not read the chart), and one failed from both is a **reasoning failure**.
The report also labels every wrong field (`off by +1`, `missed ['utils.py']`, `number-as-string`, …).

```bash
python evaluate_models.py --dry-run --modality both                       # oracle: must be 100% / 100%
export GEMINI_API_KEY=...                                                 # free key: aistudio.google.com
python evaluate_models.py --provider gemini --model gemini-2.5-flash --modality both --runs 3
python evaluate_models.py --provider anthropic --model claude-sonnet-5-5 --modality both --runs 3
python evaluate_models.py --report results/*.json                         # -> results/findings.md + findings.png
```
Providers: `anthropic`, `openai`, `gemini`, `openrouter`, or any OpenAI-compatible endpoint (`--provider compat --base-url … --api-key-env …`). Standard library HTTP only; no SDK needed.
Harbor-native alternative: `harbor run --path generated_tasks --agent claude-code --model <id> -y`.

Harbor validation matrix: `-a nop` must give reward 0 (nothing written → missing answer) and `-a oracle` must give 1:
```bash
harbor run -p generated_tasks/click-import-graph-02 -a nop    -k 1 -o out --no-delete -y
harbor run -p generated_tasks/click-import-graph-02 -a oracle -k 1 -o out --no-delete -y
```

## Why the answers can be trusted
* **No hand-typed numbers.** LOC, public-symbol counts and import edges come from `ast` over the checked-out commit; charts and answers share one data object.
* **Independent re-derivation.** The validator recomputes LOC with `wc -l` and symbol counts with regexes, and checks `git rev-parse HEAD == pinned SHA`.
* **Unambiguous questions.** The generator asserts: no ties for "largest/most", thresholds keep a safe margin from every dot, every quantity is printed on the figure, and metric definitions are stated in the instruction.
* **Legibility contract, enforced at render time.** A chart that could be misread is never emitted; the generator raises instead:
  * *Scatter plots:* no label overlaps another label, dot or the legend. No label straddles a threshold line. Each label is closest to its own dot, or tied to it by a leader line that passes no other dot. Dots at 0 are not clipped.
  * *Import graphs:* every arrow gets its own port on the node border, and arrowheads are at least ~22 px apart. No edge passes underneath a node box it does not connect (edges that would are re-routed with a different curvature).
  * *Bar charts:* value labels sit above reference lines and gridlines.
* **Fair output format.** Instructions state that numbers must be JSON numbers and booleans `true`/`false`; the validator proves a quoted `"3"` scores 0, so the rule is not a hidden trap.
* **Verifier quality.** 174 negative/mutation cases: each field wrong → 0, each field missing → 0, each number/boolean written as a string → 0, malformed JSON / non-object / empty object / no file → 0; sorted lists accept any order, floats ±0.01.
* **No leakage.** Agent image contains only the PNG(s); verifier runs in a *separate* sandbox (`environment_mode = "separate"`), tests/expected answers are never in the agent's container, and the validator checks that large numeric answers are not spelled out in `instruction.md`.
* **Harbor-native.** `task.toml` validates against Harbor's own `TaskConfig` model and `harbor lint` reports no findings (harbor 0.25.0).
* **Reproducible.** Re-running the generator gives byte-identical text files and pixel-identical charts on the same machine; across machines, text files are byte-identical and only anti-aliasing of the PNGs may differ (the committed PNGs are what the tasks ship with).

## Limitations (honest notes)
* The end-to-end `harbor run … --agent oracle` needs Docker and registry access; the sandbox this repository was prepared in could not pull Docker Hub images, so that step is provided as `scripts/run_oracle_all.sh` and in CI, while the oracle/verifier logic itself is exercised by `validate_harbor_tasks.py` with sandboxed paths.
* Only `pallets/click` (Python) is implemented. The metric extractor is isolated in `vtf/metrics.py`, so adding `zod` (TypeScript) or `jsoncpp` (C++) means writing one new extractor; the chart/task/packager layers are language-agnostic.
* Task difficulty is by design (see the table); measure real pass rates with `harbor run --agent <model>` before quoting numbers.

## Layout
```
config.toml                 pinned repo + commit + Harbor metadata
generate_visual_tasks.py    CLI entry point
vtf/                        repo.py · metrics.py · charts.py (renderers + legibility contract) · families.py · packager.py · templates/
validate_harbor_tasks.py    7-stage validation suite (174 negative cases)
tests/test_pipeline.py      unit tests (metrics, answers, legibility, evaluator)
generated_tasks/            the 11 Harbor task packages (committed)
data/metrics.json           extracted ground-truth metrics for the pinned commit
evaluate_models.py          multi-provider evaluation + image-vs-text perception ablation + findings report
eval/text_views/            the data drawn in each image, as text (evaluation only; never in the agent container)
docs/                       submission text, technical explanation, deck, demo script
```

MIT licensed. Author: Anoop Mishra.
