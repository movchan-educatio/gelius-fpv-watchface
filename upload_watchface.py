"""Upload the animated FPV watchface package to Gelius Amazwatch GT3 (GP-SW010)
over BLE using the SiFli watchface protocol (serial category 0x04, type 0).

Captured protocol (capture_analysis/wf_flow.txt, 77-file stock ex00712 package):
  phone -> watch (u16 msg_id, u16 data_len, data):
    0x00 START      <HBI  type=0, phone_type=1, all_files_len (= sum wrapped lens)
    0x0d FILE_INFO  <I    total flash blocks = sum ceil(wrapped_len / 4096)
    0x02 FILE_START <IH   wrapped_len, path_len + path
    0x04 DATA       <I    seq (restarts at 1 per file) + chunk (<= 1024 bytes)
    0x06 FILE_END   (empty)
    0x08 FINISH/END (empty, after the last FILE_END)
  watch -> phone (u16 msg_id, u16 status, data):
    0x01 START_RSP     status, max_data_len:u16, ver:u16, block_len:u16, blk_left:u32
    0x0e FILE_INFO_RSP status
    0x03 FILE_START_RSP status
    0x05 DATA_RSP      status, index:u32 (next expected seq)
    0x07 FILE_END_RSP  status
    0x09 FINISH_RSP    status
    0x0a LOSE_CHECK_REQ (reason:u16, index:u32) -> reply msg 0x0b when reason == 7
  Each file's payload = raw file padded to 4 bytes + CRC32/MPEG-2 LE.

The watch transition FILE_END -> next FILE_START is automatic; only sequence
numbers restart at 1 per file.

Usage:
    python -u upload_watchface.py --dry-run      # assemble and print package/summary
    python -u upload_watchface.py --scan         # scan & list nearby BLE devices
    python -u upload_watchface.py                # FULL UPLOAD (watch awake, iPhone BT off)
    python -u upload_watchface.py --stock        # rollback: re-upload original 77-file stock face
    python -u upload_watchface.py --address XX:XX:...   # override target address
"""
import argparse
import asyncio
import os
import struct
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "fpv_face"))

from build_package import assemble, wrap_for_transfer  # noqa: E402

try:
    from bleak import BleakScanner, BleakClient
except Exception as e:  # pragma: no cover
    BleakScanner = BleakClient = None
    BLE_IMPORT_ERROR = e

ADDRESS = "F3:09:05:07:F2:AD"
DATA_CHAR_UUID = "00000000-0000-0200-6473-5f696c666973"
SERVICE_UUID = "00000000-0000-0000-6473-5f696c666973"
NAME_HINTS = ("GP-SW010", "GP-SW", "AMAZWATCH", "AMAZWATCH GT3")

SERIAL_CATE_ID = 0x04
BLOCK_SIZE = 1024
FLASH_BLOCK = 4096
ACK_TIMEOUT = 20.0

WF_START_REQ = 0x0000
WF_START_RSP = 0x0001
WF_FILE_START_REQ = 0x0002
WF_FILE_START_RSP = 0x0003
WF_DATA = 0x0004
WF_DATA_RSP = 0x0005
WF_FILE_END_REQ = 0x0006
WF_FILE_END_RSP = 0x0007
WF_FINISH_REQ = 0x0008
WF_FINISH_RSP = 0x0009
WF_LOSE_CHECK_REQ = 0x000A
WF_LOSE_CHECK_RSP = 0x000B
WF_FILE_INFO_REQ = 0x000D
WF_FILE_INFO_RSP = 0x000E

STATUS_NAMES = {
    0: "OK", 1: "GENERAL_ERROR", 2: "RECEIVE_ERROR (serial-reassembly failed)",
    3: "LEN_ERROR", 4: "INDEX_ERROR", 5: "STATE_ERROR", 6: "DISCONNECT",
    7: "DOWNLOAD_NOT_ONGOING", 8: "REMOTE_ABORT", 9: "REMOTE_FILE_SIZE_CHECK_ERROR",
    20: "APP_ERROR", 21: "FILE_SIZE_ALIGNED_MISSING", 22: "FILE_PATH_ERROR",
    25: "FILE_OPEN_ERROR", 29: "FILE_SIZE_ERROR", 31: "CRC_CALCULATE_ERROR",
    32: "SPACE_ERROR",
}


