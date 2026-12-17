"""Search for 4-prop hub positions clearing all 0.8-shrunk widgets.
Widgets can be repositioned via .so patches; we search over both hub positions
and a few candidate widget anchor positions."""
import numpy as np, math, json

RLIM = 174.0          # inner bezel limit for prop disc outer edge
RP = 39.5             # prop disc radius (blade tip ~39.65)
GAP = 3.0             # min gap between prop disc edge and widget

def rrect_dist(px, py, cx, cy, hw, hh, r):
    qx = max(abs(px - cx) - (hw - r), 0)
    qy = max(abs(py - cy) - (hh - r), 0)
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r

# Candidate widget positions (0.8 scaled). We'll try moving some to free corners.
WIDGET_SETS = {
    "keep_stock": [
        ("date", "circle", 128, 237, 53.6),
        ("battery", "circle", 169.5, 99.5, 22),
        ("hrpanel", "rrect", 288, 103.5, 48, 23.6, 9.6),
        ("hrnum", "rrect", 288, 139, 20, 11, 2),
        ("clock", "rrect", 337.5, 235, 49.2, 23.2, 8),
        ("steps", "rrect", 282, 305.5, 62.4, 12.4, 8),
        ("leftpill", "rrect", 156, 355.5, 33.6, 15.6, 15.2),
        ("rightpill", "rrect", 290, 355.5, 44, 15.6, 15.2),
        ("weeklabel", "rect", 233.5, 399.5, 28.4, 10, 0),
        ("battlabel", "rrect", 169.5, 128.3, 9, 4, 1),
        ("4S", "rrect", 202.7, 85.9, 6.5, 4, 1),
    ],
    "move_date_left": [
        ("date", "circle", 100, 237, 48),      # moved left + shrunk
        ("battery", "circle", 169.5, 99.5, 22),
        ("hrpanel", "rrect", 288, 103.5, 48, 23.6, 9.6),
        ("hrnum", "rrect", 288, 139, 20, 11, 2),
        ("clock", "rrect", 337.5, 235, 49.2, 23.2, 8),
        ("steps", "rrect", 282, 305.5, 62.4, 12.4, 8),
        ("leftpill", "rrect", 156, 355.5, 33.6, 15.6, 15.2),
        ("rightpill", "rrect", 290, 355.5, 44, 15.6, 15.2),
        ("weeklabel", "rect", 233.5, 399.5, 28.4, 10, 0),
        ("battlabel", "rrect", 169.5, 128.3, 9, 4, 1),
        ("4S", "rrect", 202.7, 85.9, 6.5, 4, 1),
    ],
    "move_battery_up": [
        ("date", "circle", 128, 237, 53.6),
        ("battery", "circle", 130, 70, 20),    # moved to top-left corner
        ("hrpanel", "rrect", 288, 103.5, 48, 23.6, 9.6),
        ("hrnum", "rrect", 288, 139, 20, 11, 2),
        ("clock", "rrect", 337.5, 235, 49.2, 23.2, 8),
        ("steps", "rrect", 282, 305.5, 62.4, 12.4, 8),
        ("leftpill", "rrect", 156, 355.5, 33.6, 15.6, 15.2),
        ("rightpill", "rrect", 290, 355.5, 44, 15.6, 15.2),
        ("weeklabel", "rect", 233.5, 399.5, 28.4, 10, 0),
        ("battlabel", "rrect", 130, 100, 8, 3, 1),
        ("4S", "rrect", 160, 55, 6, 3, 1),
    ],
    "move_date_and_battery": [
        ("date", "circle", 96, 238, 47),       # left edge, shrunk
        ("battery", "circle", 128, 68, 19),    # top-left corner
        ("hrpanel", "rrect", 288, 103.5, 48, 23.6, 9.6),
        ("hrnum", "rrect", 288, 139, 20, 11, 2),
        ("clock", "rrect", 337.5, 235, 49.2, 23.2, 8),
        ("steps", "rrect", 282, 305.5, 62.4, 12.4, 8),
        ("leftpill", "rrect", 156, 355.5, 33.6, 15.6, 15.2),
        ("rightpill", "rrect", 290, 355.5, 44, 15.6, 15.2),
        ("weeklabel", "rect", 233.5, 399.5, 28.4, 10, 0),
        ("battlabel", "rrect", 128, 97, 7, 3, 1),
        ("4S", "rrect", 156, 53, 5, 3, 1),
    ],
}

def obs_dist(px, py, widgets):
    out = []
    for w in widgets:
        name = w[0]; typ = w[1]
        if typ == "circle":
            _, _, cx, cy, r = w
            out.append((name, math.hypot(px - cx, py - cy) - r))
        else:
            _, _, cx, cy, hw, hh, r = w
            out.append((name, rrect_dist(px, py, cx, cy, hw, hh, r)))
    out.append(("bezel", RLIM - math.hypot(px - 233, py - 233)))
    return out

def hub_clear(hx, hy, widgets):
    hubs = [(233 - hx, 233 - hy), (233 + hx, 233 - hy),
            (233 - hx, 233 + hy), (233 + hx, 233 + hy)]
    mind = 1e9; worst = ""
    for hx_, hy_ in hubs:
        # hub must be inside bezel
        if math.hypot(hx_ - 233, hy_ - 233) > RLIM - RP - 1:
            return None, ""
        for name, d in obs_dist(hx_, hy_, widgets):
            if d < RP + GAP:
                return None, f"{name}:{d:.1f}"
            mind = min(mind, d)
            worst = name if d == mind else worst
    return mind, worst

results = []
for wset_name, widgets in WIDGET_SETS.items():
    best = None
    for hx in np.arange(20, 60, 1):
        for hy in np.arange(18, 60, 1):
            mind, worst = hub_clear(hx, hy, widgets)
            if mind is not None and (best is None or mind > best[0]):
                best = (mind, round(hx, 1), round(hy, 1), worst)
    results.append((wset_name, best))
    print(f"{wset_name}: best={best}")

# Save best overall
best_overall = max(results, key=lambda x: x[1][0] if x[1] else -1)
print("\nBEST OVERALL:", best_overall)
if best_overall[1]:
    wset_name, (mind, hx, hy, worst) = best_overall
    hubs = [(233 - hx, 233 - hy), (233 + hx, 233 - hy),
            (233 - hx, 233 + hy), (233 + hx, 233 + hy)]
    print(f"  widget_set={wset_name} RP={RP} GAP={GAP}")
    print(f"  mind={mind} worst={worst} hx={hx} hy={hy}")
    print(f"  hubs (TL,TR,BL,BR) = {[(round(a,1),round(b,1)) for a,b in hubs]}")
    print(f"  prop disc radius = {RP}, outer edge radius from center ~ {math.hypot(hx,hy)+RP:.1f}")
