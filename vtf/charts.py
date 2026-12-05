"""Deterministic chart renderers (Matplotlib, Agg backend, fixed fonts/dpi/metadata).

Design rules shared by every chart so the benchmark measures reasoning, not guessing:
  * every quantity the question needs is printed as a number on the figure,
  * no label overlaps (checked programmatically for scatter labels),
  * colour-blind-safe palette, high contrast, 160 dpi.
"""
from __future__ import annotations

import itertools
import math
import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.text  # noqa: E402
import matplotlib.ticker  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

DPI = 160
INK = "#1f2933"
GRID = "#d9dee3"
BLUE = "#1f6fb2"
BLUE_D = "#16486f"
ORANGE = "#d9822b"
GREEN = "#2a9d8f"
RED = "#c0392b"
PURPLE = "#7b5ea7"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.edgecolor": INK,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
    }
)


def _save(fig, path: Path) -> None:
    fig.savefig(path, dpi=DPI, metadata={"Software": None}, bbox_inches=None)
    plt.close(fig)


# --------------------------------------------------------------------------- bars
def bar_vertical(path, items, title, ylabel, ref=None):
    fig, ax = plt.subplots(figsize=(9.6, 5.4))
    names = [n for n, _ in items]
    vals = [v for _, v in items]
    cols = [BLUE_D if v == max(vals) else BLUE for v in vals]
    bars = ax.bar(names, vals, color=cols, edgecolor=INK, linewidth=0.8, width=0.68)
    top = max(vals)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + top * 0.015, f"{v}", ha="center", va="bottom", fontsize=11, fontweight="bold", zorder=5,
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.95))
    if ref:
        ax.axhline(ref[1], color=RED, ls="--", lw=1.6, label=ref[0], zorder=2)
        ax.legend(loc="upper right", frameon=True)
    ax.set_ylim(0, top * 1.12)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=13, pad=12)
    ax.grid(axis="y", color=GRID, ls="--", lw=0.8)
    ax.set_axisbelow(True)
    plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    fig.tight_layout()
    _save(fig, path)


def bar_horizontal(path, items, title, xlabel, ref=None):
    fig, ax = plt.subplots(figsize=(9.6, 5.8))
    names = [n for n, _ in items][::-1]
    vals = [v for _, v in items][::-1]
    bars = ax.barh(names, vals, color=BLUE, edgecolor=INK, linewidth=0.8, height=0.66)
    top = max(vals)
    for b, v in zip(bars, vals):
        ax.text(v + top * 0.012, b.get_y() + b.get_height() / 2, f"{v}", va="center", fontsize=11, fontweight="bold", zorder=5,
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.95))
    if ref:
        ax.axvline(ref[1], color=RED, ls="--", lw=1.6, label=ref[0], zorder=2)
        ax.legend(loc="lower right", frameon=True)
    ax.set_xlim(0, top * 1.12)
    ax.set_xlabel(xlabel)
    ax.set_title(title, fontsize=13, pad=12)
    ax.grid(axis="x", color=GRID, ls="--", lw=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    _save(fig, path)


def stacked_bars(path, rows, title):
    """rows: [(name, classes, functions)] drawn left to right in the given order."""
    fig, ax = plt.subplots(figsize=(10.4, 5.6))
    names = [r[0] for r in rows]
    cls = [r[1] for r in rows]
    fn = [r[2] for r in rows]
    b1 = ax.bar(names, cls, color=ORANGE, edgecolor=INK, linewidth=0.8, width=0.66, label="Public classes")
    b2 = ax.bar(names, fn, bottom=cls, color=BLUE, edgecolor=INK, linewidth=0.8, width=0.66, label="Public functions")
    for bar, v, base in [(b, v, 0) for b, v in zip(b1, cls)] + [(b, v, c) for b, v, c in zip(b2, fn, cls)]:
        if v > 0:
            ax.text(bar.get_x() + bar.get_width() / 2, base + v / 2, str(v), ha="center", va="center", color="white", fontsize=11, fontweight="bold")
    ax.set_ylabel("Public top-level symbols")
    ax.set_title(title, fontsize=13, pad=12)
    ax.set_ylim(0, max(c + f for c, f in zip(cls, fn)) * 1.15)
    ax.legend(loc="upper right", frameon=True)
    ax.grid(axis="y", color=GRID, ls="--", lw=0.8)
    ax.set_axisbelow(True)
    plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    fig.tight_layout()
    _save(fig, path)


# --------------------------------------------------------------------------- quadrant scatter
def _seg_dist(a, b, p):
    """Distance from point p to segment ab (pixels)."""
    (ax_, ay), (bx, by), (px, py) = a, b, p
    L2 = (bx - ax_) ** 2 + (by - ay) ** 2
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax_) * (bx - ax_) + (py - ay) * (by - ay)) / L2))
    return math.hypot(px - (ax_ + t * (bx - ax_)), py - (ay + t * (by - ay)))