# ---------------------------------------------------------------------------
# Message builders (phone -> watch)
# ---------------------------------------------------------------------------
def wf_message(msg_id: int, data: bytes = b"") -> bytes:
    return struct.pack("<HH", msg_id, len(data)) + data


def build_start(total_wrapped: int) -> bytes:
    # capture: 00 00 07 00 00 00 01 4c 69 06 00  -> type=0, phone_type=1, len=420172
    return wf_message(WF_START_REQ, struct.pack("<HBI", 0, 1, total_wrapped))


def build_file_info(total_blocks: int) -> bytes:
    return wf_message(WF_FILE_INFO_REQ, struct.pack("<I", total_blocks))


def build_file_start(wrapped_len: int, path_b: bytes) -> bytes:
    return wf_message(WF_FILE_START_REQ, struct.pack("<IH", wrapped_len, len(path_b)) + path_b)


def build_data(seq: int, chunk: bytes) -> bytes:
    return wf_message(WF_DATA, struct.pack("<I", seq) + chunk)


def build_file_end() -> bytes:
    return wf_message(WF_FILE_END_REQ)


def build_finish() -> bytes:
    return wf_message(WF_FINISH_REQ)


def build_lose_check_rsp() -> bytes:
    return wf_message(WF_LOSE_CHECK_RSP)


# ---------------------------------------------------------------------------
# Serial transport: one ATT write = one serial segment (category 0x04)
# ---------------------------------------------------------------------------
def serial_segments(message: bytes, max_value_len: int) -> list:
    if max_value_len < 8:
        raise ValueError(f"ATT value limit too small: {max_value_len}")
    if len(message) + 4 <= max_value_len:
        return [bytes([SERIAL_CATE_ID, 0x00]) + struct.pack("<H", len(message)) + message]
    first_cap = max_value_len - 4
    cont_cap = max_value_len - 2
    out = []
    take = min(first_cap, len(message))
    out.append(bytes([SERIAL_CATE_ID, 0x01]) + struct.pack("<H", len(message)) + message[:take])
    pos = take
    while pos < len(message):
        rem = len(message) - pos
        if rem <= cont_cap:
            out.append(bytes([SERIAL_CATE_ID, 0x03]) + message[pos:])
            break
        out.append(bytes([SERIAL_CATE_ID, 0x02]) + message[pos:pos + cont_cap])
        pos += cont_cap
    return out


def split_chunks(transfer: bytes, block_size: int = BLOCK_SIZE):
    seq = 1
    for off in range(0, len(transfer), block_size):
        yield seq, transfer[off:off + block_size]
        seq += 1


# ---------------------------------------------------------------------------
# Package assembly
# ---------------------------------------------------------------------------
def assemble_stock():
    """Original 77-file stock watchface from the captured transfer files."""
    install = os.path.join(ROOT, "capture_analysis", "wf_ex00712", "installer")
    ezip = os.path.join(ROOT, "capture_analysis", "wf_ex00712", "ex00712", "ezip")
    entries = []
    for local_dir, remote_dir in ((install, "/dynamic_app/watchface/installer"),
                                  (ezip, "/dynamic_app/watchface/ex00712/ezip")):
        for n in sorted(os.listdir(local_dir)):
            src = os.path.join(local_dir, n)
            if not os.path.isfile(src):
                continue
            wrapped = wrap_for_transfer(open(src, "rb").read())
            entries.append({
                "path": f"{remote_dir}/{n}",
                "wrapped": wrapped,
                "wrapped_len": len(wrapped),
                "blocks": (len(wrapped) + FLASH_BLOCK - 1) // FLASH_BLOCK,
                "raw_len": len(wrapped) - 4,
            })
    entries.sort(key=lambda e: (-e["wrapped_len"], e["path"]))
    meta = {
        "file_count": len(entries),
        "total_wrapped": sum(e["wrapped_len"] for e in entries),
        "total_flash_blocks": sum(e["blocks"] for e in entries),
    }
    return entries, meta


