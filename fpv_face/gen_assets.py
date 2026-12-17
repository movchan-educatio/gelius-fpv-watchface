"""Generate all watchface image assets (PNG) for the custom FPV face."""
import os, math, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "fpv_face", "assets")
PNG = os.path.join(OUT, "png")
os.makedirs(PNG, exist_ok=True)

FONT_COND = r"C:\Windows\Fonts\ARIALNB.TTF"
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"

SS = 4
WHITE = (243, 244, 246, 255)
OFFWHITE = (232, 234, 238, 255)
GREY = (150, 160, 174, 255)
AMBER = (232, 166, 94, 255)
RED = (238, 64, 50, 255)

def premul_resize(img, size):
    arr = np.asarray(img.convert("RGBA")).astype(np.float32) / 255.0
    a = arr[..., 3:4]
    pm = arr.copy(); pm[..., :3] *= a
    pim = Image.fromarray(np.clip(pm * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGBA")
    rs = pim.resize(size, Image.LANCZOS)
    r = np.asarray(rs).astype(np.float32) / 255.0
    a2 = r[..., 3:4]
    rgb = np.where(a2 > 1e-4, r[..., :3] / np.maximum(a2, 1e-4), 0.0)
    out = np.concatenate([np.clip(rgb, 0, 1), np.clip(a2, 0, 1)], axis=2)
    return Image.fromarray((out * 255.0 + 0.5).astype(np.uint8), "RGBA")

def canvas(w, h, ss=SS):
    return Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))

def down(img, w, h):
    return premul_resize(img, (w, h))

def P(x, y, ss=SS):
    return (x * ss, y * ss)

def poly(d, pts, fill=None, outline=None, width=1.0, ss=SS):
    p = [(x * ss, y * ss) for x, y in pts]
    if fill is not None:
        d.polygon(p, fill=fill)
    if outline is not None:
        d.line(p + [p[0]], fill=outline, width=max(1, int(round(width * ss))), joint="curve")

def ell(d, cx, cy, r, fill=None, outline=None, width=1.0, ss=SS):
    d.ellipse([(cx - r) * ss, (cy - r) * ss, (cx + r) * ss, (cy + r) * ss], fill=fill, outline=outline,
              width=max(1, int(round(width * ss))))

def arc(d, cx, cy, r, a0, a1, fill, width, ss=SS):
    d.arc([(cx - r) * ss, (cy - r) * ss, (cx + r) * ss, (cy + r) * ss], start=a0, end=a1, fill=fill,
          width=max(1, int(round(width * ss))))

def rrect(d, box, rad, fill=None, outline=None, width=1.0, ss=SS):
    b = [v * ss for v in box]
    d.rounded_rectangle(b, radius=int(round(rad * ss)), fill=fill, outline=outline,
                        width=max(1, int(round(width * ss))))

def save(img, name):
    img.save(os.path.join(PNG, name + ".png"))
    return img

# ----------------------------------------------------------------------------
# Text digits / labels
# ----------------------------------------------------------------------------
def fitted_text(text, w, h, target_h, max_w, fill, font_path=FONT_COND, ss=8):
    """Render text centered in w x h, ink height ~= target_h, width squeezed to max_w."""
    # find font size giving desired pixel ink height at supersample
    fs = 20
    for _ in range(3):
        f = ImageFont.truetype(font_path, fs)
        tmp = Image.new("L", (fs * len(text) + 40, fs * 3), 0)
        ImageDraw.Draw(tmp).text((20, 20), text, font=f, fill=255)
        bb = tmp.getbbox()
        gh = bb[3] - bb[1]
        if gh == 0: break
        fs = max(4, int(round(fs * (target_h * ss) / gh)))
    f = ImageFont.truetype(font_path, fs)
    tmp = Image.new("L", (fs * len(text) + 80, fs * 3), 0)
    ImageDraw.Draw(tmp).text((40, 40), text, font=f, fill=255)
    bb = tmp.getbbox()
    g = tmp.crop(bb)
    # resize to exact target height, squeeze width if needed
    th = int(round(target_h * ss))
    tw = int(round(g.width * th / g.height))
    if tw > max_w * ss:
        tw = int(round(max_w * ss))
    g = g.resize((tw, th), Image.LANCZOS)
    alpha = Image.new("L", (w * ss, h * ss), 0)
    ox = (w * ss - tw) // 2
    oy = (h * ss - th) // 2
    alpha.paste(g, (ox, oy))
    rgba = Image.new("RGBA", (w * ss, h * ss), fill[:3] + (0,))
    rgba.putalpha(alpha)
    return premul_resize(rgba, (w, h))

