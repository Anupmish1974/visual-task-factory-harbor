"""Task families. Every answer is *computed* from the extracted metrics - nothing is typed by hand."""
from __future__ import annotations

import random
import math
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

from . import charts
from .metrics import ModuleMetrics

LOC_DEF = "**LOC** = number of physical lines in the module file (what `wc -l` reports)."
SYM_DEF = "**Public symbols** = public top-level functions and classes in the module (names not starting with `_`)."
EDGE_DEF = (
    "**Import edge A → B** = module A contains an import of sibling module B from the same package "
    "(`from .B import …`, `from . import B`, or `import <pkg>.B`), at any nesting level."
)


@dataclass
class Task:
    slug: str
    family: str
    difficulty: str            # easy | medium | hard
    title: str
    intro: str
    definitions: list[str]
    questions: list[str]
    answer: dict
    kinds: dict                # field -> int | float | str | sorted_list | list | bool
    images: dict               # filename -> description (rendered by render())
    render: object             # callable(dir) -> None, writes all images
    why_hard: str
    solution_note: str
    tags: list[str] = field(default_factory=list)
    text_view: str = ""        # the exact data drawn in the image(s), as text - for the perception ablation only

    def with_text(self, text: str) -> "Task":
        self.text_view = text
        return self


def _by(ms): return {m.name: m for m in ms}


def _table(headers, rows, title=None):
    out = [f"### {title}"] if title else []
    out += ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def _edges_text(nodes, edges):
    return ("Nodes: " + ", ".join(sorted(nodes)) + "\n\nDirected edges (A -> B means A imports B):\n"
            + "\n".join(f"- {a} -> {b}" for a, b in sorted(edges)) + "\n")


def _distinct(values, what):
    assert len(set(values)) == len(values), f"ambiguous ranking (tie) for {what}"


# =============================================================== A: LOC bar charts
def loc_top6(ms, src):
    ranked = sorted((m for m in ms if m.name != "__init__.py"), key=lambda m: -m.loc)
    for n in (6, 5, 7, 8, 4, 3):                     # tie-robust: first N whose bars (and cut-off) are all distinct
        pub = ranked[:n]
        if len({m.loc for m in pub}) == n and (n == len(ranked) or ranked[n].loc != pub[-1].loc):
            break
    else:
        raise AssertionError("no unambiguous top-N LOC set")
    a, b = pub[0], pub[1]
    ans = {
        "largest_module": a.name, "largest_lines": a.loc,
        "second_largest_module": b.name, "second_largest_lines": b.loc,
        "line_difference": a.loc - b.loc, "total_lines": sum(m.loc for m in pub),
    }
    items = [(m.name, m.loc) for m in pub]
    return Task(
        "module-loc-bar-01", "module-loc-bar", "easy", "Module Size Audit (bar chart)",
        f"The image `/workspace/loc_chart.png` is a bar chart of the {len(pub)} largest modules of `{src}`.",
        [LOC_DEF],
        ["Which module is the largest, and how many lines does it have?",
         "Which module is second largest, and how many lines does it have?",
         "What is the difference in lines between the two?",
         f"What is the total LOC across all {len(pub)} bars?"],
        ans, {"largest_module": "str", "largest_lines": "int", "second_largest_module": "str",
              "second_largest_lines": "int", "line_difference": "int", "total_lines": "int"},
        {"loc_chart.png": "bar chart"},
        lambda d: charts.bar_vertical(d / "loc_chart.png", items, f"{src}: {len(pub)} largest modules by LOC", "Lines of code (LOC)"),
        "Baseline sanity task: label reading plus exact arithmetic.",
        "Read the value labels, sort, subtract the top two, sum all bars.", ["bar-chart", "arithmetic"]).with_text(
        _table(["module", "LOC"], items, "loc_chart.png (bars, left to right)"))