def _box_dist(box, marker):
    """Pixel distance from a label box to a marker's centre."""
    cx, cy = (marker[0] + marker[2]) / 2, (marker[1] + marker[3]) / 2
    dx = max(box[0] - cx, 0, cx - box[2])
    dy = max(box[1] - cy, 0, cy - box[3])
    return math.hypot(dx, dy)


_OFFSETS = [(8, 8), (8, -16), (-8, 8), (-8, -16), (14, 0), (-14, 0), (0, 14), (0, -20),
            (22, 14), (22, -22), (-22, 14), (-22, -22), (30, 0), (-30, 0),
            (40, 30), (40, -36), (-40, 30), (-40, -36), (60, 18), (60, -30), (-60, 18), (-60, -30),
            (20, 44), (-20, 44), (20, -50), (-20, -50), (80, 0), (-80, 0), (50, 55), (-50, 55), (50, -60), (-50, -60)]


def scatter_quadrant(path, pts, x_thr, y_thr, title, xlabel, ylabel, xlim, ylim, xlog=False):
    """pts: [(name, x, y)].  Raises if labels cannot be placed without overlap."""
    fig, ax = plt.subplots(figsize=(10.4, 6.2))
    if xlog:
        ax.set_xscale("log")
        ax.set_xticks([50, 100, 200, 500, 1000, 2000, 4000])
        ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.minorticks_off()
        xlabel += "  (log scale)"
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.axvline(x_thr, color=RED, ls="--", lw=1.6, label=f"LOC threshold = {x_thr}")
    ax.axhline(y_thr, color=BLUE, ls="--", lw=1.6, label=f"Symbol threshold = {y_thr}")
    ax.scatter([p[1] for p in pts], [p[2] for p in pts], s=90, color=GREEN, edgecolor=INK, zorder=3)
    ax.grid(color=GRID, ls=":", lw=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=13, pad=12)
    ax.legend(loc="lower right", frameon=True)
    fig.tight_layout()
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()

    placed = []
    markers = []
    for name, x, y in pts:
        px, py = ax.transData.transform((x, y))
        markers.append((px - 9, py - 9, px + 9, py + 9))

    def overlap(a, b):
        return not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])

    ax_box = ax.get_window_extent(rend)
    lg_box = ax.get_legend().get_window_extent(rend)
    order = sorted(range(len(pts)), key=lambda i: -sum(abs(pts[i][1] - q[1]) < (xlim[1] - xlim[0]) * 0.08 and abs(pts[i][2] - q[2]) < (ylim[1] - ylim[0]) * 0.1 for q in pts))
    for i in order:
        name, x, y = pts[i]
        label = f"{name} ({x}, {y})"
        ok = False
        for dx, dy in _OFFSETS:
            t = ax.annotate(label, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=9.5, ha="left" if dx >= 0 else "right", va="bottom", zorder=5,
                              bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9),
                              arrowprops=dict(arrowstyle="-", color="#7b8794", lw=0.8, shrinkA=0, shrinkB=5) if max(abs(dx), abs(dy)) > 20 else None)
            t.update_positions(rend)
            bb = matplotlib.text.Text.get_window_extent(t, rend)
            box = (bb.x0 - 2, bb.y0 - 2, bb.x1 + 2, bb.y1 + 2)
            inside = box[0] >= ax_box.x0 and box[2] <= ax_box.x1 and box[1] >= ax_box.y0 and box[3] <= ax_box.y1
            clash = any(overlap(box, b) for b in placed) or any(overlap(box, m) for j, m in enumerate(markers) if j != i) or overlap(box, (lg_box.x0, lg_box.y0, lg_box.x1, lg_box.y1))
            # keep the label from crossing a threshold line (would blur which side a point is on)
            tx0, ty0 = ax.transData.inverted().transform((box[0], box[1]))
            tx1, ty1 = ax.transData.inverted().transform((box[2], box[3]))
            cross = (tx0 < x_thr < tx1) or (ty0 < y_thr < ty1)
            # the label's nearest dot must be its own dot (no mis-attribution of names to points)
            # (or, for a far label, a leader line ties it to its dot without passing near another dot)
            own = _box_dist(box, markers[i])
            nearest_other = min((_box_dist(box, m) for j, m in enumerate(markers) if j != i), default=1e9)
            if max(abs(dx), abs(dy)) > 20:
                mcx, mcy = (markers[i][0] + markers[i][2]) / 2, (markers[i][1] + markers[i][3]) / 2
                ex = min(max(mcx, box[0]), box[2]); ey = min(max(mcy, box[1]), box[3])
                attributed = all(_seg_dist((mcx, mcy), (ex, ey), ((m[0] + m[2]) / 2, (m[1] + m[3]) / 2)) > 14
                                 for j, m in enumerate(markers) if j != i)
            else:
                attributed = own + 6 < nearest_other
            if inside and not clash and not cross and attributed:
                placed.append(box)
                ok = True
                break
            t.remove()
        if not ok:
            plt.close(fig)
            raise RuntimeError(f"cannot place label for {name} without overlap")
    _save(fig, path)