def gen_digits():
    # digital clock digits 19x33, scaled 0.8: target_h ~23.6, max_w ~13.8
    for n in range(10):
        save(fitted_text(str(n), 19, 33, 23.6, 13.8, WHITE), f"num19x33_{n}")
    # date digits 15x25, scaled 0.8: target_h ~18.0, max_w ~10.6
    for n in range(10):
        save(fitted_text(str(n), 15, 25, 18.0, 10.6, WHITE), f"num15x25_{n}")
    # small digits 12x20 (steps/year/temp), scaled 0.8: target_h ~14.8, max_w ~8.6
    for n in range(10):
        save(fitted_text(str(n), 12, 20, 14.8, 8.6, WHITE), f"num12x20_{n}")
    # minus
    im = canvas(12, 20, 8); d = ImageDraw.Draw(im)
    rrect(d, (1.0, 9.0, 11.0, 12.0), 1.4, fill=WHITE, ss=8)
    save(down(im, 12, 20), "num12x20_a")
    # degree ring (24x20, ring in top-left 10x10 like template)
    for nm, col in (("num12x20_b", WHITE), ("num12x20_c", (226, 230, 236, 255))):
        im = canvas(24, 20, 8); d = ImageDraw.Draw(im)
        ell(d, 5.4, 5.6, 3.9, fill=None, outline=col, width=2.0, ss=8)
        save(down(im, 24, 20), nm)
    # time_dot: single centered hub-cap dot/ring (NOT colon dots anymore)
    im = canvas(15, 15, 8); d = ImageDraw.Draw(im)
    ell(d, 7.5, 7.5, 6.5, fill=(16, 19, 24, 245), outline=(78, 86, 98, 230), width=1.2, ss=8)
    ell(d, 7.5, 7.5, 3.4, fill=(214, 219, 227, 255), outline=(64, 70, 80, 255), width=0.8, ss=8)
    ell(d, 7.5, 7.5, 1.4, fill=(36, 40, 48, 255), ss=8)
    save(down(im, 15, 15), "time_dot")
    # weekday labels, scaled 0.8: target_h ~14.4, max_w ~51.2
    names = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
    for i, nm in enumerate(names):
        save(fitted_text(nm, 71, 25, 14.4, 51.2, WHITE), f"week_0{i+1}")

# ----------------------------------------------------------------------------
# Analog hands (FMT5 raw later)
# ----------------------------------------------------------------------------
def metal_fill(d, pts, ss=SS):
    """Draw a metallic polygon with highlight/shadow halves."""
    poly(d, pts, fill=(188, 194, 202, 255), ss=ss)

