"""Verify symmetric hub layout clears all widgets."""
import math

RLIM = 174.0
RP = 28.0
GAP = 2.0

def rrect_dist(px, py, cx, cy, hw, hh, r):
    qx = max(abs(px - cx) - (hw - r), 0)
    qy = max(abs(py - cy) - (hh - r), 0)
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r

WIDGETS = [
    ("date", "circle", 116, 238, 50),
    ("battery", "circle", 169.5, 99.5, 22),
    ("hrpanel", "rrect", 288, 103.5, 48, 23.6, 9.6),
    ("hrnum", "rrect", 288, 139, 20, 11, 2),
    ("clock", "rrect", 339, 235, 44, 20, 8),
    ("steps", "rrect", 335, 335, 50, 10, 8),
    ("leftpill", "rrect", 156, 355.5, 33.6, 15.6, 15.2),
    ("rightpill", "rrect", 290, 355.5, 44, 15.6, 15.2),
    ("weeklabel", "rect", 233.5, 399.5, 28.4, 10, 0),
    ("battlabel", "rrect", 169.5, 128.3, 9, 4, 1),
    ("4S", "rrect", 202.7, 85.9, 6.5, 4, 1),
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

hubs = {"TL": (200, 200), "TR": (266, 200), "BL": (200, 266), "BR": (266, 266)}
all_ok = True
for name, (hx, hy) in hubs.items():
    mind = 1e9; worst = ""
    for wname, d in obs_dist(hx, hy):
        if d < mind:
            mind = d; worst = wname
    ok = mind >= RP + GAP
    if not ok: all_ok = False
    print(f"{name} ({hx},{hy}): min_clear={mind:.1f} vs {worst} need>={RP+GAP} -> {'OK' if ok else 'FAIL'}")
    print(f"   from_center={math.hypot(hx-233,hy-233):.1f} outer_edge={math.hypot(hx-233,hy-233)+RP:.1f} bezel={RLIM}")

print(f"\nHub separations (need > {2*RP}):")
names = list(hubs.keys())
for i in range(4):
    for j in range(i+1, 4):
        p1 = hubs[names[i]]; p2 = hubs[names[j]]
        d = math.hypot(p1[0]-p2[0], p1[1]-p2[1])
        print(f"  {names[i]}-{names[j]}: {d:.0f} -> {'OK' if d > 2*RP else 'FAIL'}")

print(f"\nAll widgets clear: {all_ok}")
