import asyncio, struct, sys
sys.path.insert(0, ".")
from bleak import BleakScanner, BleakClient
import upload_moy_bg as u

SIZES = [4, 1024, 4096, 8192, 10124, 16384, 32768, 65536, 131072, 207120, 313856]

async def one(dev, size):
    ev = asyncio.Queue()
    async with BleakClient(dev) as c:
        dc = c.services.get_characteristic(u.DATA_CHAR_UUID)
        await c.start_notify(dc, lambda s, d: ev.put_nowait(bytes(d)))
        await asyncio.sleep(0.25)
        segs = u.serial_segments(u.build_ctrl0(size), 244)
        for seg in segs:
            await c.write_gatt_char(dc, seg, response=False)
        raw = None
        try:
            raw = await asyncio.wait_for(ev.get(), timeout=5)
        except asyncio.TimeoutError:
            pass
        try:
            await c.stop_notify(dc)
        except Exception:
            pass
    if raw is None: return "no response"
    if raw[:2] == b"\x04\x00":
        ln = struct.unpack_from("<H", raw, 2)[0]; pl = raw[4:4+ln]
        cmd, status = struct.unpack_from("<HH", pl, 0)
        extra = pl[4:].hex(" ")
        if len(pl) == 6:
            return f"6-byte rsp cmd={cmd} status={status} ({u.STATUS_NAMES.get(status,'?')}) extra={extra}"
        if len(pl) == 14:
            maxlen, ver, blklen, blkleft = struct.unpack_from("<HHHI", pl, 4)
            return f"14-byte rsp cmd={cmd} status={status} maxlen={maxlen} ver={ver} blklen={blklen} blkleft={blkleft}"
        return f"len={len(pl)} cmd={cmd} status={status} raw={raw.hex(' ')}"
    return "raw " + raw.hex(" ")

async def main():
    dev = None
    for _ in range(4):
        for d in await BleakScanner.discover(timeout=15.0):
            if d.address.upper() == u.ADDRESS.upper(): dev = d; break
        if dev: break
    if not dev: print("not found"); return
    print("found", dev.name, dev.address)
    for size in SIZES:
        try:
            r = await one(dev, size)
        except Exception as e:
            r = f"ERR {type(e).__name__}: {e}"
        print(f"all_files_len={size:7d} -> {r}", flush=True)
        await asyncio.sleep(1.0)
asyncio.run(main())
