# 3-minute demo script (screen recording)

Run `./docs/demo.sh` in a terminal and talk over it. Suggested narration:

| Time | On screen | Say |
|------|-----------|-----|
| 0:00 | README title | "Visual Task Factory turns a pinned `pallets/click` commit into Harbor benchmark tasks for multimodal models." |
| 0:20 | `config.toml` | "One pinned SHA is the single source of truth. A wrong SHA fails loudly." |
| 0:35 | `python generate_visual_tasks.py` output | "It clones, checks out that SHA, extracts LOC, public symbols and the import graph with `ast`, renders charts, computes answers, and writes 11 Harbor packages." |
| 1:10 | open `click-import-graph-02/environment/graph.png` + `instruction.md` | "A hard task: find mutual imports and count edges. The answer key comes from the same data used to draw the chart." |
| 1:40 | `tree click-import-graph-02`, `task.toml`, `tests/test_outputs.py` | "Harbor layout: instruction, task.toml 1.4, image-only Dockerfile, oracle solution, separate pytest verifier writing reward.txt." |
| 2:00 | `python validate_harbor_tasks.py` | "Validator: Harbor's own TaskConfig, oracle passes, 174 negative cases must fail, and charts that could be misread are refused at render time, wc/git re-derive the numbers, regeneration is deterministic." |
| 2:20 | `results/findings.png` | "Our evaluation runs every task twice: with the chart, and with the same data as text. The gap shows whether a model fails at *seeing* or at *reasoning*." |
| 2:40 | `harbor run --agent oracle` (if Docker available) | "Real Harbor run: Mean 1.000." |
| 2:50 | README roadmap | "Next: zod and jsoncpp extractors; more task families." |
