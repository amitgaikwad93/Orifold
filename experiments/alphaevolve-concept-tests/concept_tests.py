"""Tests of the simple geometric claims in docs/VPS_AlphaEvolve.txt.

Zero-thickness rigid panels. Run: python3 concept_tests.py  (writes results.json)
Fixed seeds; numpy only.
"""
import json, math
import numpy as np

rng = np.random.default_rng(20261211)
OUT = {}

# ---------- helpers ----------
BOX_EDGES = [((0,0,0),(1,0,0)),((0,1,0),(1,1,0)),((0,0,1),(1,0,1)),((0,1,1),(1,1,1)),
             ((0,0,0),(0,1,0)),((1,0,0),(1,1,0)),((0,0,1),(0,1,1)),((1,0,1),(1,1,1)),
             ((0,0,0),(0,0,1)),((1,0,0),(1,0,1)),((0,1,0),(0,1,1)),((1,1,0),(1,1,1))]

def box_section_area(B, n, d):
    """Area of the plane {x : n.x = d} inside box [0,B]."""
    pts = []
    for a, b in BOX_EDGES:
        p = np.array(a) * B; q = np.array(b) * B
        fp, fq = n @ p - d, n @ q - d
        if fp == fq: continue
        t = fp / (fp - fq)
        if 0 <= t <= 1: pts.append(p + t * (q - p))
    if len(pts) < 3: return 0.0
    pts = np.array(pts)
    c = pts.mean(0)
    u = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u)
    v = np.cross(n, u)
    xy = np.stack([(pts - c) @ u, (pts - c) @ v], 1)
    order = np.argsort(np.arctan2(xy[:, 1], xy[:, 0]))
    xy = xy[order]
    x, y = xy[:, 0], xy[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))

def unit(v): return v / np.linalg.norm(v)

def max_box_section(B, iters=3000):
    best, bn, bd = 0.0, None, None
    for _ in range(iters):
        n = unit(rng.normal(size=3)); d = n @ (rng.random(3) * B)
        a = box_section_area(B, n, d)
        if a > best: best, bn, bd = a, n, d
    step = 0.2
    for _ in range(4000):  # local refinement
        n = unit(bn + rng.normal(size=3) * step); d = bd + rng.normal() * step * B.max()
        a = box_section_area(B, n, d)
        if a > best: best, bn, bd = a, n, d
        else: step *= 0.999
    return best

def claim_area(B):
    b1, b2, b3 = sorted(B)
    return b3 * math.hypot(b1, b2)

# ---------- T1: largest flat panel in a box ----------
t1 = []
for _ in range(300):
    B = rng.uniform(1, 20, size=3)
    t1.append((max_box_section(B, 400), claim_area(B)))
ratios = np.array([m / c for m, c in t1])
OUT["T1_box_max_section"] = {
    "boxes": len(t1),
    "max_found_over_claim_max": float(ratios.max()),
    "max_found_over_claim_mean": float(ratios.mean()),
    "boxes_where_search_beat_claim_by_more_than_0.1pct": int((ratios > 1.001).sum()),
}

# cylinder: section area by grid sampling within the plane
def cyl_section_area(D, h, n, p0, res=120):
    R = D / 2
    u = unit(np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0])); v = np.cross(n, u)
    L = math.hypot(D, h)
    s = np.linspace(-L, L, res); S, T = np.meshgrid(s, s)
    P = p0 + S[..., None] * u + T[..., None] * v
    inside = (P[..., 0] ** 2 + P[..., 1] ** 2 <= R * R) & (P[..., 2] >= 0) & (P[..., 2] <= h)
    return inside.mean() * (2 * L) ** 2

def rect_in_cyl_best(D, h):
    w = np.linspace(1e-6, D, 2001)
    return float((w * np.sqrt(D * D - w * w + h * h)).max())

t1c = []
for _ in range(25):
    D, h = rng.uniform(2, 20), rng.uniform(2, 20)
    best = 0
    for _ in range(600):
        n = unit(rng.normal(size=3)); p0 = np.array([0, 0, rng.uniform(0, h)])
        best = max(best, cyl_section_area(D, h, n, p0))
    t1c.append({"D": D, "h": h, "max_section_found": best, "axial_D_times_h": D * h,
                "best_tilted_rectangle": rect_in_cyl_best(D, h)})