def gen_hands():
    # ---------------- hour hand 25x120, pivot (12.5, 99) ----------------
    im = canvas(25, 120); d = ImageDraw.Draw(im)
    outline_col = (40, 44, 50, 255)
    # outer body
    body = [(12.5, 2.2), (15.8, 21.0), (17.4, 58.0), (18.0, 91.0), (16.6, 98.5), (15.8, 110.0), (15.0, 119.0),
            (10.0, 119.0), (9.2, 110.0), (8.4, 98.5), (7.0, 91.0), (7.6, 58.0), (9.2, 21.0)]
    poly(d, body, fill=(170, 176, 184, 255), outline=outline_col, width=1.1)
    # left highlight strip
    hl = [(12.5, 4.0), (10.2, 22.0), (8.8, 58.0), (8.2, 90.0), (9.6, 98.0), (9.6, 108.0), (10.6, 116.0),
          (12.0, 116.0), (12.0, 98.0), (11.0, 90.0), (11.4, 58.0), (12.3, 22.0)]
    poly(d, hl, fill=(236, 239, 242, 215))
    # right shadow strip
    sh = [(12.8, 4.0), (14.8, 22.0), (16.2, 58.0), (17.0, 90.0), (15.8, 99.0), (15.0, 109.0), (14.4, 117.0),
          (12.6, 117.0), (12.6, 99.0), (13.4, 90.0), (13.0, 58.0), (12.8, 22.0)]
    poly(d, sh, fill=(96, 103, 112, 150))
    # lume window
    rrect(d, (10.3, 16.5, 14.7, 61.0), 2.0, fill=(240, 238, 210, 255), outline=(40, 44, 50, 255), width=0.8)
    rrect(d, (11.4, 18.5, 12.5, 59.0), 0.6, fill=(252, 251, 236, 220))
    # skeleton hole
    poly(d, [(12.5, 67.0), (10.4, 86.5), (14.6, 86.5)], fill=(0, 0, 0, 0), outline=outline_col, width=0.8)
    # pivot boss
    ell(d, 12.5, 99.0, 5.3, fill=(188, 194, 202, 255), outline=outline_col, width=1.1)
    ell(d, 12.5, 99.0, 3.0, fill=(58, 63, 70, 255), outline=(120, 127, 138, 255), width=0.7)
    ell(d, 11.8, 98.2, 0.9, fill=(210, 214, 220, 220))
    save(down(im, 25, 120), "time_hour")

    # ---------------- minute hand 25x176, pivot (12.5, 155) ----------------
    im = canvas(25, 176); d = ImageDraw.Draw(im)
    body = [(12.5, 2.2), (15.6, 19.0), (17.8, 70.0), (18.2, 120.0), (17.5, 151.0), (16.5, 160.0), (15.2, 175.0),
            (9.8, 175.0), (8.5, 160.0), (7.5, 151.0), (6.8, 120.0), (7.2, 70.0), (9.4, 19.0)]
    poly(d, body, fill=(170, 176, 184, 255), outline=outline_col, width=1.1)
    hl = [(12.5, 4.0), (10.4, 20.0), (8.4, 70.0), (8.0, 120.0), (8.7, 150.0), (9.6, 159.0), (10.4, 172.0),
          (12.0, 172.0), (12.0, 156.0), (11.0, 150.0), (11.0, 120.0), (11.4, 70.0), (12.4, 20.0)]
    poly(d, hl, fill=(236, 239, 242, 215))
    sh = [(12.8, 4.0), (14.6, 20.0), (16.4, 70.0), (17.1, 120.0), (16.4, 151.0), (15.5, 160.0), (14.6, 173.0),
          (12.6, 173.0), (12.6, 156.0), (13.4, 150.0), (13.0, 120.0), (13.0, 70.0), (12.8, 20.0)]
    poly(d, sh, fill=(96, 103, 112, 150))
    rrect(d, (10.3, 14.5, 14.7, 108.0), 2.0, fill=(240, 238, 210, 255), outline=(40, 44, 50, 255), width=0.8)
    rrect(d, (11.4, 16.5, 12.5, 106.0), 0.6, fill=(252, 251, 236, 220))
    poly(d, [(12.5, 113.0), (10.5, 147.5), (14.5, 147.5)], fill=(0, 0, 0, 0), outline=outline_col, width=0.8)
    ell(d, 12.5, 155.0, 5.1, fill=(188, 194, 202, 255), outline=outline_col, width=1.1)
    ell(d, 12.5, 155.0, 2.9, fill=(58, 63, 70, 255), outline=(120, 127, 138, 255), width=0.7)
    ell(d, 11.8, 154.2, 0.9, fill=(210, 214, 220, 220))
    save(down(im, 25, 176), "time_min")

    # ---------------- second hand 9x258, pivot (4.5, 206) ----------------
    im = canvas(9, 258); d = ImageDraw.Draw(im)
    red = (236, 54, 42, 255); red_d = (132, 22, 18, 255); red_h = (255, 110, 92, 230)
    # main shaft + tail
    body = [(4.5, 1.6), (5.5, 36.0), (5.9, 110.0), (5.9, 200.0), (6.7, 211.0), (6.7, 250.0), (5.6, 257.0),
            (3.4, 257.0), (2.3, 250.0), (2.3, 211.0), (3.1, 200.0), (3.1, 110.0), (3.5, 36.0)]
    poly(d, body, fill=red, outline=red_d, width=0.6)
    # counterweight diamond
    poly(d, [(4.5, 224.0), (1.3, 241.0), (4.5, 253.0), (7.7, 241.0)], fill=(248, 66, 52, 255), outline=red_d, width=0.6)
    ell(d, 4.5, 241.0, 1.2, fill=(255, 150, 130, 180))
    # lume triangle near tip
    poly(d, [(4.5, 16.0), (1.4, 50.0), (7.6, 50.0)], fill=red, outline=red_d, width=0.6)
    poly(d, [(4.5, 25.0), (2.6, 46.0), (6.4, 46.0)], fill=(244, 240, 214, 255), outline=(150, 30, 24, 255), width=0.5)
    # highlight
    poly(d, [(4.0, 54.0), (4.0, 198.0), (4.4, 198.0), (4.4, 54.0)], fill=red_h)
    # pivot boss
    ell(d, 4.5, 206.0, 4.2, fill=(244, 68, 54, 255), outline=red_d, width=0.7)
    ell(d, 4.5, 206.0, 2.1, fill=(28, 30, 34, 255), outline=(200, 204, 210, 255), width=0.6)
    ell(d, 4.5, 206.0, 0.9, fill=(214, 218, 224, 255))
    save(down(im, 9, 258), "time_sce")