def loc_alpha8(ms, src):
    cand = [m for m in ms if m.name != "__init__.py" and m.loc >= 250]
    ref = 500
    for seed in range(11, 400):               # deterministic: first seed giving an unambiguous chart
        pick = sorted(random.Random(seed).sample(cand, 8), key=lambda m: m.name)
        if all(abs(m.loc - ref) > 25 for m in pick) and len({m.loc for m in pick}) == 8 and 3 <= sum(m.loc > ref for m in pick) <= 5:
            break
    else:
        raise AssertionError("no unambiguous 8-module sample")
    above = sorted(m.name for m in pick if m.loc > ref)
    mean = round(sum(m.loc for m in pick) / len(pick), 2)
    small = min(pick, key=lambda m: m.loc)
    _distinct([m.loc for m in pick], "alpha8")
    ans = {"smallest_module": small.name, "modules_above_reference": above, "count_above_reference": len(above), "mean_loc": mean}
    items = [(m.name, m.loc) for m in pick]
    return Task(
        "module-loc-bar-02", "module-loc-bar", "medium", "Reference-Line Audit (unsorted horizontal bars)",
        f"The image `/workspace/loc_chart.png` shows eight modules of `{src}` in alphabetical (not size) order, with a dashed reference line at 500 LOC.",
        [LOC_DEF],
        ["Which module is the smallest?",
         f"Which modules are strictly above the dashed reference line ({ref} LOC)?",
         "How many are there?",
         "What is the mean LOC of the eight modules (2 decimals)?"],
        ans, {"smallest_module": "str", "modules_above_reference": "sorted_list", "count_above_reference": "int", "mean_loc": "float"},
        {"loc_chart.png": "horizontal bars + reference line"},
        lambda d: charts.bar_horizontal(d / "loc_chart.png", items, f"{src}: LOC by module (alphabetical)", "Lines of code (LOC)", ref=(f"Reference = {ref} LOC", ref)),
        "Unsorted bars force a full scan; threshold comparison and a non-integer mean add error surface.",
        "Compare every label with 500, list/ count those above, average the eight values.", ["bar-chart", "threshold", "mean"]).with_text(
        _table(["module", "LOC"], items, "loc_chart.png (bars, top to bottom)") + f"\nDashed reference line at {ref} LOC.\n")


def loc_bottom7(ms, src):
    pick = sorted(ms, key=lambda m: m.loc)[:7]
    pick = [m for m in pick]
    _distinct([m.loc for m in pick], "bottom7")
    lo, hi = pick[0], pick[-1]
    ans = {"smallest_module": lo.name, "smallest_lines": lo.loc, "largest_shown_module": hi.name,
           "largest_shown_lines": hi.loc, "ratio_largest_to_smallest": round(hi.loc / lo.loc, 2)}
    items = [(m.name, m.loc) for m in pick]
    return Task(
        "module-loc-bar-03", "module-loc-bar", "medium", "Smallest Modules (ratio)",
        f"The image `/workspace/loc_chart.png` shows the seven *smallest* module files of `{src}`, including the package `__init__.py` and private modules.",
        [LOC_DEF],
        ["Which shown module is the smallest and how many lines does it have?",
         "Which shown module is the largest and how many lines does it have?",
         "What is the ratio largest / smallest, rounded to 2 decimals?"],
        ans, {"smallest_module": "str", "smallest_lines": "int", "largest_shown_module": "str", "largest_shown_lines": "int", "ratio_largest_to_smallest": "float"},
        {"loc_chart.png": "bar chart, ascending"},
        lambda d: charts.bar_vertical(d / "loc_chart.png", items, f"{src}: seven smallest module files by LOC", "Lines of code (LOC)"),
        "Underscore-prefixed names and an ascending order flip the usual 'largest first' reading habit.",
        "Take first/last bar, divide, round to 2 dp.", ["bar-chart", "ratio"]).with_text(
        _table(["module", "LOC"], items, "loc_chart.png (bars, left to right)"))


# =============================================================== B: quadrant scatter
def _choose_thresholds(pts, xs, ys, log_x=False, tr_min=3):
    best = None
    for xt in xs:
        for yt in ys:
            quads = [sum(1 for _, x, y in pts if (x > xt) == hx and (y > yt) == hy) for hx in (0, 1) for hy in (0, 1)]
            if min(quads) < 1:
                continue            # every quadrant populated
            xs_ = [x for _, x, _y in pts]
            ys_ = [y for _, _x, y in pts]
            span_x = math.log(max(xs_) / min(xs_)) if log_x else max(xs_) - min(xs_)
            mx = min((abs(math.log(x / xt)) if log_x else abs(x - xt)) / span_x for x in xs_)
            my = min(abs(y - yt) / (max(ys_) - min(ys_)) for y in ys_)
            score = min(mx, my)
            tot = sum(quads)
            balance = -sum((q / tot) * math.log(q / tot) for q in quads if q)   # entropy: prefer populated quadrants
            if score > 0.03 and tr_min <= quads[3] <= 6 and (best is None or (balance, score) > best[0]):
                best = ((balance, score), xt, yt)
    assert best, "no unambiguous thresholds"
    return best[1], best[2]