# --------------------------------------------------------------------------- directed graph
def _crossings(order, edges):
    n = len(order)
    pos = {m: i for i, m in enumerate(order)}
    chords = [tuple(sorted((pos[a], pos[b]))) for a, b in edges]
    c = 0
    for (a, b), (x, y) in itertools.combinations(chords, 2):
        if len({a, b, x, y}) < 4:
            continue
        if (a < x < b) != (a < y < b):
            c += 1
    return c


def best_circular_order(nodes, edges, seed=7, tries=4000):
    rng = random.Random(seed)
    best, best_c = list(nodes), None
    cur = list(nodes)
    for _ in range(tries):
        rng.shuffle(cur)
        c = _crossings(cur, edges)
        if best_c is None or c < best_c:
            best, best_c = list(cur), c
    return best


# Legibility contract for graphs (enforced, not hoped for): every arrow has its own port on the node
# border, arrowheads are >= MIN_TIP_GAP apart, and no edge passes underneath a node box it does not
# connect. Data units: 1.0 ~ 440 px at the rendered size, so 0.05 ~ 22 px.
MIN_TIP_GAP = 0.05
BOX_H = 0.13
RING_PAD = 0.035


def _box_wh(name):
    return 0.036 * len(name) + 0.10, BOX_H


def _rect_perimeter_point(cx, cy, w, h, s):
    """Point at perimeter distance s (counter-clockwise from the right-middle) on a w*h rectangle."""
    P = 2 * (w + h)
    s %= P
    segs = [(h / 2, lambda t: (cx + w / 2, cy + t)),            # right edge, going up from middle
            (w, lambda t: (cx + w / 2 - t, cy + h / 2)),         # top edge, going left
            (h, lambda t: (cx - w / 2, cy + h / 2 - t)),         # left edge, going down
            (w, lambda t: (cx - w / 2 + t, cy - h / 2)),         # bottom edge, going right
            (h / 2, lambda t: (cx + w / 2, cy - h / 2 + t))]     # right edge, back to middle
    for L, f in segs:
        if s <= L:
            return f(s)
        s -= L
    return segs[-1][1](segs[-1][0])