# ----------------------------------------------------------------------------
# Weekday rings 130x130
# ----------------------------------------------------------------------------
def gen_week_rings():
    W = H = 130; cx = cy = 64.5
    # angular positions measured from the reference template (image coords, deg, y down)
    # 1=SUN, 2=MON, 3=TUE, 4=WED, 5=THU, 6=FRI, 7=SAT
    pos = {1: 16.8, 2: 66.4, 3: 118.4, 4: 170.6, 5: 226.1, 6: 273.0, 7: 322.4}
    names = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
    R = 44.16   # 0.8 * 55.2
    ss = 8
    GREYLBL = (196, 199, 206, 255)
    REDLBL = (249, 44, 66, 255)

    def measure_word(word, fs):
        f = ImageFont.truetype(FONT_COND, fs)
        # render with small letter spacing
        tmp = Image.new("L", (fs * 8, fs * 2), 0)
        d = ImageDraw.Draw(tmp)
        x = fs
        sp = int(round(fs * 0.055))
        for ch in word:
            d.text((x, fs // 2), ch, font=f, fill=255)
            x += int(round(f.getlength(ch))) + sp
        bb = tmp.getbbox()
        return tmp.crop(bb)

    # find font size (supersampled) with cap height ~ 10.2 px * ss
    for cur in range(1, 8):
        im = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
        for idx, word in enumerate(names, start=1):
            col = REDLBL if idx == cur else GREYLBL
            g = measure_word(word, int(round(10.4 * ss)))
            rgba = Image.new("RGBA", g.size, col[:3] + (0,))
            rgba.putalpha(g)
            phi = math.radians(pos[idx])
            ang_cw = math.degrees(phi) + 90.0          # rotation clockwise in image coords
            rot = rgba.rotate(-ang_cw, resample=Image.BICUBIC, expand=True)
            px = (cx + R * math.cos(phi)) * ss
            py = (cy + R * math.sin(phi)) * ss
            im.alpha_composite(rot, (int(round(px - rot.width / 2)), int(round(py - rot.height / 2))))
        save(down(im, W, H), f"week_a_{cur}")

# ----------------------------------------------------------------------------
# Battery needles 63x63
# ----------------------------------------------------------------------------
def gen_battery():
    W = H = 63; cx = cy = 31.5
    for i in range(6):
        im = canvas(W, H); d = ImageDraw.Draw(im)
        th = math.radians(-100.0 + i * 40.0)   # from up, clockwise
        cs, sn = math.cos(th), math.sin(th)
        def rot(lx, ly):
            # local point (lx right, ly down, up = -y), rotate cw by th around center
            return (cx + lx * cs - ly * sn, cy + lx * sn + ly * cs)
        # bold arrowhead with notched base
        tip = rot(0, -27.2)
        shl = rot(-7.4, -7.8)
        notch = rot(0, -12.6)
        shr = rot(7.4, -7.8)
        # soft shadow
        sh_off = [(x + 0.7, y + 1.0) for x, y in (tip, shl, notch, shr)]
        poly(d, sh_off, fill=(0, 0, 0, 110), ss=SS)
        poly(d, [tip, shl, notch, shr], fill=(244, 70, 54, 255), outline=(118, 22, 18, 255), width=0.8)
        # lit left facet / shaded right facet for bevel
        ctr_r = rot(0.8, -15.0)
        poly(d, [tip, shl, notch, ctr_r], fill=(255, 108, 86, 205))
        poly(d, [tip, ctr_r, notch, shr], fill=(196, 32, 28, 120))
        # bright ridge highlight
        h0 = rot(0, -25.4); h1 = rot(0, -13.2)
        d.line([h0[0]*SS, h0[1]*SS, h1[0]*SS, h1[1]*SS], fill=(255, 204, 184, 170), width=int(0.9*SS))
        # center pivot hub
        ell(d, cx, cy, 4.7, fill=(28, 32, 38, 255), outline=(128, 136, 150, 255), width=0.85)
        ell(d, cx, cy, 2.4, fill=(210, 215, 224, 255), outline=(60, 66, 76, 255), width=0.6)
        ell(d, cx, cy, 1.1, fill=(38, 42, 50, 255))
        arc(d, cx, cy, 3.5, 195, 290, (246, 248, 252, 220), 0.55)
        save(down(im, W, H), f"battery_{i}")

# ----------------------------------------------------------------------------
# Heart-rate arc gauges 111x50
# ----------------------------------------------------------------------------
def gen_hr():
    W, H = 111, 50
    cx, cy = 55.5, 45.5
    for i in range(6):
        im = canvas(W, H); d = ImageDraw.Draw(im)
        lit = i + 1
        for k in range(6):
            a0 = -84.0 + k * 28.0 + 1.8
            a1 = -84.0 + (k + 1) * 28.0 - 1.8
            if k < lit:
                t = k / 5.0
                col = (int(26 + 30 * t), int(120 + 108 * t), int(238 + 16 * t), 255)
                # brighter toward inner edge? solid fine
                arc(d, cx, cy, 29.2, a0 - 90, a1 - 90, col, 10.8)
                arc(d, cx, cy, 33.4, a0 - 88, a1 - 92, (190, 240, 255, 130), 1.0)
            else:
                arc(d, cx, cy, 29.2, a0 - 90, a1 - 90, (44, 52, 64, 245), 10.8)
                arc(d, cx, cy, 33.4, a0 - 88, a1 - 92, (86, 96, 112, 180), 0.8)
        # small end caps / base arc
        arc(d, cx, cy, 23.4, -90, 90, (30, 35, 44, 235), 1.6)
        # heart at center (scaled 0.8)
        hy = 26.4
        ell(d, cx - 2.4, hy - 1.4, 2.7, fill=(232, 238, 246, 255))
        ell(d, cx + 2.4, hy - 1.4, 2.7, fill=(232, 238, 246, 255))
        poly(d, [(cx - 5.0, hy - 0.1), (cx + 5.0, hy - 0.1), (cx, hy + 6.6)], fill=(232, 238, 246, 255))
        save(down(im, W, H), f"hr_{i}")

# ----------------------------------------------------------------------------
# Weather icons 20x20
# ----------------------------------------------------------------------------
def cloud_layer(ss=8, cx=10.0, cy=10.0, s=1.0, inset=0.0, color=(228, 234, 242, 255)):
    """Return RGBA canvas 20x20 with cloud silhouette (inset shrinks it for hollow)."""
    im = Image.new("RGBA", (20 * ss, 20 * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    def e(x, y, r, col):
        d.ellipse([(x - r) * ss, (y - r) * ss, (x + r) * ss, (y + r) * ss], fill=col)
    def rr(x0, y0, x1, y1, rad, col):
        d.rounded_rectangle([x0 * ss, y0 * ss, x1 * ss, y1 * ss], radius=max(1, int(rad * ss)), fill=col)
    # cloud silhouette outer
    e(cx - 2.7 * s, cy + 1.0 * s, 3.4 * s - inset, color)
    e(cx - 0.4 * s, cy - 1.9 * s, 4.0 * s - inset, color)
    e(cx + 3.2 * s, cy - 0.5 * s, 3.1 * s - inset, color)
    rr(cx - 6.0 * s + inset, cy + 0.4 * s - inset * 0.2, cx + 6.1 * s - inset, cy + 3.8 * s - inset, 1.8 * s, color)
    return im

def make_cloud_icon(ss=8, cx=10.0, cy=10.0, s=1.0, thick=1.25):
    outer = cloud_layer(ss, cx, cy, s, 0.0, (228, 234, 242, 255))
    inner = cloud_layer(ss, cx, cy + 0.15 * s, s, thick, (0, 0, 0, 0))
    # erase inner from outer (only where inner alpha > 0, respecting antialias)
    oa = np.asarray(outer).astype(np.float32)
    ia = np.asarray(inner)[..., 3:4].astype(np.float32) / 255.0
    oa[..., 3:4] *= (1.0 - ia)
    return Image.fromarray(np.clip(oa, 0, 255).astype(np.uint8), "RGBA")

def paint_sun(d, cx, cy, r, ray0, ray1, col=(228, 234, 242, 255), width=1.35, ss=8, rays=True):
    ell(d, cx, cy, r, fill=None, outline=col, width=width, ss=ss)
    if rays:
        for k in range(8):
            a = math.radians(k * 45.0)
            x0 = cx + ray0 * math.cos(a); y0 = cy + ray0 * math.sin(a)
            x1 = cx + ray1 * math.cos(a); y1 = cy + ray1 * math.sin(a)
            d.line([x0 * ss, y0 * ss, x1 * ss, y1 * ss], fill=col, width=max(1, int(round(width * ss))))

def gen_weather():
    ss = 8
    C = (228, 234, 242, 255)
    def new(): return Image.new("RGBA", (20 * ss, 20 * ss), (0, 0, 0, 0))
    def fin(im): return down(im, 20, 20)

    # 0 cloudy (sun + cloud)
    im = new(); d = ImageDraw.Draw(im)
    paint_sun(d, 7.2, 6.4, 2.4, 3.8, 5.4, C, 1.25, ss)
    im.alpha_composite(make_cloud_icon(ss, 10.8, 11.2, 0.82, 1.15))
    save(fin(im), "ic_weather_0_cloudy")

    # 1 fog (cloud + horizontal lines)
    im = new(); d = ImageDraw.Draw(im)
    im.alpha_composite(make_cloud_icon(ss, 10.0, 7.8, 0.88, 1.2))
    for y, x0, x1 in ((13.6, 4.2, 15.8), (16.2, 5.6, 14.4)):
        d.line([x0 * ss, y * ss, x1 * ss, y * ss], fill=C, width=int(1.35 * ss))
    save(fin(im), "ic_weather_1_fog")

    # 2 overcast (two clouds)
    im = new(); d = ImageDraw.Draw(im)
    im.alpha_composite(make_cloud_icon(ss, 11.6, 8.2, 0.72, 1.1))
    im.alpha_composite(make_cloud_icon(ss, 9.2, 11.6, 0.95, 1.2))
    save(fin(im), "ic_weather_2_overcast")

    # 3 rain
    im = new(); d = ImageDraw.Draw(im)
    im.alpha_composite(make_cloud_icon(ss, 10.0, 8.0, 0.92, 1.2))
    for x, y0, y1 in ((6.5, 13.6, 16.8), (10.0, 14.2, 17.8), (13.5, 13.6, 16.8)):
        d.line([x * ss, y0 * ss, x * ss, y1 * ss], fill=(150, 215, 255, 255), width=int(1.35 * ss))
    save(fin(im), "ic_weather_3_rain")

    # 4 snow
    im = new(); d = ImageDraw.Draw(im)
    im.alpha_composite(make_cloud_icon(ss, 10.0, 8.0, 0.92, 1.2))
    for x, y in ((6.4, 15.0), (10.0, 16.8), (13.6, 15.0)):
        for a in range(3):
            ang = math.radians(a * 60)
            dx, dy = 1.6 * math.cos(ang), 1.6 * math.sin(ang)
            d.line([(x - dx) * ss, (y - dy) * ss, (x + dx) * ss, (y + dy) * ss], fill=C, width=int(1.05 * ss))
    save(fin(im), "ic_weather_4_snow")

    # 5 sunny
    im = new(); d = ImageDraw.Draw(im)
    paint_sun(d, 10.0, 10.0, 3.9, 6.0, 8.6, C, 1.45, ss)
    save(fin(im), "ic_weather_5_sunny")

    # 6 dust (swirling wind lines + dots)
    im = new(); d = ImageDraw.Draw(im)
    # three wind strokes with curled ends
    for (y, x0, x1, curl) in ((6.8, 3.6, 13.6, 1), (10.4, 4.6, 16.2, -1), (14.0, 3.2, 12.2, 1)):
        d.line([x0 * ss, y * ss, x1 * ss, y * ss], fill=C, width=int(1.35 * ss))
        # curl
        cx = x1 + 0.8 * curl
        if curl > 0:
            arc(d, cx, y - 1.4, 1.6, 270, 90, C, 1.3, ss)
        else:
            arc(d, cx, y + 1.4, 1.6, 90, 270, C, 1.3, ss)
    for x, y in ((14.5, 14.8), (10.6, 16.6), (6.2, 17.2)):
        ell(d, x, y, 0.75, fill=(232, 166, 94, 255), ss=ss)
    save(fin(im), "ic_weather_6_dust")

    # 7 haze (half sun over horizon lines)
    im = new(); d = ImageDraw.Draw(im)
    paint_sun(d, 10.0, 8.2, 3.3, 5.1, 7.3, C, 1.4, ss)
    # erase lower sun/horizon area then draw lines
    d.rectangle([0, 11.3 * ss, 20 * ss, 20 * ss], fill=(0, 0, 0, 0))
    for y, x0, x1 in ((12.2, 3.8, 16.2), (15.0, 5.0, 15.0), (17.6, 6.4, 13.6)):
        d.line([x0 * ss, y * ss, x1 * ss, y * ss], fill=C, width=int(1.3 * ss))
    save(fin(im), "ic_weather_7_haze")

    # 8 no weather (cloud with slash)
    im = new(); d = ImageDraw.Draw(im)
    im.alpha_composite(make_cloud_icon(ss, 10.0, 10.4, 1.0, 1.25))
    d.line([4.2 * ss, 16.8 * ss, 15.8 * ss, 4.2 * ss], fill=(232, 166, 94, 255), width=int(1.35 * ss))
    save(fin(im), "ic_weather_8_noweather")

# ----------------------------------------------------------------------------
# Propeller sprite 128x128 RGBA (3-blade, motion blur, opaque hub cap)
# ----------------------------------------------------------------------------
def gen_prop():
    W = H = 128; ss = 4; S = W * ss; C = S / 2.0
    cx = cy = 64.0

    # blade radial profile: root radius -> half width, sweep offset
    # scaled ~0.65-0.68 from original (max radius 61 -> ~28)
    rs = np.linspace(6.0, 28.0, 40)
    ws = np.interp(rs, [6.0, 10.0, 14.0, 18.0, 22.0, 25.0, 27.0, 28.0],
                   [1.8, 3.6, 6.2, 7.0, 6.2, 4.2, 2.2, 0.5])
    sw = 4.0 * ((rs - 6.0) / 22.0) ** 1.55

    def rot2(lx, ly, phi_deg):
        # clockwise rotation in image coords (0 = up)
        a = math.radians(phi_deg); c, s = math.cos(a), math.sin(a)
        return (c * lx - s * ly, s * lx + c * ly)

    def blade_poly(phi, edge=1.0, center_frac=0.0):
        left = [(float(s - w * edge), -float(r)) for r, w, s in zip(rs, ws, sw)]
        right = [(float(s + w * edge), -float(r)) for r, w, s in zip(rs, ws, sw)][::-1]
        pts = left + right
        out = []
        for x, y in pts:
            xr, yr = rot2(x, y, phi)
            out.append(((cx + xr) * ss, (cy + yr) * ss))
        return out

    def half_poly(phi, side):
        # one half of the blade (side=-1 leading/left, +1 trailing/right)
        edge = [(float(s + side * w * 0.92), -float(r)) for r, w, s in zip(rs, ws, sw)]
        mid = [(float(s - side * 0.6), -float(r)) for r, w, s in zip(rs, ws, sw)][::-1]
        out = []
        for x, y in edge + mid:
            xr, yr = rot2(x, y, phi)
            out.append(((cx + xr) * ss, (cy + yr) * ss))
        return out

    def line_pts(phi, side, frac, r0=9.0, r1=28.0, n=28):
        sel = (rs >= r0) & (rs <= r1)
        pts = []
        for r, w, s in zip(rs[sel], ws[sel], sw[sel]):
            x, y = rot2(float(s + side * w * frac), -float(r), phi)
            pts.append(((cx + x) * ss, (cy + y) * ss))
        return pts

    def layer_mask(polys):
        m = Image.new("L", (S, S), 0); md = ImageDraw.Draw(m)
        for p in polys:
            md.polygon(p, fill=255)
        return m

    def add_layer(dst, mask, color, opacity=1.0, tint=None, shade=1.0):
        arr = np.zeros((S, S, 4), np.uint8)
        m = np.asarray(mask).astype(np.float32) / 255.0
        r, g, b = color
        arr[..., 0] = int(r * shade); arr[..., 1] = int(g * shade); arr[..., 2] = int(b * shade)
        arr[..., 3] = np.clip(m * opacity * 255.0, 0, 255).astype(np.uint8)
        return Image.alpha_composite(dst, Image.fromarray(arr, "RGBA"))

    acc = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # 1) faint motion-blur fan disc (annulus) to convey high-RPM blur
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    dx = (xx - C) / ss; dy = (yy - C) / ss
    rad = np.hypot(dx, dy)
    ang = np.arctan2(dx, -dy)  # 0=up, clockwise
    fan = np.zeros((S, S), np.float32)
    ring = np.clip((rad - 9.0) / 5.0, 0, 1) * np.clip((30.0 - rad) / 5.0, 0, 1)
    # 3-fold soft angular modulation (where blades pass)
    mod = 0.5 + 0.5 * np.cos(3.0 * ang)
    fan = ring * (0.35 + 0.65 * mod) * 0.10  # max alpha ~25/255
    arr = np.zeros((S, S, 4), np.uint8)
    arr[..., 0] = 170; arr[..., 1] = 176; arr[..., 2] = 186
    arr[..., 3] = np.clip(fan * 255.0, 0, 255).astype(np.uint8)
    acc = Image.alpha_composite(acc, Image.fromarray(arr, "RGBA"))

    # 2) ghost blades (angular motion blur), 3-blade sets
    ghosts = [(-11.0, 0.07), (11.0, 0.07), (-8.0, 0.10), (8.0, 0.10),
              (-5.5, 0.15), (5.5, 0.15), (-3.2, 0.20), (3.2, 0.20),
              (-1.4, 0.24), (1.4, 0.24)]
    for off, op in ghosts:
        polys = [blade_poly(phi + off) for phi in (0, 120, 240)]
        m = layer_mask(polys)
        acc = add_layer(acc, m, (176, 182, 192), op)

    # 3) main solid blades with bevel shading
    for phi in (0, 120, 240):
        mfull = layer_mask([blade_poly(phi)])
        acc = add_layer(acc, mfull, (150, 157, 168), 0.96)
        # leading (left) lit facet
        acc = add_layer(acc, layer_mask([half_poly(phi, -1)]), (228, 233, 241), 0.62)
        # trailing (right) shaded facet
        acc = add_layer(acc, layer_mask([half_poly(phi, +1)]), (74, 80, 92), 0.50)
        # edge highlights
        d = ImageDraw.Draw(acc)
        lead = line_pts(phi, -1, 0.96)
        trail = line_pts(phi, +1, 0.96)
        d.line(lead, fill=(248, 250, 254, 205), width=int(1.35 * ss), joint="curve")
        d.line(trail, fill=(18, 22, 28, 190), width=int(1.35 * ss), joint="curve")
        # bright tip sliver
        tipsel = line_pts(phi, -1, 0.55, r0=22.0, r1=28.0, n=10)
        d.line(tipsel, fill=(255, 255, 255, 235), width=int(1.5 * ss))

    # 4) opaque hub cap on top (hides original motor hub)
    hub = Image.new("RGBA", (S, S), (0, 0, 0, 0)); hd = ImageDraw.Draw(hub)
    ell(hd, cx, cy, 8.5, fill=(0, 0, 0, 145), ss=ss)
    ell(hd, cx, cy, 8.2, fill=(22, 25, 30, 255), outline=(78, 86, 98, 255), width=1.0, ss=ss)
    arc(hd, cx, cy, 7.0, 0, 360, (176, 104, 58, 255), 1.8, ss=ss)
    arc(hd, cx, cy, 7.0, 195, 330, (244, 174, 112, 235), 0.8, ss=ss)
    arc(hd, cx, cy, 7.0, 20, 140, (92, 52, 28, 220), 0.8, ss=ss)
    ell(hd, cx, cy, 5.4, fill=(27, 30, 36, 255), outline=(96, 103, 116, 255), width=0.6, ss=ss)
    ell(hd, cx, cy, 3.6, fill=(192, 198, 208, 255), outline=(64, 70, 80, 255), width=0.8, ss=ss)
    ell(hd, cx, cy, 2.6, fill=(214, 219, 227, 170), ss=ss)
    ell(hd, cx, cy, 2.0, fill=(150, 157, 168, 255), outline=(84, 90, 102, 255), width=0.5, ss=ss)
    ell(hd, cx, cy, 1.0, fill=(36, 40, 48, 255))
    arc(hd, cx, cy, 3.0, 190, 300, (248, 250, 252, 220), 0.6, ss=ss)
    arc(hd, cx, cy, 7.8, 200, 260, (146, 154, 168, 150), 0.6, ss=ss)
    acc = Image.alpha_composite(acc, hub)

    save(down(acc, W, H), "prop")

# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    gen_digits()
    gen_hands()
    gen_week_rings()
    gen_battery()
    gen_hr()
    gen_weather()
    gen_prop()
    print("assets generated into", PNG)

if __name__ == "__main__":
    main()