OUT["T1_cylinder"] = {
    "cylinders": len(t1c),
    "max_section_over_axial_rectangle_mean": float(np.mean([r["max_section_found"] / r["axial_D_times_h"] for r in t1c])),
    "max_section_over_axial_rectangle_max": float(np.max([r["max_section_found"] / r["axial_D_times_h"] for r in t1c])),
    "best_tilted_rectangle_over_axial_mean": float(np.mean([r["best_tilted_rectangle"] / r["axial_D_times_h"] for r in t1c])),
    "note": "grid sampling, about 1-2% resolution error",
}

# ---------- placement windows: rectangles a trivial program can certainly place ----------
def box_windows(B):
    b = list(B); out = []
    for i in range(3):
        j, k = [x for x in range(3) if x != i]
        out.append((b[i], math.hypot(b[j], b[k])))  # side along axis i, other side on the jk diagonal
    return out

def cyl_windows(D, h, steps=400):
    return [(w, math.sqrt(D * D - w * w + h * h)) for w in np.linspace(D / steps, D, steps)]

def grid_count(W, H, windows):
    """Fewest tiles of an m x n map fold whose tile fits some window."""
    best = math.inf
    for r1, r2 in windows:
        for a, b in ((r1, r2), (r2, r1)):
            best = min(best, math.ceil(W / a - 1e-9) * math.ceil(H / b - 1e-9))
    return best

def accordion_count(W, H, windows):
    """Fewest panels of a one-direction accordion (strips across the full other side)."""
    best = math.inf
    for r1, r2 in windows:
        for a, b in ((r1, r2), (r2, r1)):
            if H <= b + 1e-9: best = min(best, math.ceil(W / a - 1e-9))
            if W <= b + 1e-9: best = min(best, math.ceil(H / a - 1e-9))
    return best

def kmin_box(W, H, B):
    return math.ceil(W * H / claim_area(B) - 1e-9)

# ---------- T2: the document's worked examples ----------
B = np.array([3, 4, 10.0])
OUT["T2_examples"] = {
    "box_3x4x10_space_diagonal": math.sqrt(125), "box_3x4x10_max_panel_area": claim_area(B),
    "sheet_20x20_6_panels_avg_area": 400 / 6,
    "box_4x4x10_max_panel_area": claim_area(np.array([4, 4, 10.0])),
    "sheet_20x20_box_4x4x10_kmin": kmin_box(20, 20, np.array([4, 4, 10.0])),
    "sheet_20x20_box_4x4x10_accordion_panels": accordion_count(20, 20, box_windows([4, 4, 10.0])),
    "sheet_20x20_box_4x4x10_mapfold_panels": grid_count(20, 20, box_windows([4, 4, 10.0])),
    "box_3x4x9.8_max_panel_area": claim_area(np.array([3, 4, 9.8])),
    "sheet_20x20_box_3x4x9.8_kmin": kmin_box(20, 20, np.array([3, 4, 9.8])),
    "sheet_20x20_box_3x4x9.8_mapfold_panels": grid_count(20, 20, box_windows([3, 4, 9.8])),
}

# ---------- T3: how often does a plain map fold already reach the panel floor? ----------
def t3(n=20000):
    rows = []
    for _ in range(n):
        W, H = rng.uniform(5, 60, 2)
        comp = rng.uniform(1.2, 12)           # how much smaller than the sheet the box is
        b = np.sort(rng.uniform(0.2, 1.0, 3)) * max(W, H) / comp
        k = kmin_box(W, H, b); g = grid_count(W, H, box_windows(b)); a = accordion_count(W, H, box_windows(b))
        rows.append((k, g, a))
    r = np.array(rows, float)
    return {
        "cases": n,
        "mapfold_equals_floor_pct": float(100 * (r[:, 1] == r[:, 0]).mean()),
        "mapfold_within_25pct_of_floor_pct": float(100 * (r[:, 1] <= 1.25 * r[:, 0]).mean()),
        "floor_over_mapfold_mean": float((r[:, 0] / r[:, 1]).mean()),
        "floor_over_mapfold_p10": float(np.percentile(r[:, 0] / r[:, 1], 10)),
        "accordion_possible_pct": float(100 * np.isfinite(r[:, 2]).mean()),
        "accordion_equals_mapfold_pct": float(100 * (r[:, 2] == r[:, 1]).mean()),
    }
