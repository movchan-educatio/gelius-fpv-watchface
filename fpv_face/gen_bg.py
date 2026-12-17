"""Generate 466x466 background for custom FPV watchface (ex00712 replacement).
REDESIGN (0.8 widgets + shrunk/tucked drone):
  - All HUD widget art scaled 0.8 about each widget center.
  - Widgets repositioned to free the four diagonal zones for propellers.
  - Drone body/arms shrunk ~0.65 about center; hubs tucked closer to center:
    TL(200,200) TR(266,200) BL(200,266) BR(266,266); prop disc radius ~28.
  - Static analog colon dots baked into bg at scaled clock gap (~338.5, 235).
  - time_dot becomes a true center hub cap (no colon dots in it).
"""
import os, sys, math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "fpv_face", "assets")
os.makedirs(OUT, exist_ok=True)

BASE = os.path.join(ROOT, "e449aafc-d9c6-4c88-8ca1-572f9c07d9a0.jpg")
FONT_COND = r"C:\Windows\Fonts\ARIALNB.TTF"
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
FONT_SEMI = r"C:\Windows\Fonts\bahnschrift.ttf"

# Drone hub positions in 466 space (tucked toward center, cleared of widgets)
HUBS = [(200.0, 200.0), (266.0, 200.0), (200.0, 266.0), (266.0, 266.0)]
# Arm angles measured from up-clockwise for arm wedge masking in base_clean
ARM_ANGLES = [45.0, 315.0, 135.0, 225.0]  # TL, TR, BL, BR (from-up CW)

def clean_base():
    im = cv2.imdecode(np.fromfile(BASE, dtype=np.uint8), cv2.IMREAD_COLOR)  # BGR 1280x1280
    H, W = im.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    mask = np.zeros((H, W), np.uint8)
    # Remove propeller blades around each hub: annulus 27..185, exclude arm wedge +-21 deg
    for (cx, cy), arm in zip(HUBS, ARM_ANGLES):
        cx1280 = cx * 1280 / 466
        cy1280 = cy * 1280 / 466
        dx = xx - cx1280; dy = yy - cy1280
        r = np.hypot(dx, dy)
        ang = np.degrees(np.arctan2(dy, dx))
        darm = (ang - arm + 180.0) % 360.0 - 180.0
        blade = (r > 26.0) & (r < 188.0) & (np.abs(darm) > 21.0)
        mask[blade] = 255
    # Erase original HUD brackets (1280 coords = 466 * 2.74678)
    def rect(x0, y0, x1, y1):
        mask[int(y0 * 2.74678):int(y1 * 2.74678), int(x0 * 2.74678):int(x1 * 2.74678)] = 255
    rect(128, 80, 210, 148)     # top-left bracket
    rect(268, 80, 340, 148)     # top-right bracket
    rect(50, 160, 99, 314)      # left outer bracket
    rect(100, 168, 130, 304)    # left tick scale
    rect(100, 222, 207, 244)    # left HUD horizontal line
    rect(338, 160, 412, 314)    # right outer bracket + tick scale
    rect(260, 222, 340, 244)    # right HUD line stub
    rect(162, 332, 338, 408)    # bottom bracket
    out = im.copy()
    out[mask > 0] = (1, 1, 1)
    # ---- shrink drone body/arms ~0.6 about center so arms tuck toward center ----
    cx1280, cy1280 = W // 2, H // 2  # 640, 640
    crop = 420  # half-size of crop around center
    x0, y0 = cx1280 - crop, cy1280 - crop
    x1, y1 = cx1280 + crop, cy1280 + crop
    region = out[y0:y1, x0:x1].copy()
    # scale region about its center
    sc = 0.60
    new_h, new_w = int(region.shape[0] * sc), int(region.shape[1] * sc)
    rs = cv2.resize(region, (new_w, new_h), interpolation=cv2.INTER_AREA)
    shrunk = np.zeros_like(region)
    oy = (region.shape[0] - new_h) // 2
    ox = (region.shape[1] - new_w) // 2
    shrunk[oy:oy + new_h, ox:ox + new_w] = rs
    out[y0:y1, x0:x1] = shrunk
    out = cv2.cvtColor(out, cv2.COLOR_BGR2RGB)
    Image.fromarray(out).save(os.path.join(ROOT, "fpv_face", "base_clean_1280.png"))
    return Image.fromarray(out)

