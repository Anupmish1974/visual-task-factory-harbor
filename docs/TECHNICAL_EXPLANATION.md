# Technical explanation — Visual Task Factory

**Track:** Visual Problem & Model Evaluation · **Repo under test:** `pallets/click` @ `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (release 8.5.1) · **Task format:** Harbor 0.25.x

## 1. Visual problem and practical impact
*Problem:* can a multimodal model correctly read **software-engineering visuals** — module-size charts, metric scatter plots, import/dependency graphs, stacked breakdowns — and reason over them (rank, count, sum, ratio, reachability)?
*Why it matters:* these are the figures engineers and AI assistants use for code review, architecture audits and refactoring decisions. A model that miscounts edges in a dependency graph or mis-attributes a stacked segment gives confidently wrong engineering advice. Because every image is generated from real code with exact ground truth, failures can be measured and compared across models.

## 2. Image family and task variation strategy
Five families, 11 tasks, three difficulty levels (design intent, to be confirmed by measured pass rates):

| Family | Visual | Reasoning demanded | Variation levers |
|---|---|---|---|
| module-loc-bar | bar chart | rank, arithmetic, thresholds, mean, ratio | order (sorted/unsorted/ascending), orientation, reference line, subset |
| symbol-density-quadrant | scatter + 2 thresholds | spatial placement, counting, derived ratio | log vs linear axis, outlier removal, margin to thresholds |
| import-graph | directed graph | in-degree, mutual pairs, shortest path, reachability | node set size (8/11), mutual (red) arrows, multi-hop questions |
| symbol-mix-stacked | stacked bars | segment attribution, sums, share % | top-N vs alphabetical, number of bars |
| cross-chart | two images | cross-reference modules, divide, rank | requires combining two figures |

Tasks differ in *what must be reasoned*, not just in wording. All answers are computed; none typed by hand.

## 3. Pipeline design
`config.toml` (pinned 40-char SHA) → `vtf/repo.py` (checkout; fails if SHA missing/short) → `vtf/metrics.py` (`ast`: LOC, public classes/functions, sibling-import graph incl. function-level and `import pkg.x`) → `vtf/families.py` (selects subsets with deterministic rules, asserts unambiguity: no ties, safe threshold margins) → `vtf/charts.py` (Matplotlib, every needed number printed on the figure, overlap-checked labels) → `vtf/packager.py` (Harbor package) → `validate_harbor_tasks.py`.
Key decisions: (a) one data object feeds both chart and answer, so they cannot diverge; (b) the generator **raises** rather than emit an ambiguous task. That covers ambiguous *questions* (ties, thin threshold margins) and ambiguous *pictures*. The **legibility contract** in `charts.py` rejects scatter labels that overlap, straddle a threshold or sit closer to another dot than their own. It rejects graph arrowheads closer than ~22 px, and any edge drawn underneath a node it does not connect. Graph edges get individual border ports plus a per-edge curvature search, so dense 11-node graphs still pass; (c) tie-robust selection (e.g. top-N shrinks N if two modules tie) so the pipeline survives a different commit; (d) the agent container holds only the PNG(s) and the verifier lives in a separate sandbox.

## 4. Harbor package
`instruction.md` (definitions, questions, JSON schema) · `task.toml` (schema 1.4, `[task]`, `[metadata]` incl. `base_commit`, `artifacts`, separate verifier) · `environment/Dockerfile` + PNG · `solution/solve.sh` (oracle) · `tests/{Dockerfile,test.sh,test_outputs.py,expected.json}`. Reward = 1 only if every field is correct; `nop` (no answer) = 0, `oracle` = 1.

## 5. Validation evidence
* `harbor lint` clean and `TaskConfig` validation on all 11 tasks (harbor 0.25.0).
* `validate_harbor_tasks.py`: oracle=1; **nop/missing answer, malformed JSON, non-object, empty object = 0; each field mutated = 0; each field dropped = 0; each number/boolean sent as a string = 0** (174 negative cases); sorted-list order-independence; leakage check; `wc -l`/regex/`git rev-parse` re-derivation; deterministic regeneration.
* `tests/test_pipeline.py`: 15 unit tests, including an independent BFS for the reachability answers, a render of every chart under the legibility contract, and evaluator parsing/scoring.
* CI (`.github/workflows/ci.yml`) runs generation, validation, lint and the Harbor oracle in Docker.
* Model findings: `python evaluate_models.py --provider <p> --model <id> --modality both --runs 3`, then `--report results/*.json` → `results/findings.md` + `findings.png`.

## 5b. Evaluation method: perception vs reasoning ablation
A low score on a visual benchmark is uninformative unless you know *why*. Each task is therefore also posed with its image(s) replaced by the exact data they display (`eval/text_views/`, written by the generator from the same data object; it is never placed in the agent container). The questions, verifier and scoring stay identical. Per task (majority over runs):
* solved from text, failed from image → **perception failure** (chart reading: arrowheads, dot placement, segment attribution);
* failed from both → **reasoning failure** (counting, BFS, arithmetic);
* the gap between the two reward curves per family is the "visual tax" of that chart type.
Every wrong field is labelled (`off by +1`, `missed [...] extra [...]`, `number-as-string`, `missing`) so error patterns are visible without reading transcripts. Providers: Anthropic, OpenAI, Gemini, OpenRouter, any OpenAI-compatible endpoint (stdlib HTTP).

## 6. Assumptions, limits, reused components
* Metric definitions (LOC = physical lines; public symbol = top-level, non-underscore def/class; import edge = sibling import at any nesting level) are stated in every instruction.
* Only Python/`click` is implemented; zod/jsoncpp need a new extractor in `metrics.py`.
* Reused: Python stdlib (`ast`, `tomllib`), Matplotlib, Pillow, pytest, Harbor 0.25.x, Docker.
* Chart pixels can differ slightly across machines (font anti-aliasing); text artefacts are byte-identical.

## 7. Models and tools declared
* **Claude (Anthropic)** was used as a coding assistant to help write and review this pipeline and its documentation.
* Models evaluated in `evaluate_models.py`: whichever `--model` ids the team runs (default `claude-sonnet-5-5`); record the ones used here before submitting.
