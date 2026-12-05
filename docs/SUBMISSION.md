# Hack2skill submission form — copy/paste

**Challenge:** Visual Task Factory

**Prototype Brief** (784/1024)
```
Visual Task Factory turns a pinned pallets/click commit into verified Harbor v0.25 benchmark tasks for multimodal AI. It checks out the exact SHA, extracts ground truth with Python AST + git, renders charts and computes every answer from the same data. 11 Harbor packages, 5 families (bar, quadrant, import graph, stacked, cross-chart), easy to hard. A render-time legibility contract rejects any chart that could be misread (overlapping or misattributed labels, crowded arrowheads, edges under nodes). Validation: Harbor TaskConfig + lint, oracle, 174 negative/mutation cases, wc/git re-derivation, determinism. Evaluation separates perception from reasoning: each task also runs with the image swapped for its exact data, so failures are attributed to chart reading or to reasoning.
```

**Technology Stack** (157/1024)
```
Python 3.11+, ast, git, Matplotlib, Pillow, pytest, tomllib, Harbor 0.25.x (task format, TaskConfig, harbor lint, oracle agent), Docker, Bash, GitHub Actions
```

**GitHub Public Repository Link:** `https://github.com/<your-username>/visual-task-factory-harbor`  (push this folder, make it Public)

**Demo Video Link:** upload `docs/demo.mp4` (or your own screen recording following `docs/DEMO_SCRIPT.md`) to YouTube as *Unlisted* or Google Drive with "anyone with the link", paste that URL

**Solution deck (PDF, <5 MB):** `docs/Visual_Task_Factory_Deck.pdf`  (if the portal template is mandatory, paste these slides' content into it and export as PDF)

**Which Challenge to pick in the dropdown:** this project is **Track 2 – Visual Problem & Model Evaluation** (visual tasks + model findings). If the dropdown only offers Track 1 (Coding Task Factory), tell me before submitting — that track needs feature-development tasks with patches and fail_to_pass/pass_to_pass tests, which this project does not contain.

**Also upload/link:** `docs/TECHNICAL_EXPLANATION.md` (design decisions, models/tools declared) and the evaluation tables from `python evaluate_models.py`.

## Before you click Submit — checklist
- [ ] `config.toml` commit is a real, recent release (currently click 8.5.1) — re-run `make all` if you change it
- [ ] `python validate_harbor_tasks.py --repo-path workspace/click` prints `[ALL PASSED]`
- [ ] (needs Docker) `harbor run --path generated_tasks --agent oracle -y` shows Mean 1.000
- [ ] `python evaluate_models.py --provider gemini --model <id> --modality both --runs 3` (free Gemini key works), then `--report results/*.json`; paste `results/findings.md` tables + `findings.png` into README/deck
- [ ] Repo is Public, README renders, `generated_tasks/` is committed
- [ ] Video link opens in a private window; deck PDF is under 5 MB
- [ ] Deadline: 6 Dec 2026, 11:55 PM IST