S = 4  # supersample for vector HUD drawing at 466 scale

def font(path, size):
    return ImageFont.truetype(path, int(round(size * S)))

def text_center(draw, xy, s, fnt, fill, anchor="mm"):
    draw.text((xy[0] * S, xy[1] * S), s, font=fnt, fill=fill, anchor=anchor)

def rounded(draw, box, radius, fill=None, outline=None, width=1):
    b = [int(round(v * S)) for v in box]
    draw.rounded_rectangle(b, radius=int(round(radius * S)), fill=fill, outline=outline,
                           width=max(1, int(round(width * S))))

def circle(draw, center, r, fill=None, outline=None, width=1):
    cx, cy = center
    b = [int(round((cx - r) * S)), int(round((cy - r) * S)),
         int(round((cx + r) * S)), int(round((cy + r) * S))]
    draw.ellipse(b, fill=fill, outline=outline, width=max(1, int(round(width * S))))

def arc_segment(draw, center, r, a0, a1, color, width):
    cx, cy = center
    b = [int(round((cx - r) * S)), int(round((cy - r) * S)),
         int(round((cx + r) * S)), int(round((cy + r) * S))]
    draw.arc(b, start=a0 - 90, end=a1 - 90, fill=color, width=int(round(width * S)))

def polar(c, r, theta_deg):
    """theta measured from up, clockwise."""
    t = math.radians(theta_deg)
    return (c[0] + r * math.sin(t), c[1] - r * math.cos(t))

