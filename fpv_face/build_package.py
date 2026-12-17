"""Assemble the animated FPV watchface package (78 files) for the SiFli watchface protocol.

Package layout mirrors the captured stock 77-file ex00712 watchface transfer:
  - 73 stock resource bins, replaced by our encoded PNG/FMT5 assets
  - 1 new resource: ex00712_c7_prop.bin (3-blade motion-blurred propeller sprite)
  - patched ex00712.so (prop_init / prop_deinit appended)
  - original ex00712_tn.bin, ex00712_res.so, ex00712.dsc

Each file is wrapped exactly as the phone sends it: raw bytes padded with zeros to a
4-byte boundary + trailing CRC32/MPEG-2 (LE, init 0xFFFFFFFF, no final xor).
Files are ordered by descending wrapped length, matching the capture order
(the .dsc manifest naturally ends up last).

Usage:
    python fpv_face/build_package.py            # print summary, write manifest json
    python fpv_face/build_package.py --check    # also validate every ezip header
"""
import json
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "fpv_face", "build")
EZIP_DIR = os.path.join(BUILD, "ezip")
INSTALLER = os.path.join(ROOT, "capture_analysis", "wf_ex00712", "installer")
PATCHED_SO = os.path.join(BUILD, "ex00712.so")
BLOCK_SIZE = 1024       # DATA block size in the watchface protocol
FLASH_BLOCK = 4096      # FILE_INFO block unit (allocation granularity)
HANDS = {"ex00712_c7_time_hour.bin", "ex00712_c7_time_min.bin", "ex00712_c7_time_sce.bin"}


def crc32_mpeg2(data: bytes, crc: int = 0xFFFFFFFF) -> int:
    for byte in data:
        crc ^= byte << 24
        for _ in range(8):
            if crc & 0x80000000:
                crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF
            else:
                crc = (crc << 1) & 0xFFFFFFFF
    return crc


def is_transfer_wrapped(data: bytes) -> bool:
    if len(data) < 8 or len(data) % 4 != 0:
        return False
    return struct.unpack("<I", data[-4:])[0] == crc32_mpeg2(data[:-4])


def unwrap_transfer(data: bytes) -> bytes:
    """Strip the transfer CRC if present (also remove its 4-byte alignment padding
    only when the file had an original CRC; callers re-wrap anyway)."""
    if is_transfer_wrapped(data):
        return data[:-4]
    return data


def wrap_for_transfer(data: bytes) -> bytes:
    """Pad raw data to 4 bytes and append CRC32/MPEG-2 (LE). If given already
    wrapped data, strip the old CRC first so we never double-wrap."""
    if is_transfer_wrapped(data):
        data = data[:-4]
    pad = (-len(data)) % 4
    body = data + b"\x00" * pad
    return body + struct.pack("<I", crc32_mpeg2(body))


def _check_ezip(name: str, raw: bytes):
    if name in HANDS:
        v = struct.unpack_from("<I", raw, 0)[0]
        fmt, w, h = v & 0x1F, (v >> 10) & 0x7FF, (v >> 21) & 0x7FF
        if fmt != 5:
            raise ValueError(f"{name}: expected FMT5, got fmt={fmt}")
        if len(raw) != 4 + w * h * 3:
            raise ValueError(f"{name}: FMT5 size mismatch {len(raw)} != {4 + w * h * 3}")
        return fmt, w, h
    v = struct.unpack_from("<I", raw, 0)[0]
    fmt, w, h = v & 0x1F, (v >> 10) & 0x7FF, (v >> 21) & 0x7FF
    if fmt != 2:
        raise ValueError(f"{name}: expected EZIP fmt2, got fmt={fmt}")
    control = raw[8]
    if control != 0x4C:
        raise ValueError(f"{name}: unexpected EZIP control 0x{control:02x}")
    return fmt, w, h


