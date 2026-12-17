"""Encode generated PNG assets to watch resource .bin files and assemble the package manifest."""
import os, sys, glob, shutil, struct, subprocess, json
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "fpv_face", "assets", "png")
BUILD = os.path.join(ROOT, "fpv_face", "build")
EZIP_DIR = os.path.join(BUILD, "ezip")
TMP_DIR = os.path.join(BUILD, "ezip_tmp")
EZIP_EXE = os.path.join(ROOT, "sdk_refs", "ezip.exe")
HANDS = ["time_hour", "time_min", "time_sce"]


def crc32_mpeg2(data: bytes, crc: int = 0xFFFFFFFF) -> int:
    for byte in data:
        crc ^= byte << 24
        for _ in range(8):
            if crc & 0x80000000:
                crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF
            else:
                crc = (crc << 1) & 0xFFFFFFFF
    return crc


def wrap_for_transfer(data: bytes) -> bytes:
    if len(data) >= 8 and len(data) % 4 == 0:
        if struct.unpack("<I", data[-4:])[0] == crc32_mpeg2(data[:-4]):
            data = data[:-4]
    pad = (-len(data)) % 4
    body = data + b"\x00" * pad
    return body + struct.pack("<I", crc32_mpeg2(body))


def make_fmt5(png_path: str) -> bytes:
    im = Image.open(png_path).convert("RGBA")
    w, h = im.size
    arr = np.asarray(im).astype(np.uint16)
    r = arr[..., 0] >> 3
    g = arr[..., 1] >> 2
    b = arr[..., 2] >> 3
    a = arr[..., 3].astype(np.uint8)
    v = ((r << 11) | (g << 5) | b).astype("<u2")
    out = np.zeros((h, w, 3), np.uint8)
    out[..., 0] = (v & 0xFF).astype(np.uint8)
    out[..., 1] = (v >> 8).astype(np.uint8)
    out[..., 2] = a
    # fully transparent pixels -> zero RGB+A for clean compression / no fringes
    zero = arr[..., 3] == 0
    out[zero] = 0
    header = (h << 21) | (w << 10) | 5
    return struct.pack("<I", header) + out.tobytes()


def main():
    os.makedirs(EZIP_DIR, exist_ok=True)
    if os.path.isdir(TMP_DIR):
        shutil.rmtree(TMP_DIR)
    os.makedirs(TMP_DIR, exist_ok=True)

    pngs = sorted(glob.glob(os.path.join(ASSETS, "*.png")))
    bg_png = os.path.join(os.path.dirname(ASSETS), "bg.png")
    png_items = [(bg_png, "bg")] + [(p, os.path.splitext(os.path.basename(p))[0]) for p in pngs]
    print("PNG assets:", len(png_items))

    for p, stem in png_items:
        if stem in HANDS:
            continue
        src_png = p
        if stem == "bg":
            # ezip emits format 1 (RGB565, no alpha) for RGB input; force RGBA so it
            # matches the stock bg layout (format 2 / ARGB565 shared-Huffman 0x4c).
            src_png = os.path.join(TMP_DIR, "bg.png")
            Image.open(p).convert("RGBA").save(src_png)
        cmd = [EZIP_EXE, "-convert", src_png, "-binfile", "2", "-rgb565", "-outdir", TMP_DIR]
        res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, errors="replace")
        outname = stem + ".bin"
        outp = os.path.join(TMP_DIR, outname)
        if not os.path.exists(outp):
            print("FAILED converting", p)
            print(res.stdout[-800:]); print(res.stderr[-800:])
            raise SystemExit(1)
        if stem == "bg":
            dst = os.path.join(EZIP_DIR, "ex00712_c7_bg.bin")
        elif stem == "prop":
            dst = os.path.join(EZIP_DIR, "ex00712_c7_prop.bin")
        else:
            dst = os.path.join(EZIP_DIR, f"ex00712_c7_{stem}.bin")
        shutil.move(outp, dst)
        # quick header sanity
        b = open(dst, "rb").read()
        v = struct.unpack_from("<I", b, 0)[0]
        fmt, w, h = v & 31, (v >> 10) & 0x7FF, (v >> 21) & 0x7FF
        iw, ih = Image.open(p).size
        assert fmt == 2 and w == iw and h == ih, (stem, fmt, w, h, iw, ih)
        print(f"  {stem:<22} {iw:3d}x{ih:<3d} -> {os.path.basename(dst):<34} raw {len(b):6d}")
        sys.stdout.flush()

    for stem in HANDS:
        raw = make_fmt5(os.path.join(ASSETS, stem + ".png"))
        dst = os.path.join(EZIP_DIR, f"ex00712_c7_{stem}.bin")
        open(dst, "wb").write(raw)
        v = struct.unpack_from("<I", raw, 0)[0]
        print(f"  {stem:<22} FMT5 {v & 31} {((v >> 10) & 0x7ff)}x{((v >> 21) & 0x7ff)} raw {len(raw)}")

    shutil.rmtree(TMP_DIR, ignore_errors=True)

    # ---- package manifest ----
    pkg = []
    orig_inst = os.path.join(ROOT, "capture_analysis", "wf_ex00712", "installer")
    pkg.append(("/dynamic_app/watchface/installer/ex00712.dsc", open(os.path.join(orig_inst, "ex00712.dsc"), "rb").read()))
    pkg.append(("/dynamic_app/watchface/installer/ex00712.so", open(os.path.join(BUILD, "ex00712.so"), "rb").read()))
    pkg.append(("/dynamic_app/watchface/installer/ex00712_tn.bin", open(os.path.join(orig_inst, "ex00712_tn.bin"), "rb").read()))
    pkg.append(("/dynamic_app/watchface/installer/ex00712_res.so", open(os.path.join(orig_inst, "ex00712_res.so"), "rb").read()))

    orig_ezip = os.path.join(ROOT, "capture_analysis", "wf_ex00712", "ex00712", "ezip")
    names = sorted(os.listdir(orig_ezip)) + ["ex00712_c7_prop.bin"]
    for n in names:
        p = os.path.join(EZIP_DIR, n)
        if not os.path.exists(p):
            print("MISSING encoded resource", n)
            raise SystemExit(1)
        pkg.append((f"/dynamic_app/watchface/ex00712/ezip/{n}", open(p, "rb").read()))

    total_raw = total_wrapped = 0
    manifest = []
    for path, raw in pkg:
        w = wrap_for_transfer(raw)
        total_raw += len(raw); total_wrapped += len(w)
        manifest.append({"path": path, "raw_len": len(raw), "wrapped_len": len(w)})
    print(f"\nPackage: {len(pkg)} files, raw total {total_raw} B, wrapped total {total_wrapped} B")
    print("Largest files:")
    for m in sorted(manifest, key=lambda m: -m["wrapped_len"])[:8]:
        print(f"  {m['wrapped_len']:7d}  {m['path']}")
    open(os.path.join(BUILD, "manifest.json"), "w", encoding="utf-8").write(json.dumps(manifest, indent=1))
    print("wrote manifest.json")


if __name__ == "__main__":
    main()