def _quad(ms, src, slug, difficulty, title, subset, xs, ys, extra_q, build_ans, kinds, note, xlog=False, intro_note=""):
    pts = [(m.name, m.loc, m.symbols) for m in subset]
    xt, yt = _choose_thresholds(pts, xs, ys, log_x=xlog)
    X = max(p[1] for p in pts)
    Y = max(p[2] for p in pts)
    xlim, ylim = ((30, X * 1.8) if xlog else (0, int(X * 1.12 / 100 + 1) * 100)), (-1.5, Y + 3)   # y<0 margin: dots at 0 stay fully visible
    tr = sorted(n for n, x, y in pts if x > xt and y > yt)
    tl = [n for n, x, y in pts if x <= xt and y > yt]
    br = [n for n, x, y in pts if x > xt and y <= yt]
    bl = [n for n, x, y in pts if x <= xt and y <= yt]
    ans = build_ans(pts, xt, yt, tr, tl, br, bl)
    return Task(
        slug, "symbol-density-quadrant", difficulty, title,
        f"The image `/workspace/quadrant_chart.png` is a scatter plot of LOC (x) against public symbol count (y) for modules of `{src}`. Two dashed threshold lines split it into four quadrants; **strictly greater than** a threshold counts as the high side." + intro_note,
        [LOC_DEF, SYM_DEF],
        extra_q(xt, yt), ans, kinds, {"quadrant_chart.png": "scatter quadrant"},
        lambda d: charts.scatter_quadrant(d / "quadrant_chart.png", pts, xt, yt, f"{src}: LOC vs public symbols", "Lines of code (LOC)", "Public functions + classes", xlim, ylim, xlog=xlog),
        "Requires locating each labelled dot relative to two lines, then counting per quadrant and computing a derived ratio.",
        note, ["scatter", "quadrant", "threshold"]).with_text(
        _table(["module", "LOC (x)", "public symbols (y)"], pts, "quadrant_chart.png (points)") + f"\nLOC threshold = {xt}; symbol threshold = {yt}.\n")


def quad_all(ms, src):
    subset = [m for m in ms if m.name != "__init__.py"]
    def q(xt, yt):
        return [f"Which modules lie in the **top-right** quadrant (LOC > {xt} **and** symbols > {yt})? List them alphabetically.",
                "How many modules lie in each of the other three quadrants (top-left, bottom-right, bottom-left)?",
                "Among modules with at least one public symbol, which has the highest LOC per symbol, and what is that ratio (2 decimals)?"]
    def a(pts, xt, yt, tr, tl, br, bl):
        cand = [(n, x / y) for n, x, y in pts if y > 0]
        top = max(cand, key=lambda t: t[1])
        _distinct([round(c[1], 4) for c in cand], "ratio")
        return {"top_right_modules": tr, "top_right_count": len(tr), "top_left_count": len(tl),
                "bottom_right_count": len(br), "bottom_left_count": len(bl),
                "highest_loc_per_symbol_module": top[0], "highest_loc_per_symbol_value": round(top[1], 2)}
    kinds = {"top_right_modules": "sorted_list", "top_right_count": "int", "top_left_count": "int", "bottom_right_count": "int",
             "bottom_left_count": "int", "highest_loc_per_symbol_module": "str", "highest_loc_per_symbol_value": "float"}
    return _quad(ms, src, "symbol-density-quadrant-01", "medium", "Density Quadrant (all modules)", subset,
                 list(range(100, 1000, 25)), [2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9, 9.5, 11, 15, 18], q, a, kinds,
                 "Place each dot, count quadrants, then divide LOC by symbols for each candidate.", xlog=True)