# ---------------------------------------------------------------------------
# BLE helpers (imported lazily so --dry-run works without bleak)
# ---------------------------------------------------------------------------
async def list_devices(timeout=8.0):
    devices = await BleakScanner.discover(timeout=timeout)
    rows = []
    for d in devices:
        rows.append((d.address, d.name or "", getattr(d, "rssi", None)))
    return devices, rows


async def find_watch(addr, attempts=6, per_attempt=10.0):
    want = addr.upper()
    for attempt in range(1, attempts + 1):
        print(f"  scan {attempt}/{attempts} ({per_attempt:.0f}s)...", flush=True)
        try:
            devices = await BleakScanner.discover(timeout=per_attempt)
        except Exception as e:
            print(f"    scan error: {type(e).__name__}: {e}")
            continue
        for d in devices:
            name = (d.name or "").upper()
            if d.address.upper() == want:
                print(f"  matched by address: {d.name!r} {d.address}")
                return d
            if any(h in name for h in NAME_HINTS):
                print(f"  matched by name: {d.name!r} {d.address} (expected {want})")
                return d
        print("    seen: " + ", ".join(f"{(d.name or '?')}@{d.address}" for d in devices[:8]))
    return None


class Uploader:
    def __init__(self, client, data_char, max_value):
        self.client = client
        self.data_char = data_char
        self.max_value = max_value
        self.q = asyncio.Queue()
        self.rx_count = 0

    def on_notify(self, sender, data):
        raw = bytes(data)
        self.rx_count += 1
        if len(raw) >= 4 and raw[0] == SERIAL_CATE_ID and raw[1] == 0x00:
            ln = struct.unpack_from("<H", raw, 2)[0]
            payload = raw[4:4 + ln]
            if len(payload) >= 2:
                self.q.put_nowait(payload)

    async def send(self, message: bytes, label: str):
        segs = serial_segments(message, self.max_value)
        for seg in segs:
            if len(seg) > self.max_value:
                raise RuntimeError(f"segment {len(seg)} > ATT limit {self.max_value}")
            await self.client.write_gatt_char(self.data_char, seg, response=False)
        return segs

    async def expect(self, expected_cmd: int, label: str, timeout: float = ACK_TIMEOUT):
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"timeout waiting for {label} (rx notifications={self.rx_count})")
            try:
                payload = await asyncio.wait_for(self.q.get(), timeout=remaining)
            except asyncio.TimeoutError:
                raise TimeoutError(f"timeout waiting for {label} (rx notifications={self.rx_count})")
            if len(payload) < 4:
                continue
            cmd, status = struct.unpack_from("<HH", payload, 0)
            if cmd == WF_LOSE_CHECK_REQ:
                if len(payload) >= 8:
                    reason, idx = struct.unpack_from("<HI", payload, 4)
                    if reason == 7:  # DOWNLOAD_NOT_ONGOING: answer so the watch keeps waiting
                        print(f"  <- LOSE_CHECK reason={reason} idx={idx}; replying LOSE_CHECK_RSP")
                        await self.send(build_lose_check_rsp(), "LOSE_CHECK_RSP")
                        continue
                    raise RuntimeError(f"watch LOSE_CHECK error: reason={reason} "
                                       f"({STATUS_NAMES.get(reason, '?')}) idx={idx}")
                raise RuntimeError(f"watch LOSE_CHECK malformed: {payload.hex(' ')}")
            if cmd != expected_cmd:
                print(f"  (skip msg 0x{cmd:04x} status={status} while waiting {label}: "
                      f"{payload.hex(' ')[:80]})")
                continue
            extra = ""
            if cmd == WF_START_RSP and len(payload) >= 14:
                max_len, ver, blk_len, blk_left = struct.unpack_from("<HHHI", payload, 4)
                extra = (f" [max_data_len={max_len} ver={ver} block_len={blk_len} "
                         f"blk_left={blk_left} ({blk_left * blk_len if blk_len else 0} B?)]")
            elif cmd == WF_DATA_RSP and len(payload) >= 8:
                idx = struct.unpack_from("<I", payload, 4)[0]
                extra = f" [index={idx}]"
            if status != 0:
                raise RuntimeError(f"{label} rejected by watch: status={status} "
                                   f"({STATUS_NAMES.get(status, '?')}){extra}")
            return payload, extra