def make_bg(clean):
    big = clean.resize((466 * S, 466 * S), Image.LANCZOS).convert("RGBA")
    ov = Image.new("RGBA", big.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    WHITE = (216, 222, 230, 235)
    GREY = (150, 160, 174, 225)
    PANEL = (9, 11, 15, 236)
    PANEL2 = (12, 15, 20, 228)
    BORDER = (130, 140, 154, 225)
    BORDER2 = (58, 65, 78, 210)
    AMBER = (226, 162, 92, 240)

    # ---- date dial plate (center 116,238 r=50; shrunk 0.75 from 67) ----
    circle(d, (116, 238), 50, fill=PANEL)
    circle(d, (116, 238), 50, outline=(94, 102, 116, 230), width=1.8)
    circle(d, (116, 238), 46.5, outline=(42, 47, 57, 230), width=2.2)
    for ang in (-135, -45, 45, 135):
        p0 = polar((116, 238), 48.2, ang - 3.5)
        p1 = polar((116, 238), 48.2, ang + 3.5)
        d.line([p0[0] * S, p0[1] * S, p1[0] * S, p1[1] * S], fill=AMBER, width=int(1.3 * S))

    # ---- digital time panel (shrunk 0.8, center 339,235; w88 x h40) ----
    rounded(d, (317, 215, 361, 255), 8, fill=PANEL, outline=BORDER, width=1.8)
    rounded(d, (321, 219, 357, 251), 5, fill=None, outline=BORDER2, width=1.0)
    for (x0, x1) in ((324, 333), (356, 365)):
        d.line([x0 * S, 215 * S, x1 * S, 215 * S], fill=AMBER, width=int(2.0 * S))
        d.line([x0 * S, 255 * S, x1 * S, 255 * S], fill=AMBER, width=int(2.0 * S))
    for y in (230, 244):
        d.line([319 * S, y * S, 323 * S, y * S], fill=WHITE, width=int(1.2 * S))
        d.line([358 * S, y * S, 362 * S, y * S], fill=WHITE, width=int(1.2 * S))
    # STATIC analog colon dots baked into bg at scaled clock gap (~338.5, 235)
    circle(d, (338.5, 235), 3.0, fill=WHITE)
    circle(d, (338.5, 235), 2.2, outline=(94, 102, 116, 230), width=1.0)

    # ---- battery gauge dial (center 169.5, 99.5; unchanged) ----
    bc = (169.5, 99.5)
    circle(d, bc, 27.5, fill=PANEL, outline=BORDER, width=1.8)
    circle(d, bc, 24.5, outline=BORDER2, width=1.0)
    for k in range(6):
        a0 = -120 + k * 40 + 2.5
        a1 = -120 + (k + 1) * 40 - 2.5
        col = (72, 62, 48, 235) if k < 2 else (52, 58, 68, 235)
        arc_segment(d, bc, 21.0, a0, a1, col, 3.6)
    for k in range(6):
        ang = -120 + (k + 0.5) * 40
        p0 = polar(bc, 15.5, ang); p1 = polar(bc, 19.0, ang)
        d.line([p0[0] * S, p0[1] * S, p1[0] * S, p1[1] * S], fill=(210, 215, 224, 230), width=int(1.0 * S))
    for ang in (-120, 120):
        p0 = polar(bc, 14.5, ang); p1 = polar(bc, 21.5, ang)
        d.line([p0[0] * S, p0[1] * S, p1[0] * S, p1[1] * S], fill=AMBER, width=int(1.6 * S))
    circle(d, bc, 8.0, fill=(16, 19, 24, 245), outline=(78, 86, 98, 230), width=1.2)
    text_center(d, (169.5, 135.5), "BATT", font(FONT_COND, 8.0), (158, 168, 182, 235))
    text_center(d, (211.0, 82.5), "4S", font(FONT_COND, 9.0), AMBER)

    # ---- HR gauge panel (shrunk 0.8 about (288,103.5); w96 x h47) ----
    rounded(d, (240, 80, 336, 127), 10, fill=PANEL, outline=BORDER, width=1.6)
    rounded(d, (243, 83, 333, 124), 7, fill=None, outline=BORDER2, width=1.0)
    text_center(d, (288, 120.5), "BPM", font(FONT_COND, 8.0), (160, 170, 184, 235))
    # ECG pulse line under BPM
    pts = [(256, 130), (268, 130), (273, 127), (277, 133), (282, 120), (287, 134), (291, 128), (295, 130), (320, 130)]
    d.line([(x * S, y * S) for x, y in pts], fill=(226, 162, 92, 190), width=int(1.0 * S), joint="curve")

    # ---- steps panel (shrunk 0.8; w100 x h20; placed above pills, clears props) ----
    rounded(d, (270, 285, 370, 305), 10, fill=PANEL2, outline=(66, 74, 88, 215), width=1.2)
    d.ellipse([279 * S, 289 * S, 285 * S, 300 * S], fill=AMBER)
    d.ellipse([285 * S, 295 * S, 291 * S, 304 * S], fill=AMBER)
    d.ellipse([281 * S, 299 * S, 285 * S, 302 * S], fill=AMBER)
    text_center(d, (320.0, 295.0), "STEPS", font(FONT_COND, 8.0), (164, 174, 188, 240), anchor="rm")

    # ---- bottom pills (unchanged, 0.8-scale labels) ----
    rounded(d, (114, 336, 198, 375), 19, fill=PANEL, outline=BORDER, width=1.8)
    rounded(d, (235, 336, 345, 375), 19, fill=PANEL, outline=BORDER, width=1.8)
    for (x, y0, y1) in ((122, 349, 362), (190, 349, 362), (243, 349, 362), (337, 349, 362)):
        d.line([x * S, y0 * S, x * S, y1 * S], fill=AMBER, width=int(1.6 * S))

    # ---- bezel degree labels ----
    f_deg = font(FONT_COND, 10.0)
    deg_col = (198, 204, 214, 230)
    text_center(d, (233, 15.0), "360°", f_deg, deg_col)
    text_center(d, (233, 451.0), "180°", f_deg, deg_col)
    def rotated_text(txt, angle):
        tmp = Image.new("RGBA", (140 * S, 40 * S), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        td.text((70 * S, 20 * S), txt, font=f_deg, fill=deg_col, anchor="mm")
        tmp = tmp.rotate(angle, expand=False, resample=Image.BICUBIC)
        return tmp
    for txt, ang, cx, cy in (("270°", 90, 15.5, 233), ("090°", -90, 450.5, 233)):
        r = rotated_text(txt, ang)
        ov.alpha_composite(r, (int(cx * S - 70 * S), int(cy * S - 20 * S)))

    out_big = Image.alpha_composite(big, ov).convert("RGB")
    out = out_big.resize((466, 466), Image.LANCZOS)
    return out

if __name__ == "__main__":
    clean = clean_base()
    bg = make_bg(clean)
    bg.save(os.path.join(OUT, "bg.png"))
    print("saved bg", bg.size)