def _ray_to_perimeter_s(w, h, ang):
    """Perimeter coordinate (as in _rect_perimeter_point) where a ray from the centre at `ang` exits."""
    dx, dy = math.cos(ang), math.sin(ang)
    tx = (w / 2) / abs(dx) if abs(dx) > 1e-12 else math.inf
    ty = (h / 2) / abs(dy) if abs(dy) > 1e-12 else math.inf
    t = min(tx, ty)
    x, y = dx * t, dy * t
    if t == tx and dx > 0:
        return y if y >= 0 else 2 * (w + h) + y
    if t == ty and dy > 0:
        return h / 2 + (w / 2 - x)
    if t == tx and dx < 0:
        return h / 2 + w + (h / 2 - y)
    return h / 2 + w + h + (x + w / 2)


def _spread(values, gap, period):
    """Push circular positions apart so neighbours are >= gap apart (deterministic relaxation)."""
    n = len(values)
    if n < 2:
        return list(values)
    gap = min(gap, period / n * 0.95)
    order = sorted(range(n), key=lambda i: values[i])
    v = [values[i] for i in order]
    for _ in range(400):
        moved = False
        for k in range(n):
            a, b = v[k], v[(k + 1) % n] + (period if k == n - 1 else 0)
            d = b - a
            if d < gap - 1e-9:
                push = (gap - d) / 2
                v[k] -= push
                v[(k + 1) % n] += push
                moved = True
        if not moved:
            break
    out = [0.0] * n
    for i, val in zip(order, v):
        out[i] = val % period
    return out


def _control(p0, p2, rad):
    """Control point used by matplotlib's arc3 connection style (quadratic Bezier)."""
    (x1, y1), (x2, y2) = p0, p2
    return ((x1 + x2) / 2 + rad * (y2 - y1), (y1 + y2) / 2 - rad * (x2 - x1))


def _bezier(p0, c, p2, n=48):
    pts = []
    for i in range(n + 1):
        t = i / n
        a, b, d = (1 - t) ** 2, 2 * (1 - t) * t, t * t
        pts.append((a * p0[0] + b * c[0] + d * p2[0], a * p0[1] + b * c[1] + d * p2[1]))
    return pts


NORMAL_RADS = [0.07, -0.07, 0.16, -0.16, 0.26, -0.26, 0.0, 0.36, -0.36]
MUTUAL_RADS = [0.22, 0.32, 0.14, 0.42]


def _layout(order, edges, iterations=8):
    """Route every edge; bend edges that would pass under a node box (per-edge curvature search)."""
    idx = {e: 0 for e in edges}
    es = set(edges)
    lay = None
    for _ in range(iterations):
        rads = {(a, b): (MUTUAL_RADS if (b, a) in es else NORMAL_RADS)[idx[(a, b)]] for a, b in edges}
        lay = _layout_once(order, edges, rads)
        bad = lay[3]["bad_edges"]
        if not bad:
            break
        for e in bad:
            opts = MUTUAL_RADS if (e[1], e[0]) in es else NORMAL_RADS
            idx[e] = min(idx[e] + 1, len(opts) - 1)
    return lay