def quad_zoom(ms, src):
    big = max((m for m in ms if m.name != "__init__.py"), key=lambda m: m.loc)
    subset = [m for m in ms if m.name not in ("__init__.py", big.name) and m.symbols > 0]
    def q(xt, yt):
        return [f"Which modules lie in the **top-right** quadrant (LOC > {xt} **and** symbols > {yt})? List them alphabetically.",
                "How many modules lie in the **bottom-left** quadrant?",
                "What is the total number of public symbols summed over the top-right modules?"]
    def a(pts, xt, yt, tr, tl, br, bl):
        d = {n: y for n, x, y in pts}
        return {"top_right_modules": tr, "top_right_count": len(tr), "bottom_left_count": len(bl), "top_right_symbol_total": sum(d[n] for n in tr)}
    kinds = {"top_right_modules": "sorted_list", "top_right_count": "int", "bottom_left_count": "int", "top_right_symbol_total": "int"}
    return _quad(ms, src, "symbol-density-quadrant-02", "hard", "Density Quadrant (zoomed, outlier removed)", subset,
                 list(range(100, 800, 25)), [2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 9, 11, 15], q, a, kinds,
                 "Zoomed axes shrink the visual margin; every dot needs careful placement before summing symbols.",
                 intro_note=f" The largest module (`{big.name}`) and modules without public symbols are intentionally excluded from this chart.")


# =============================================================== C: import graphs
def _graph(ms, nodes):
    d = _by(ms)
    s = set(nodes)
    return sorted((a, b) for a in nodes for b in d[a].imports if b in s and b != a)


def _reach(edges, src):
    adj = {}
    for a, b in edges:
        adj.setdefault(a, []).append(b)
    seen, q = {src}, deque([src])
    dist = {src: 0}
    while q:
        u = q.popleft()
        for v in adj.get(u, []):
            if v not in seen:
                seen.add(v); dist[v] = dist[u] + 1; q.append(v)
    return dist


GRAPH_Q = "Edges are drawn with arrowheads at the *imported* module; pairs of modules that import each other are drawn in red as two opposite curved arrows."


def graph_core(ms, src):
    nodes = ["core.py", "decorators.py", "exceptions.py", "parser.py", "shell_completion.py", "termui.py", "types.py", "utils.py"]
    edges = _graph(ms, nodes)
    indeg = {n: sum(1 for _, b in edges if b == n) for n in nodes}
    top = sorted(indeg.items(), key=lambda t: -t[1])
    assert top[0][1] > top[1][1], "tie for most imported"
    ans = {"most_imported_module": top[0][0], "most_imported_in_degree": top[0][1], "total_edges": len(edges),
           "core_imports": sorted(b for a, b in edges if a == "core.py")}
    return Task(
        "import-graph-01", "import-graph", "medium", "Import Dependency Graph (8 modules)",
        f"The image `/workspace/graph.png` is a directed import graph among eight modules of `{src}`. {GRAPH_Q}",
        [EDGE_DEF],
        ["Which module is imported by the most other modules (highest in-degree), and what is that in-degree?",
         "How many directed edges are drawn in total? (A mutual pair counts as two edges.)",
         "Which modules does `core.py` import directly? List them alphabetically."],
        ans, {"most_imported_module": "str", "most_imported_in_degree": "int", "total_edges": "int", "core_imports": "sorted_list"},
        {"graph.png": "directed graph"},
        lambda d: charts.import_graph(d / "graph.png", nodes, edges, f"{src}: import graph (8 modules)", seed=7),
        "Edge counting and in-degree on a dense circular layout; one missed arrow changes the answer.",
        "Count arrowheads per target, total arrows, outgoing arrows of core.py.", ["graph", "in-degree", "counting"]).with_text(_edges_text(nodes, edges))


def graph_dense(ms, src):
    nodes = ["core.py", "decorators.py", "exceptions.py", "formatting.py", "globals.py", "parser.py",
             "shell_completion.py", "termui.py", "testing.py", "types.py", "utils.py"]
    edges = _graph(ms, nodes)
    es = set(edges)
    mutual = sorted(f"{a}<->{b}" for a, b in es if a < b and (b, a) in es)
    importers = sorted(a for a, b in edges if b == "utils.py")
    ans = {"mutual_import_pairs": mutual, "mutual_pair_count": len(mutual), "modules_importing_utils": importers, "total_edges": len(edges)}
    return Task(
        "import-graph-02", "import-graph", "hard", "Dense Import Graph (11 modules, mutual imports)",
        f"The image `/workspace/graph.png` is a directed import graph among eleven modules of `{src}`. {GRAPH_Q}",
        [EDGE_DEF],
        ["Which pairs of modules import each other (the red double arrows)? Write each pair as `a.py<->b.py` with the names in alphabetical order inside the pair, and list the pairs alphabetically.",
         "How many mutual pairs are there?",
         "Which modules import `utils.py`? List them alphabetically.",
         "How many directed edges are drawn in total?"],
        ans, {"mutual_import_pairs": "sorted_list", "mutual_pair_count": "int", "modules_importing_utils": "sorted_list", "total_edges": "int"},
        {"graph.png": "dense directed graph"},
        lambda d: charts.import_graph(d / "graph.png", nodes, edges, f"{src}: import graph (11 modules)", seed=5),
        "Dense crossing arrows with opposite curved pairs; frontier VLMs routinely miscount edges here.",
        "Identify red double arrows, arrowheads into utils.py, then count all arrows.", ["graph", "cycles", "dense"]).with_text(_edges_text(nodes, edges))