async def do_upload(entries, meta, args):
    if BleakClient is None:
        print(f"ERROR: bleak not available: {BLE_IMPORT_ERROR}")
        return 2
    addr = args.address or ADDRESS
    print(f"Target address: {addr}")
    device = None
    deadline = time.monotonic() + args.wait_minutes * 60.0 if args.wait_minutes > 0 else None
    pass_no = 0
    while True:
        pass_no += 1
        if deadline is not None:
            attempts, per = 1, min(args.scan_time, 5.0)
        else:
            attempts, per = args.scan_attempts, args.scan_time
        device = await find_watch(addr, attempts=attempts, per_attempt=per)
        if device:
            break
        if deadline is None or time.monotonic() >= deadline:
            break
        left = deadline - time.monotonic()
        print(f"  not found (pass {pass_no}); still waiting for watch... {left:.0f}s left", flush=True)
        await asyncio.sleep(2.0)
    if not device:
        print("DEVICE NOT FOUND. Wake the watch screen and turn OFF iPhone Bluetooth / close Da Fit, then retry.")
        return 3

    print(f"Connecting to {device.name!r} {device.address} ...", flush=True)
    client = None
    for conn_try in range(1, 4):
        try:
            client = BleakClient(device, timeout=25.0)
            await client.connect()
            if client.is_connected:
                break
        except Exception as e:
            print(f"  connect attempt {conn_try} failed: {type(e).__name__}: {e}", flush=True)
            try:
                if client is not None:
                    await client.disconnect()
            except Exception:
                pass
            client = None
            await asyncio.sleep(2.0)
    if client is None or not client.is_connected:
        print("ERROR: could not connect to watch")
        return 5
    try:
        mtu = int(getattr(client, "mtu_size", 23) or 23)
        max_value = min(mtu - 3, 244) if mtu > 23 else 20
        print(f"Connected={client.is_connected} negotiated MTU={mtu} ATT write limit={max_value}")
        data_char = client.services.get_characteristic(DATA_CHAR_UUID)
        if data_char is None:
            print("ERROR: SiFli data characteristic not found")
            return 4
        print(f"Data char handle={data_char.handle}")

        up = Uploader(client, data_char, max_value)
        await client.start_notify(data_char, up.on_notify)
        await asyncio.sleep(0.25)

        total_wrapped = meta["total_wrapped"]
        total_blocks = meta["total_flash_blocks"]
        print(f"\nPackage: {len(entries)} files, all_files_len={total_wrapped} B, "
              f"blocks={total_blocks} (x{FLASH_BLOCK} B)")

        # ---- START ----
        start_msg = build_start(total_wrapped)
        print(f"TX START type=0 phone_type=1 len={total_wrapped}")
        await up.send(start_msg, "START")
        rsp, extra = await up.expect(WF_START_RSP, "START_RSP")
        print(f"  <- START_RSP status=0{extra}")
        if len(rsp) >= 14:
            max_len, ver, blk_len, blk_left = struct.unpack_from("<HHHI", rsp, 4)
            if blk_len and blk_left and blk_left < total_blocks and blk_left < 10000:
                print(f"WARNING: blk_left={blk_left} < needed blocks={total_blocks}? "
                      f"(field interpretation may differ; continuing)")

        # ---- FILE_INFO ----
        info_msg = build_file_info(total_blocks)
        print(f"TX FILE_INFO blocks={total_blocks} ({info_msg.hex(' ')})")
        await up.send(info_msg, "FILE_INFO")
        await up.expect(WF_FILE_INFO_RSP, "FILE_INFO_RSP")
        print("  <- FILE_INFO_RSP status=0")

        # ---- per-file loop ----
        t0 = time.monotonic()
        files_done = 0
        data_chunks_done = 0
        for fi, e in enumerate(entries, 1):
            path_b = e["path"].encode("ascii")
            wrapped = e["wrapped"]
            await up.send(build_file_start(len(wrapped), path_b), "FILE_START")
            await up.expect(WF_FILE_START_RSP, f"FILE_START_RSP[{fi}]")
            chunks = list(split_chunks(wrapped, BLOCK_SIZE))
            ft0 = time.monotonic()
            for seq, chunk in chunks:
                await up.send(build_data(seq, chunk), "DATA")
                await up.expect(WF_DATA_RSP, f"DATA_RSP[{fi}:{seq}]")
                data_chunks_done += 1
            await up.send(build_file_end(), "FILE_END")
            await up.expect(WF_FILE_END_RSP, f"FILE_END_RSP[{fi}]")
            files_done = fi
            el = time.monotonic() - ft0
            print(f"  [{fi:2d}/{len(entries)}] {len(wrapped):7d} B {len(chunks):3d} chunks "
                  f"{el:5.2f}s {e['path']}", flush=True)

        # ---- END ----
        await up.send(build_finish(), "END 0x08")
        await up.expect(WF_FINISH_RSP, "END_RSP")
        dt = time.monotonic() - t0
        print(f"\nUPLOAD COMPLETE: {files_done} files, {data_chunks_done} DATA chunks, "
              f"{up.rx_count} notifications, {dt:.1f}s")
        print("Watch confirmed END_RSP status=0. Check the watch screen for the animated FPV face.")
        return 0
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass


async def do_scan():
    if BleakScanner is None:
        print(f"ERROR: bleak not available: {BLE_IMPORT_ERROR}")
        return 2
    devices, rows = await list_devices(10.0)
    print(f"Found {len(rows)} BLE device(s):")
    for addr, name, rssi in sorted(rows, key=lambda r: r[1]):
        mark = ""
        if addr.upper() == ADDRESS.upper() or any(h in name.upper() for h in NAME_HINTS):
            mark = "  <-- WATCH MATCH"
        print(f"  {addr}  {name!r}  rssi={rssi}{mark}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--stock", action="store_true", help="upload original 77-file stock face")
    ap.add_argument("--address", default=None)
    ap.add_argument("--scan-attempts", type=int, default=6)
    ap.add_argument("--scan-time", type=float, default=10.0)
    ap.add_argument("--wait-minutes", type=float, default=0.0,
                    help="keep scanning for the watch up to N minutes, then upload automatically")
    args = ap.parse_args()

    if args.scan:
        raise SystemExit(asyncio.run(do_scan()))

    if args.stock:
        entries, meta = assemble_stock()
        print(f"STOCK rollback package: {meta['file_count']} files, "
              f"{meta['total_wrapped']} B, blocks={meta['total_flash_blocks']}")
        if args.dry_run:
            for i, e in enumerate(entries):
                print(f"  {i:2d} {e['wrapped_len']:7d} blk={e['blocks']:2d} {e['path']}")
            return
        raise SystemExit(asyncio.run(do_upload(entries, meta, args)))

    entries, meta = assemble(check=True)
    # attach wrapped bytes for upload from the assembled file dicts
    entries = [{
        "path": e["path"], "wrapped": e["wrapped"], "wrapped_len": e["wrapped_len"],
        "blocks": e["blocks"], "raw_len": e["raw_len"],
    } for e in entries]
    print(f"FPV package: files={meta['file_count']} raw={meta['total_raw']} B "
          f"wrapped={meta['total_wrapped']} B blocks={meta['total_flash_blocks']} "
          f"data_msgs={meta['total_data_messages']}")
    if args.dry_run:
        print("START msg:", build_start(meta["total_wrapped"]).hex(" "))
        print("FILE_INFO msg:", build_file_info(meta["total_flash_blocks"]).hex(" "))
        e0 = entries[0]
        print("First FILE_START:", build_file_start(e0["wrapped_len"], e0["path"].encode()).hex(" ")[:120], "...")
        print("Last file:", entries[-1]["wrapped_len"], entries[-1]["path"])
        # sanity: reconstruct the data phase
        chunks_total = sum(len(list(split_chunks(e["wrapped"]))) for e in entries)
        print(f"Chunks total: {chunks_total}")
        return
    raise SystemExit(asyncio.run(do_upload(entries, meta, args)))


if __name__ == "__main__":
    main()