def _layout_once(order, edges, rads):
    """Return (centres, sizes, routed edges [(a, b, p_from, p_to, rad)], report) for a circular order."""
    n = len(order)
    pos = {m: (1.65 * math.cos(math.pi / 2 - 2 * math.pi * i / n), 1.12 * math.sin(math.pi / 2 - 2 * math.pi * i / n)) for i, m in enumerate(order)}
    size = {m: _box_wh(m) for m in order}
    # natural port of every edge end = where the curve's initial tangent leaves the (inflated) box
    ends = {m: [] for m in order}          # m -> [(edge, role)]
    nat = {}
    for a, b in edges:
        c = _control(pos[a], pos[b], rads[(a, b)])
        for m, role in ((a, "src"), (b, "dst")):
            w, h = size[m][0] + 2 * RING_PAD, size[m][1] + 2 * RING_PAD
            ang = math.atan2(c[1] - pos[m][1], c[0] - pos[m][0])
            nat[(a, b, role)] = _ray_to_perimeter_s(w, h, ang)
            ends[m].append(((a, b), role))
    port = {}
    for m, lst in ends.items():
        w, h = size[m][0] + 2 * RING_PAD, size[m][1] + 2 * RING_PAD
        spread = _spread([nat[(e[0], e[1], r)] for e, r in lst], MIN_TIP_GAP * 1.35, 2 * (w + h))
        for (e, r), sv in zip(lst, spread):
            port[(e[0], e[1], r)] = _rect_perimeter_point(pos[m][0], pos[m][1], w, h, sv)
    routed = [(a, b, port[(a, b, "src")], port[(a, b, "dst")], rads[(a, b)]) for a, b in edges]
    # --- legibility report
    hits, bad = 0, []
    for a, b, p0, p2, rad in routed:
        n_hit = 0
        for x, y in _bezier(p0, _control(p0, p2, rad), p2)[1:-1]:
            for m in order:
                w, h = size[m]
                if abs(x - pos[m][0]) < w / 2 + 0.015 and abs(y - pos[m][1]) < h / 2 + 0.015:
                    n_hit += 1
                    break
        if n_hit:
            hits += n_hit
            bad.append((a, b))
    tips = [r[3] for r in routed]
    ends_all = [r[2] for r in routed] + tips
    min_gap = min((math.dist(p, q) for p, q in itertools.combinations(ends_all, 2)), default=9.0)
    return pos, size, routed, {"node_hits": hits, "bad_edges": bad, "min_port_gap": min_gap, "crossings": _crossings(order, edges)}


def import_graph(path, nodes, edges, title, seed=7):
    """Directed import graph on a circle. Raises if the legibility contract cannot be met."""
    rng = random.Random(seed)
    cands, seen, cur = [], set(), list(nodes)
    for _ in range(4000):
        rng.shuffle(cur)
        key = tuple(cur)
        if key not in seen:
            seen.add(key)
            cands.append((_crossings(cur, edges), list(cur)))
    cands.sort(key=lambda t: t[0])
    best, legible = None, 0
    for _, order in cands:                      # fewest chord crossings first; stop after a few legible layouts
        lay = _layout(order, edges)
        rep = lay[3]
        ok = rep["node_hits"] == 0 and rep["min_port_gap"] >= MIN_TIP_GAP
        score = (not ok, rep["node_hits"], rep["crossings"], -round(rep["min_port_gap"], 3))
        if best is None or score < best[0]:
            best = (score, lay)
        legible += ok
        if legible >= 6:
            break
    pos, size, routed, rep = best[1]
    if rep["node_hits"] or rep["min_port_gap"] < MIN_TIP_GAP:
        raise RuntimeError(f"graph {title!r} not legible: {rep}")

    fig, ax = plt.subplots(figsize=(12.4, 9.0))
    ax.set_xlim(-2.25, 2.25)
    ax.set_ylim(-1.5, 1.45)
    ax.set_aspect("equal")
    ax.axis("off")
    for m, (x, y) in pos.items():
        w, h = size[m]
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.01,rounding_size=0.035",
                                    fc="#eaf2fa", ec=INK, lw=1.4, zorder=3))
        ax.text(x, y, m, ha="center", va="center", fontsize=10, fontweight="bold", zorder=4)
    edge_set = set((a, b) for a, b, *_ in routed)
    for a, b, p0, p2, rad in sorted(routed):
        mutual = (b, a) in edge_set
        ax.add_patch(FancyArrowPatch(p0, p2, connectionstyle=f"arc3,rad={rad}", arrowstyle="-|>", mutation_scale=15,
                                     lw=1.5, color=RED if mutual else INK, shrinkA=0, shrinkB=0, alpha=0.95, zorder=2))
    ax.set_title(title, fontsize=13, pad=6)
    ax.text(0, -1.46, "Arrow A → B: module A imports module B.   Red arrows: A and B import each other.", ha="center", fontsize=10)
    fig.tight_layout()
    _save(fig, path)
    return rep
