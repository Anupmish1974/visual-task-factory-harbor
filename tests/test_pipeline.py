"""Unit tests for the generator itself (no network, no Docker)."""
import json
import math
import sys
from collections import deque
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vtf import families, metrics, packager  # noqa: E402
from vtf.metrics import ModuleMetrics  # noqa: E402
from vtf.repo import SHA_RE, checkout  # noqa: E402


@pytest.fixture(scope="module")
def ms():
    data = json.loads((ROOT / "data" / "metrics.json").read_text())["modules"]
    return [ModuleMetrics(m["name"], m["loc"], m["functions"], m["classes"], tuple(m["imports"])) for m in data]


@pytest.fixture(scope="module")
def tasks(ms):
    return families.build_all(ms, "pallets/click @ test")


def test_metrics_extractor_on_synthetic_package(tmp_path):
    pkg = tmp_path / "src" / "demo"
    pkg.mkdir(parents=True)
    (pkg / "a.py").write_text("from .b import x\nfrom . import c\nimport demo.d\n\ndef pub(): pass\ndef _priv(): pass\nclass K: pass\nclass _P: pass\n")
    (pkg / "b.py").write_text("def f():\n    from .a import pub\n    return 1\n")
    (pkg / "c.py").write_text("")
    (pkg / "d.py").write_text("x = 1\n")
    out = {m.name: m for m in metrics.extract(tmp_path, "src/demo", "demo")}
    assert out["a.py"].loc == 8 and out["a.py"].functions == 1 and out["a.py"].classes == 1
    assert out["a.py"].imports == ("b.py", "c.py", "d.py")          # all three import spellings
    assert out["b.py"].imports == ("a.py",)                         # nested (function-level) import
    assert out["c.py"].loc == 0 and out["c.py"].symbols == 0


def test_sha_must_be_full_and_exist(tmp_path):
    assert SHA_RE.match("874ca2bc1c30d93a4ac6e36a15ed685eafe89097")
    with pytest.raises(ValueError):
        checkout("x", "874ca2b", tmp_path)                           # short SHA rejected
    import subprocess
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    with pytest.raises(RuntimeError):
        checkout("x", "0" * 40, tmp_path, repo_path=tmp_path)        # unknown SHA fails loudly


def test_eleven_tasks_five_families_three_difficulties(tasks):
    assert len(tasks) >= 10
    assert len({t.family for t in tasks}) >= 5
    assert {t.difficulty for t in tasks} == {"easy", "medium", "hard"}
    assert len({t.slug for t in tasks}) == len(tasks)


def test_answers_match_schema(tasks):
    for t in tasks:
        assert set(t.answer) == set(t.kinds), t.slug
        for k, v in t.answer.items():
            kind = t.kinds[k]
            ok = {"int": isinstance(v, int) and not isinstance(v, bool), "float": isinstance(v, float), "str": isinstance(v, str),
                  "bool": isinstance(v, bool), "sorted_list": v == sorted(v) if isinstance(v, list) else False, "list": isinstance(v, list)}[kind]
            assert ok, (t.slug, k, v)


def test_loc_task_answers_recomputed(ms, tasks):
    t = next(t for t in tasks if t.slug == "module-loc-bar-01")
    ranked = sorted((m for m in ms if m.name != "__init__.py"), key=lambda m: -m.loc)
    # the generator may shrink N to avoid ties; some N must reproduce the recorded answer exactly
    assert any(t.answer["total_lines"] == sum(m.loc for m in ranked[:n]) and t.answer["line_difference"] == ranked[0].loc - ranked[1].loc
               for n in range(3, 9))


def test_graph_answers_via_independent_bfs(ms, tasks):
    t = next(t for t in tasks if t.slug == "import-graph-03")
    nodes = ["_compat.py", "_termui_impl.py", "core.py", "exceptions.py", "formatting.py", "globals.py", "parser.py",
             "shell_completion.py", "termui.py", "types.py", "utils.py"]
    adj = {m.name: [b for b in m.imports if b in nodes] for m in ms if m.name in nodes}

    def dist(s):
        d, q = {s: 0}, deque([s])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in d:
                    d[v] = d[u] + 1
                    q.append(v)
        return d

    d = dist("termui.py")
    assert t.answer["shortest_path_length"] == d["parser.py"]
    assert t.answer["reachable_from_termui_count"] == len(d) - 1
    assert t.answer["formatting_can_reach_utils"] == ("utils.py" in dist("formatting.py"))