OUT["T3_mapfold_vs_floor_box"] = t3()

def t3_cyl(n=5000):
    rows = []
    for _ in range(n):
        W, H = rng.uniform(5, 60, 2); comp = rng.uniform(1.2, 12)
        D, h = rng.uniform(0.2, 1.0, 2) * max(W, H) / comp
        wins = cyl_windows(D, h, 200)
        floor = math.ceil(W * H / max(a * b for a, b in wins) - 1e-9)  # floor using best placeable rectangle (optimistic floor)
        rows.append((floor, grid_count(W, H, wins)))
    r = np.array(rows, float)
    return {"cases": n, "mapfold_equals_rectangle_floor_pct": float(100 * (r[:, 1] == r[:, 0]).mean()),
            "floor_over_mapfold_mean": float((r[:, 0] / r[:, 1]).mean()),
            "note": "floor here uses the largest placeable rectangle, not a proven maximum section"}
OUT["T3_mapfold_vs_floor_cylinder"] = t3_cyl()

# ---------- T4/T5: the document's own exam generator (L265-296) ----------
def gen_suite():
    u = rng.uniform; cases = []
    for _ in range(75):
        W, H = u(15, 30), u(8, 15); cases.append(("A", W, H, np.array([u(2.5, W * 0.5), H + 0.5, u(8, 20)]), 12))
    for _ in range(88):
        W, H = u(16, 28), u(16, 28); cases.append(("B", W, H, np.array([u(4, W * 0.55), u(4, H * 0.55), u(4, 15)]), 16))
    for _ in range(50):
        W, H = u(18, 26), u(18, 26); cases.append(("C", W, H, np.array([u(5, W * 0.55), u(5, H * 0.55), u(4, 12)]), 8))
    for _ in range(37):
        W, H = u(20, 30), u(20, 30); t = min(W, H) / 6 * 0.6; cases.append(("D", W, H, np.array([t, t, t]), 6))
    return cases

def trivial_engine(W, H, B, cap):
    """Map fold with fewest tiles, refuse only when the counting bound proves impossibility."""
    if kmin_box(W, H, B) > cap: return "INFEASIBLE", None
    g = grid_count(W, H, box_windows(B))
    return ("FOLD", g) if g <= cap else ("FAIL", g)

tiers = {t: {"n": 0, "pass": 0, "provably_impossible_but_labelled_feasible": 0, "parsimony": []} for t in "ABCD"}
for _ in range(40):  # 40 freshly generated suites = 10,000 cases
    for t, W, H, B, cap in gen_suite():
        s = tiers[t]; s["n"] += 1
        k = kmin_box(W, H, B)
        if t != "D" and k > cap: s["provably_impossible_but_labelled_feasible"] += 1
        status, g = trivial_engine(W, H, B, cap)
        ok = (status == "INFEASIBLE") if t == "D" else (status == "FOLD")
        s["pass"] += ok
        if status == "FOLD": s["parsimony"].append(k / g)
OUT["T4_T5_doc_generator_with_trivial_engine"] = {
    t: {"cases": s["n"], "trivial_pass_pct": round(100 * s["pass"] / s["n"], 1),
        "labelled_feasible_but_provably_impossible_pct": round(100 * s["provably_impossible_but_labelled_feasible"] / s["n"], 1),
        "mean_parsimony_kmin_over_panels": round(float(np.mean(s["parsimony"])), 3) if s["parsimony"] else None}
    for t, s in tiers.items()}

# ---------- T6: is "better than the previous best" just luck? ----------
true_p, n_cases, iters, trials = 0.90, 88, 50, 4000
scores = rng.binomial(n_cases, true_p, size=(trials, iters)) / n_cases
running_best = np.maximum.accumulate(scores, axis=1)
improvements = (np.diff(running_best, axis=1) > 0).sum(1)
OUT["T6_noise"] = {
    "true_pass_rate": true_p, "cases_per_tier": n_cases, "iterations_with_no_real_change": iters,
    "std_error_pct": round(100 * math.sqrt(true_p * (1 - true_p) / n_cases), 1),
    "mean_fake_improvements_accepted": round(float(improvements.mean()), 1),
    "mean_best_score_reported_pct": round(100 * float(running_best[:, -1].mean()), 1),
}

json.dump(OUT, open("results.json", "w"), indent=2)
print(json.dumps(OUT, indent=2))
