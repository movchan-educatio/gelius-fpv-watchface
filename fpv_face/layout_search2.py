"""Search for 4-prop hub positions (possibly asymmetric) clearing widgets."""
import numpy as np, math, json

RLIM = 174.0
RP = 34.0
GAP = 2.0

def rrect_dist(px, py, cx, cy, hw, hh, r):
    qx = max(abs(px - cx) - (hw - r), 0)
    qy = max(abs(py - cy) - (hh - r), 0)
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r

# Move widgets to corners to free central zones for props
WIDGETS = [
    ("date", "circle", 96, 238, 47),          # left edge
    ("battery", "circle", 128, 68, 19),       # top-left corner
    ("hrpanel", "rrect", 300, 100, 44, 22, 9),  # top-right, moved up/right
    ("hrnum", "rrect", 300, 136, 18, 10, 2),
    ("clock", "rrect", 350, 235, 46, 22, 8),  # right side, moved right
    ("steps", "rrect", 295, 303, 58, 12, 8),  # bottom-right
    ("leftpill", "rrect", 150, 356, 32, 15, 14),  # bottom-left
    ("rightpill", "rrect", 295, 356, 42, 15, 14), # bottom-right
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
    """Check one hub position. Returns (mindist, worst_name) or None."""
    if math.hypot(hx - 233, hy - 233) > RLIM - RP - 1:
        return None, ""
    mind = 1e9; worst = ""
    for name, d in obs_dist(hx, hy):
        if d < RP + GAP:
            return None, f"{name}:{d:.1f}"
        if d < mind:
            mind = d; worst = name
    return mind, worst

# Try symmetric hubs first
print("=== Symmetric hubs (hx, hy) ===")
best_sym = None
for hx in np.arange(24, 56, 1):
    for hy in np.arange(22, 56, 1):
        hubs = [(233 - hx, 233 - hy), (233 + hx, 233 - hy),
                (233 - hx, 233 + hy), (233 + hx, 233 + hy)]
        ok = True; mind = 1e9
        for hx_, hy_ in hubs:
            m, w = hub_clear(hx_, hy_)
            if m is None:
                ok = False; break
            mind = min(mind, m)
        if ok and (best_sym is None or mind > best_sym[0]):
            best_sym = (mind, round(hx, 1), round(hy, 1))
print("Best symmetric:", best_sym)

# Try asymmetric: each hub independently chosen from feasible points
print("\n=== Collecting feasible hub points ===")
feasible = []
for hx in np.arange(60, 406, 2):
    for hy in np.arange(60, 406, 2):
        m, w = hub_clear(hx, hy)
        if m is not None:
            feasible.append((m, hx, hy))
feasible.sort(reverse=True)
print(f"Total feasible points: {len(feasible)}")
print("Top 15 feasible points (mindist, x, y):")
for m, x, y in feasible[:15]:
    print(f"  {m:.1f}  ({x:.0f},{y:.0f})")

# Find 4 feasible points, one per quadrant, maximizing min clearance
quadrants = {
    "TL": lambda x, y: x < 233 and y < 233,
    "TR": lambda x, y: x > 233 and y < 233,
    "BL": lambda x, y: x < 233 and y > 233,
    "BR": lambda x, y: x > 233 and y > 233,
}
quad_best = {}
for qname, qtest in quadrants.items():
    for m, x, y in feasible:
        if qtest(x, y):
            quad_best[qname] = (m, x, y)
            break
print("\nBest per quadrant:")
for q in ["TL", "TR", "BL", "BR"]:
    print(f"  {q}: {quad_best.get(q)}")

# Check that 4 quadrant hubs work together (each individually feasible is enough
# since props don't overlap each other when hubs are in different quadrants)
if all(q in quad_best for q in ["TL", "TR", "BL", "BR"]):
    hubs = [quad_best[q][1:] for q in ["TL", "TR", "BL", "BR"]]
    mind = min(quad_best[q][0] for q in ["TL", "TR", "BL", "BR"])
    print(f"\n4 hubs: {[(round(x,1),round(y,1)) for x,y in hubs]}")
    print(f"Min clearance: {mind:.1f}")
    print(f"Outer radius from center: {max(math.hypot(x-233,y-233)+RP for x,y in hubs):.1f}")