def test_quadrant_thresholds_are_unambiguous(ms):
    pts = [(m.name, m.loc, m.symbols) for m in ms if m.name != "__init__.py"]
    xt, yt = families._choose_thresholds(pts, list(range(100, 1000, 25)), [2.5, 4.5, 9, 11, 15], log_x=True)
    xs = [p[1] for p in pts]
    gap = min(abs(math.log(x / xt)) for x in xs) / math.log(max(xs) / min(xs))
    assert gap > 0.03


def test_instruction_does_not_leak_numbers(tasks):
    for t in tasks:
        body = packager.instruction_md(t).split("## Output")[0]
        for k, v in t.answer.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) >= 100:
                assert str(v) not in body, (t.slug, k)


def test_instruction_states_json_types(tasks):
    for t in tasks:
        md = packager.instruction_md(t)
        assert "JSON numbers" in md and "`true` / `false`" in md, t.slug


def test_every_question_is_a_question(tasks):
    for t in tasks:
        for q in t.questions:
            assert q.rstrip().endswith(("?", ")")) or "?" in q, (t.slug, q)


def test_spread_enforces_min_gap():
    from vtf.charts import _spread
    out = sorted(_spread([0.0, 0.01, 0.02, 0.03, 2.0], 0.1, 4.0))
    gaps = [b - a for a, b in zip(out, out[1:])] + [out[0] + 4.0 - out[-1]]
    assert min(gaps) >= 0.1 - 1e-6


def test_all_charts_render_and_pass_legibility_contract(tasks, tmp_path):
    """Rendering raises on any overlap, label/threshold crossing, mis-attributed label, edge under a node box
    or crowded arrowheads - so a clean render of every task is the legibility guarantee."""
    from vtf import charts
    for t in tasks:
        d = tmp_path / t.slug
        d.mkdir()
        t.render(d)
        assert sorted(p.name for p in d.glob("*.png")) == sorted(t.images), t.slug
    for nodes_task in ("import-graph-01", "import-graph-02", "import-graph-03"):
        assert (tmp_path / nodes_task / "graph.png").stat().st_size > 10_000
    assert charts.MIN_TIP_GAP >= 0.05


def test_text_views_cover_every_task(tasks):
    for t in tasks:
        assert t.text_view.strip(), t.slug
        assert "answer" not in t.text_view.lower(), t.slug


def test_evaluator_parsing_and_diagnosis():
    import evaluate_models as ev
    spec = {"fields": {"n": {"kind": "int", "value": 3}, "xs": {"kind": "sorted_list", "value": ["a.py", "b.py"]},
                       "f": {"kind": "float", "value": 1.25}, "ok": {"kind": "bool", "value": True}}}
    reply = 'thinking {"draft": 1}\n```json\n{"n": "3", "xs": ["b.py"], "f": 1.255, "ok": true}\n```'
    ans = ev.parse_json(reply, spec["fields"])
    per = ev.score(spec, ans)
    assert per == {"n": False, "xs": False, "f": True, "ok": True}
    diag = ev.diagnose(spec, ans)
    assert diag["n"] == "number-as-string" and "a.py" in diag["xs"]
    assert ev.parse_json("no json here", spec["fields"]) is None


def test_evaluator_text_prompt_has_no_image_and_no_answers():
    import evaluate_models as ev
    for d in sorted((ROOT / "generated_tasks").iterdir()):
        if not d.is_dir():
            continue
        parts = ev.build_prompt(d, "text")
        assert all(kind == "text" for kind, _ in parts)
        spec = json.loads((d / "tests" / "expected.json").read_text())
        joined = "\n".join(v for _, v in parts)
        for k, v in spec["fields"].items():
            if isinstance(v["value"], float):
                assert str(v["value"]) not in joined, (d.name, k)      # derived values are never handed over