def assemble(check: bool = False):
    """Return (files, meta). Each file dict has path, raw, wrapped, wrapped_len, blocks."""
    entries = []

    def add(rel_path, raw, source, expected=None):
        wrapped = wrap_for_transfer(raw)
        entries.append({
            "path": rel_path,
            "raw": raw,
            "wrapped": wrapped,
            "raw_len": len(raw),
            "wrapped_len": len(wrapped),
            "blocks": (len(wrapped) + FLASH_BLOCK - 1) // FLASH_BLOCK,
            "source": source,
            "expected": expected,
        })

    # installer files: stock raw bytes (unwrap the captured transfer wrapper first)
    for fn, remote in (
        ("ex00712.so", "/dynamic_app/watchface/installer/ex00712.so"),
    ):
        src = PATCHED_SO if fn == "ex00712.so" else os.path.join(INSTALLER, fn)
        raw = open(src, "rb").read()
        if fn == "ex00712.so":
            raw = unwrap_transfer(raw)
        add(remote, raw, os.path.relpath(src, ROOT))
    for fn in ("ex00712_tn.bin", "ex00712_res.so", "ex00712.dsc"):
        src = os.path.join(INSTALLER, fn)
        raw = unwrap_transfer(open(src, "rb").read())
        add(f"/dynamic_app/watchface/installer/{fn}", raw, os.path.relpath(src, ROOT))

    # ezip resources: all 73 stock names + new prop
    stock_ezip_dir = os.path.join(ROOT, "capture_analysis", "wf_ex00712", "ex00712", "ezip")
    stock_names = sorted(os.listdir(stock_ezip_dir))
    names = stock_names + ["ex00712_c7_prop.bin"]
    for n in names:
        src = os.path.join(EZIP_DIR, n)
        if not os.path.exists(src):
            raise FileNotFoundError(f"missing encoded resource {n}")
        raw = open(src, "rb").read()
        if is_transfer_wrapped(raw):
            raw = raw[:-4]
        if check:
            _check_ezip(n, raw)
        add(f"/dynamic_app/watchface/ex00712/ezip/{n}", raw, os.path.relpath(src, ROOT))

    # capture transfers files in descending wrapped size; .dsc (72 B) ends up last
    entries.sort(key=lambda e: (-e["wrapped_len"], e["path"]))

    total_raw = sum(e["raw_len"] for e in entries)
    total_wrapped = sum(e["wrapped_len"] for e in entries)
    total_blocks = sum(e["blocks"] for e in entries)
    total_data_msgs = sum((e["wrapped_len"] + BLOCK_SIZE - 1) // BLOCK_SIZE for e in entries)
    meta = {
        "file_count": len(entries),
        "total_raw": total_raw,
        "total_wrapped": total_wrapped,
        "total_flash_blocks": total_blocks,
        "flash_block_size": FLASH_BLOCK,
        "flash_bytes_equivalent": total_blocks * FLASH_BLOCK,
        "total_data_messages": total_data_msgs,
        "block_payload_size": BLOCK_SIZE,
        "files": [
            {k: e[k] for k in ("path", "source", "raw_len", "wrapped_len", "blocks")}
            for e in entries
        ],
    }
    return entries, meta


def main():
    check = "--check" in sys.argv
    try:
        entries, meta = assemble(check=check)
    except Exception as e:
        print(f"ASSEMBLY ERROR: {type(e).__name__}: {e}")
        raise SystemExit(1)
    print(f"Files: {meta['file_count']}")
    print(f"Raw total: {meta['total_raw']} B")
    print(f"Wrapped total (all_files_len): {meta['total_wrapped']} B")
    print(f"Flash blocks (4096 B): {meta['total_flash_blocks']} = {meta['flash_bytes_equivalent']} B")
    print(f"DATA messages (<=1024 B/file chunks): {meta['total_data_messages']}")
    print("\nOrder (descending wrapped size):")
    for i, e in enumerate(entries):
        print(f"  {i:2d} {e['wrapped_len']:7d} B  blk={e['blocks']:2d}  raw={e['raw_len']:7d}  {e['path']}")
    out = os.path.join(BUILD, "watchface_package.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    print(f"\nwrote {out}")
    if not check:
        print("(run with --check to validate every EZIP/FMT5 header)")


if __name__ == "__main__":
    main()
