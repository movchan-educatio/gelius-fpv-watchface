"""Verify symmetric hub layout with RP=28 and steps moved to (330,330)."""
import math

RLIM = 174.0
RP = 28.0
GAP = 2.0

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
    ("steps", "rrect", 330, 330, 58, 12, 8),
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

hubs = {"TL": (180, 180), "TR": (286, 180), "BL": (180, 286), "BR": (286, 286)}
for name, (hx, hy) in hubs.items():
    mind = 1e9; worst = ""
    for wname, d in obs_dist(hx, hy):
        if d < mind:
            mind = d; worst = wname
    status = "OK" if mind >= RP + GAP else "FAIL"
    print(f"{name} ({hx},{hy}): min_clear={mind:.1f} vs {worst} -> {status}")
    print(f"   dist_from_center={math.hypot(hx-233,hy-233):.1f} outer_edge={math.hypot(hx-233,hy-233)+RP:.1f} bezel_limit={RLIM}")

print(f"\nHub separations:")
names = list(hubs.keys())
for i in range(4):
    for j in range(i+1, 4):
        p1 = hubs[names[i]]; p2 = hubs[names[j]]
        print(f"  {names[i]}-{names[j]}: {math.hypot(p1[0]-p2[0],p1[1]-p2[1]):.0f} (need > {2*RP:.0f})")