def graph_paths(ms, src):
    nodes = ["_compat.py", "_termui_impl.py", "core.py", "exceptions.py", "formatting.py", "globals.py",
             "parser.py", "shell_completion.py", "termui.py", "types.py", "utils.py"]
    edges = _graph(ms, nodes)
    src_m, dst_m = "termui.py", "parser.py"
    dist = _reach(edges, src_m)
    assert dst_m in dist, "target unreachable"
    reach_fmt = _reach(edges, "formatting.py")
    ans = {"shortest_path_length": dist[dst_m], "reachable_from_termui_count": len(dist) - 1,
           "formatting_can_reach_utils": "utils.py" in reach_fmt}
    return Task(
        "import-graph-03", "import-graph", "hard", "Reachability on the Import Graph",
        f"The image `/workspace/graph.png` is a directed import graph among eleven modules of `{src}`. {GRAPH_Q}",
        [EDGE_DEF, "A **path** follows arrows in their drawn direction; its length is the number of edges used."],
        [f"What is the length of the shortest directed path from `{src_m}` to `{dst_m}`?",
         f"How many *other* modules are reachable from `{src_m}` by following arrows (not counting `{src_m}` itself)?",
         "Can `formatting.py` reach `utils.py` by following arrows? (true/false)"],
        ans, {"shortest_path_length": "int", "reachable_from_termui_count": "int", "formatting_can_reach_utils": "bool"},
        {"graph.png": "directed graph for path reasoning"},
        lambda d: charts.import_graph(d / "graph.png", nodes, edges, f"{src}: import graph (11 modules)", seed=3),
        "Multi-hop reasoning over a visual graph: needs BFS in the head, not label lookup.",
        "BFS from termui.py over the drawn arrows.", ["graph", "bfs", "reachability"]).with_text(_edges_text(nodes, edges))


# =============================================================== D: stacked symbols
def stack_top8(ms, src):
    pick = sorted((m for m in ms if m.name != "__init__.py"), key=lambda m: (-m.symbols, m.name))[:8]
    best = max(pick, key=lambda m: m.classes)
    assert sorted((m.classes for m in pick), reverse=True)[0] > sorted((m.classes for m in pick), reverse=True)[1], "tie for most classes"
    ans = {"most_classes_module": best.name, "most_classes_count": best.classes,
           "total_classes": sum(m.classes for m in pick), "total_functions": sum(m.functions for m in pick),
           "class_share_percent_of_most_classes_module": round(100 * best.classes / best.symbols, 2)}
    rows = [(m.name, m.classes, m.functions) for m in pick]
    return Task(
        "symbol-mix-stacked-01", "symbol-mix-stacked", "medium", "Classes vs Functions (stacked bars)",
        f"The image `/workspace/stacked_chart.png` stacks public classes (orange) and public functions (blue) for the eight modules of `{src}` with the most public symbols.",
        [SYM_DEF],
        ["Which module has the most public classes, and how many?",
         "What is the total number of public classes over all eight bars?",
         "What is the total number of public functions over all eight bars?",
         "For the module with the most classes, what percentage of its symbols are classes (2 decimals)?"],
        ans, {"most_classes_module": "str", "most_classes_count": "int", "total_classes": "int", "total_functions": "int", "class_share_percent_of_most_classes_module": "float"},
        {"stacked_chart.png": "stacked bars"},
        lambda d: charts.stacked_bars(d / "stacked_chart.png", rows, f"{src}: public symbols by kind (top 8 modules)"),
        "Segment labels must be attributed to the right colour before summing.",
        "Sum orange and blue segment labels separately; divide for the share.", ["stacked-bar", "sums", "percent"]).with_text(
        _table(["module", "public classes", "public functions"], rows, "stacked_chart.png (bars, left to right)"))


