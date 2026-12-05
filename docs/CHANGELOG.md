# Changelog: expert review pass (2 Dec 2026)

Ground-truth answers are **unchanged** (every `expected.json` is byte-identical to the previous version). All changes improve fairness, legibility and evaluation.

## Fixed: charts that could be misread
- **Scatter labels crossed threshold lines.** `charts.py` computed a `cross` check but never used it, so labels like `exceptions.py (378, 12)` sat on the wrong side of the LOC threshold. The check is now enforced.
- **Labels could sit next to the wrong dot** (e.g. `_winconsole.py` under the 188-LOC dot). Each label must now be nearest its own dot, or be tied to it by a leader line that passes no other dot.
- **Dots at y = 0 were clipped** by the x-axis (`parser.py`). The y-axis now starts below 0.
- **Graph arrowheads piled onto the same point**, and some edges ran underneath unrelated node boxes. Rewritten: every arrow gets its own port on the node border, arrowheads must be at least ~22 px apart, and edges that would pass under a node are re-curved. Unreadable layouts raise an error.
- **Reference line drew over the bar value labels** (loc-bar-02). Labels now sit on top.

## Fixed: instruction fairness
- Instructions now say that numbers must be JSON numbers and booleans must be `true`/`false`. Previously the schema showed `"<integer>"` in quotes, which invites `"3"`, and the verifier silently failed that.
- quadrant-02 listed a statement as "question 1". It now sits in the intro, which also says that modules without public symbols are excluded.

## New: evaluation that explains failures
- `evaluate_models.py` rewritten: Anthropic / OpenAI / Gemini / OpenRouter / any OpenAI-compatible endpoint, using stdlib HTTP only.
- `--modality both`: a **perception vs reasoning ablation**. Each task is also sent with the image replaced by its exact data (`eval/text_views/`).
- Per-field error labels, failure attribution table, and `--report` → `results/findings.md` + `results/findings.png`.

## Stronger verification
- Validator: +26 cases (string-typed numbers and booleans must score 0), 174 negative cases in total.
- Unit tests 8 → 15: every chart is rendered under the legibility contract, plus evaluator parsing, scoring and diagnosis tests.
- `make all` now also runs the evaluator dry-run. CI runs it too.
- Deck: new slide "Measuring why models fail", counts updated, PDF re-exported (9 slides).
