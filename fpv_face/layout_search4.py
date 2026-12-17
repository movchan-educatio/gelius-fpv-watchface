"""Greedy search: pick best feasible hub per quadrant with min separation."""
import numpy as np, math

RLIM = 174.0
RP = 30.0
GAP = 2.0
MIN_HUB_SEP = 2 * RP + 8  # 68

def rrect_dist(px, py, cx, cy, hw, hh, r):
    qx = max(abs(px - cx) - (hw - r), 0)
    qy = max(abs(py - cy) - (hh - r), 0)
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r

WIDGETS = [
    ("date", "circle", 96, 238, 47),
    ("battery", "circle", 128, 68, 19),
    ("hrpanel", "rrect", 300, 100, 44, 22, 9),
    ("hrnum", "rrect", 300, 136, 18, 10, 2),
    ("clock", "rrect", 350, 235, 46, 22, 8),
    ("steps", "rrect", 295, 303, 58, 12, 8),
    ("leftpill", "rrect", 150, 356, 32, 15, 14),
    ("rightpill", "rrect", 295, 356, 42, 15, 14),
    ("weeklabel", "rect", 233, 399, 26, 9, 0),
    ("battlabel", "rrect", 128, 97, 7, 3, 1),
    ("4S", "rrect", 155, 52, 5, 3, 1),
]

def obs_dist(px, py):
    out = []
    for w in WIDGETS:
        name = w[0]; typ = w[1]
        if typ == "circle":
            _, _, cx, cy, r = w
            out.append((name, math.hypot(px - cx, py - cy) - r))
        else:
            _, _, cx, cy, hw, hh, r = w
            out.append((name, rrect_dist(px, py, cx, cy, hw, hh, r)))
    out.append(("bezel", RLIM - math.hypot(px - 233, py - 233)))
    return out

def hub_clear(hx, hy):
    if math.hypot(hx - 233, hy - 233) > RLIM - RP - 1:
        return None, ""
    mind = 1e9; worst = ""
    for name, d in obs_dist(hx, hy):
        if d < RP + GAP:
            return None, f"{name}:{d:.1f}"
        if d < mind:
            mind = d; worst = name
    return mind, worst

# Collect ALL feasible points per quadrant
feasible = {"TL": [], "TR": [], "BL": [], "BR": []}
for hx in range(70, 397, 2):
    for hy in range(70, 397, 2):
        m, w = hub_clear(hx, hy)
        if m is not None:
            q = "TL" if hx < 233 and hy < 233 else ("TR" if hx > 233 and hy < 233 else ("BL" if hx < 233 else "BR"))
            feasible[q].append((m, hx, hy))
for q in feasible:
    feasible[q].sort(reverse=True)

print(f"Feasible points: TL={len(feasible['TL'])} TR={len(feasible['TR'])} BL={len(feasible['BL'])} BR={len(feasible['BR'])}")

# Greedy: pick best TL, then best TR far from TL, etc.
def sep_ok(p1, p2):
    return math.hypot(p1[0]-p2[0], p1[1]-p2[1]) >= MIN_HUB_SEP

chosen = []
for q in ["TL", "TR", "BL", "BR"]:
    for m, x, y in feasible[q]:
        if all(sep_ok((x, y), (cx, cy)) for _, cx, cy in chosen):
            chosen.append((m, x, y))
            print(f"  {q}: ({x},{y}) clearance={m:.1f}")
            break
    else:
        print(f"  {q}: NO FEASIBLE POINT!")

if len(chosen) == 4:
    mind = min(m for m, _, _ in chosen)
    hubs = [(x, y) for _, x, y in chosen]
    print(f"\nMin clearance: {mind:.1f}")
    print(f"Hubs TL,TR,BL,BR: {hubs}")
    print(f"Outer radius from center: {max(math.hypot(x-233,y-233)+RP for x,y in hubs):.1f}")
    print(f"Hub separations:")
    for i in range(4):
        for j in range(i+1, 4):
            print(f"  {hubs[i]}-{hubs[j]}: {math.hypot(hubs[i][0]-hubs[j][0],hubs[i][1]-hubs[j][1]):.0f}")
