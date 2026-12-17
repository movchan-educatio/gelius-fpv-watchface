"""Composite a preview of the custom FPV face at a given time (for visual QA only)."""
import os, sys, math
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "fpv_face", "assets", "png")

def L(name):
    return Image.open(os.path.join(A, name + ".png")).convert("RGBA")

def paste(base, im, x, y):
    base.alpha_composite(im, (int(round(x)), int(round(y))))

def rotate_hand(hand, angle_deg, pivot_xy, center=(233, 233), ss=3):
    """Rotate hand clockwise by angle_deg around its pivot, return full-canvas RGBA."""
    W, H = 466, 466
    w, h = hand.size
    big = hand.resize((w * ss, h * ss), Image.LANCZOS)
    px, py = pivot_xy[0] * ss, pivot_xy[1] * ss
    S = 700 * ss
    c = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    c.alpha_composite(big, (int(round(S / 2 - px)), int(round(S / 2 - py))))
    c = c.rotate(-angle_deg, resample=Image.BICUBIC, center=(S / 2, S / 2))
    c = c.resize((700, 700), Image.LANCZOS)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(c, (int(round(center[0] - 350)), int(round(center[1] - 350))))
    return out

def render(hour=12, minute=45, second=30, ms=0, day=5, date="17", steps="16358",
           battery=4, hr=3, weather=5, temp="28", year="2022", show_props=True, prop_deg=0.0):
    bg = Image.open(os.path.join(ROOT, "fpv_face", "assets", "bg.png")).convert("RGBA")
    base = bg.copy()
    # props (above bg, below everything else) - hubs cleared of widgets
    if show_props:
        p = L("prop")
        hubs = [(200, 200), (266, 200), (200, 266), (266, 266)]
        for i, (cx, cy) in enumerate(hubs):
            ang = prop_deg if i in (0, 3) else -prop_deg
            rot = p.rotate(-ang, resample=Image.BICUBIC)
            paste(base, rot, cx - 64, cy - 64)
    # date digits (15x25) at (113,224),(130,224)
    paste(base, L(f"num15x25_{date[0]}"), 113, 224)
    paste(base, L(f"num15x25_{date[1]}"), 130, 224)
    # weekday ring centered at dial (116,238): ring asset 130x130 center (64.5,64.5)
    paste(base, L(f"week_a_{day}"), 51.5, 173.5)
    # weekday label at (198,387)
    paste(base, L(f"week_0{day}"), 198, 387)
    # battery needle (63x63 center 31.5) at dial center (169.5,99.5)
    paste(base, L(f"battery_{battery}"), 138, 68)
    # HR gauge (111x50) at (232,78)
    paste(base, L(f"hr_{hr}"), 232, 78)
    # digital time digits (scaled 0.8): xs patched [294,313,346,364], y=218
    sx = f"{hour:02d}{minute:02d}"
    xs = [294, 313, 346, 364]
    for ch, x in zip(sx, xs):
        paste(base, L(f"num19x33_{ch}"), x, 218)
    # steps digits right-aligned in steps panel (270,285)-(370,305)
    n = len(steps)
    for i, ch in enumerate(steps):
        x = 370 - 14 * (n - i) + 1  # right align, digit 12 wide, cell 14
        paste(base, L(f"num12x20_{ch}"), x, 290)
    # year at (129,345)
    for i, ch in enumerate(year):
        paste(base, L(f"num12x20_{ch}"), 129 + 14 * i, 345)
    # temperature at (335,345) area (steps panel area) - digits then degree
    # place temp digits left of weather icon in bottom area
    tx = 240
    for i, ch in enumerate(temp):
        paste(base, L(f"num12x20_{ch}"), tx + 14 * i, 345)
    deg = L("num12x20_b")
    paste(base, deg, tx + 14 * len(temp) - 10 + 2, 345)
    # weather icon at (335,335) panel left area -> place at (315,330)
    wmap = {0: "ic_weather_0_cloudy", 1: "ic_weather_1_fog", 2: "ic_weather_2_overcast",
            3: "ic_weather_3_rain", 4: "ic_weather_4_snow", 5: "ic_weather_5_sunny",
            6: "ic_weather_6_dust", 7: "ic_weather_7_haze", 8: "ic_weather_8_noweather"}
    paste(base, L(wmap[weather]), 315, 330)
    # analog hands
    sec_angle = 6.0 * second + 0.6 * ms
    min_angle = 6.0 * minute + 0.1 * second
    hour_angle = 30.0 * hour + 0.5 * minute
    hour_im = L("time_hour"); min_im = L("time_min"); sec_im = L("time_sce")
    hov = rotate_hand(hour_im, hour_angle, (12.5, 99))
    mov = rotate_hand(min_im, min_angle, (12.5, 155))
    sov = rotate_hand(sec_im, sec_angle, (4.5, 206))
    base.alpha_composite(hov); base.alpha_composite(mov); base.alpha_composite(sov)
    return base.convert("RGB")

if __name__ == "__main__":
    out = render(12, 45, 30, 0, 5, "17")
    out.save(os.path.join(ROOT, "fpv_face", "prev", "composite.png"))
    sheet = Image.new("RGB", (466 * 2 + 12, 466 * 2 + 12), (30, 30, 30))
    for i, (hh, mm, ss, pd) in enumerate([(10, 9, 36, 0), (12, 45, 18, 35), (3, 27, 52, 70), (7, 51, 12, 110)]):
        im = render(hh, mm, ss, 250, 5, "17", "16358", 4, 3, 5, "28", "2022", True, pd)
        sheet.paste(im, ((i % 2) * 472, (i // 2) * 472))
    sheet.save(os.path.join(ROOT, "fpv_face", "prev", "composite_4.png"))
    print("previews saved")
