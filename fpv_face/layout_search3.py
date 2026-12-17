"""Search for 4-prop hub positions with min separation, clearing widgets."""
import numpy as np, math

RLIM = 174.0
RP = 34.0
GAP = 2.0
MIN_HUB_SEP = 2 * RP + 10  # min distance between hub centers (disc gap + body)

def rrect_dist(px, py, cx, cy, hw, hh, r):
    qx = max(abs(px - cx) - (hw - r), 0)
    qy = max(abs(py - cy) - (hh - r), 0)
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r

# Widgets moved to corners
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

# Collect feasible points per quadrant, sorted by clearance desc
feasible = {"TL": [], "TR": [], "BL": [], "BR": []}
for hx in range(60, 407, 2):
    for hy in range(60, 407, 2):
        m, w = hub_clear(hx, hy)
        if m is not None:
            q = "TL" if hx < 233 and hy < 233 else ("TR" if hx > 233 and hy < 233 else ("BL" if hx < 233 else "BR"))
            feasible[q].append((m, hx, hy))
for q in feasible:
    feasible[q].sort(reverse=True)

print("Feasible points per quadrant (top 8):")
for q in ["TL", "TR", "BL", "BR"]:
    print(f"  {q}: {[(round(m,1), x, y) for m, x, y in feasible[q][:8]]}")

# Find best combination: one per quadrant, min separation, maximize min clearance
best = None
for mt, xt, yt in feasible["TL"][:40]:
    for mr, xr, yr in feasible["TR"][:40]:
        if math.hypot(xt - xr, yt - yr) < MIN_HUB_SEP: continue
        for mb, xb, yb in feasible["BL"][:40]:
            if math.hypot(xt - xb, yt - yb) < MIN_HUB_SEP: continue
            if math.hypot(xr - xb, yr - yb) < MIN_HUB_SEP: continue
            for mbb, xbb, ybb in feasible["BR"][:40]:
                if math.hypot(xt - xbb, yt - ybb) < MIN_HUB_SEP: continue
                if math.hypot(xr - xbb, yr - ybb) < MIN_HUB_SEP: continue
                if math.hypot(xb - xbb, yb - ybb) < MIN_HUB_SEP: continue
                mind = min(mt, mr, mb, mbb)
                if best is None or mind > best[0]:
                    best = (mind, (xt, yt), (xr, yr), (xb, yb), (xbb, ybb))
                    break  # take first BR that works (already sorted by clearance)
            if best and best[1:][3] == (xbb, ybb): break
        if best and best[1][0] == xt and best[1][1] == yt: break

if best:
    mind, tl, tr, bl, br = best
    print(f"\nBEST: mind={mind:.1f}")
    print(f"  TL={tl} TR={tr} BL={bl} BR={br}")
    print(f"  Hub separations: TL-TR={math.hypot(tl[0]-tr[0],tl[1]-tr[1]):.0f} TL-BL={math.hypot(tl[0]-bl[0],tl[1]-bl[1]):.0f} TR-BR={math.hypot(tr[0]-br[0],tr[1]-br[1]):.0f} BL-BR={math.hypot(bl[0]-br[0],bl[1]-br[1]):.0f}")
    print(f"  Outer radius from center: {max(math.hypot(x-233,y-233)+RP for x,y in [tl,tr,bl,br]):.1f}")
else:
    print("No solution found with these constraints. Try smaller RP or MIN_HUB_SEP.")