def stack_alpha(ms, src):
    pick = sorted((m for m in ms if m.name != "__init__.py" and m.symbols >= 3), key=lambda m: m.name)[:10]
    more = sorted(m.name for m in pick if m.classes > m.functions)
    ans = {"modules_with_more_classes_than_functions": more, "count": len(more), "total_symbols_shown": sum(m.symbols for m in pick)}
    rows = [(m.name, m.classes, m.functions) for m in pick]
    return Task(
        "symbol-mix-stacked-02", "symbol-mix-stacked", "hard", "Class-heavy Modules (alphabetical stacked bars)",
        f"The image `/workspace/stacked_chart.png` stacks public classes (orange, bottom) and public functions (blue, top) for ten modules of `{src}` in alphabetical order.",
        [SYM_DEF],
        ["Which modules have **strictly more** public classes than public functions? List them alphabetically.",
         "How many such modules are there?",
         "What is the total number of public symbols over all ten bars?"],
        ans, {"modules_with_more_classes_than_functions": "sorted_list", "count": "int", "total_symbols_shown": "int"},
        {"stacked_chart.png": "stacked bars, alphabetical"},
        lambda d: charts.stacked_bars(d / "stacked_chart.png", rows, f"{src}: public symbols by kind (alphabetical)"),
        "Ten modules, per-bar comparison of two segment values, then a grand total.",
        "Compare orange vs blue per bar; sum every label.", ["stacked-bar", "comparison"]).with_text(
        _table(["module", "public classes", "public functions"], rows, "stacked_chart.png (bars, left to right)"))


# =============================================================== E: cross-chart
def cross_chart(ms, src):
    pool = [m for m in ms if m.name != "__init__.py" and m.symbols >= 5]
    pick = sorted(sorted(pool, key=lambda m: -m.loc)[:7], key=lambda m: m.name)
    dens = sorted(((m.name, 100 * m.symbols / m.loc) for m in pick), key=lambda t: t[1])
    assert dens[-1][1] - dens[-2][1] > 0.1 and dens[1][1] - dens[0][1] > 0.1, "ambiguous extremes"
    ans = {"highest_density_module": dens[-1][0], "highest_density_symbols_per_100_loc": round(dens[-1][1], 2),
           "lowest_density_module": dens[0][0], "lowest_density_symbols_per_100_loc": round(dens[0][1], 2)}
    loc_items = [(m.name, m.loc) for m in pick]
    rows = [(m.name, m.classes, m.functions) for m in pick]
    def render(d):
        charts.bar_vertical(d / "loc_chart.png", loc_items, f"{src}: LOC per module", "Lines of code (LOC)")
        charts.stacked_bars(d / "symbols_chart.png", rows, f"{src}: public symbols per module")
    return Task(
        "cross-chart-density-01", "cross-chart", "hard", "Cross-Chart Reasoning (two images)",
        f"Two images describe the same seven modules of `{src}`: `/workspace/loc_chart.png` (lines of code) and `/workspace/symbols_chart.png` (public classes + functions, stacked). Bars are in the same alphabetical order but you must still match modules by name.",
        [LOC_DEF, SYM_DEF, "**Symbol density** = public symbols per 100 LOC = 100 × symbols / LOC."],
        ["Which module has the highest symbol density, and what is it (2 decimals)?",
         "Which module has the lowest symbol density, and what is it (2 decimals)?"],
        ans, {"highest_density_module": "str", "highest_density_symbols_per_100_loc": "float", "lowest_density_module": "str", "lowest_density_symbols_per_100_loc": "float"},
        {"loc_chart.png": "LOC bars", "symbols_chart.png": "stacked symbols"},
        render,
        "Combines two images: read stack totals, read LOC, divide per module, rank - the longest reasoning chain in the suite.",
        "For each module add the two stacked segments, divide by LOC x 100, take min/max.", ["multi-image", "ratio", "ranking"]).with_text(
        _table(["module", "LOC"], loc_items, "loc_chart.png") + "\n" + _table(["module", "public classes", "public functions"], rows, "symbols_chart.png"))


FAMILIES = [loc_top6, loc_alpha8, loc_bottom7, quad_all, quad_zoom, graph_core, graph_dense, graph_paths, stack_top8, stack_alpha, cross_chart]


def build_all(ms: list[ModuleMetrics], src: str) -> list[Task]:
    return [f(ms, src) for f in FAMILIES]
