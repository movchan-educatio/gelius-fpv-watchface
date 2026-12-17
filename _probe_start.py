import asyncio, struct, sys
sys.path.insert(0, ".")
from bleak import BleakScanner, BleakClient
import upload_moy_bg as u

async def main():
    print("scanning...")
    dev = None
    for i in range(3):
        for d in await BleakScanner.discover(timeout=15.0):
            if d.address.upper() == u.ADDRESS.upper(): dev = d; break
        if dev: break
    if not dev: print("not found"); return
    print("found", dev.name, dev.address)
    ev = asyncio.Queue()
    async with BleakClient(dev) as c:
        dc = c.services.get_characteristic(u.DATA_CHAR_UUID)
        await c.start_notify(dc, lambda s, d: ev.put_nowait(bytes(d)))
        await asyncio.sleep(0.2)
        msg = u.build_ctrl0(10124)
        for seg in u.serial_segments(msg, 244):
            await c.write_gatt_char(dc, seg, response=False)
        print("TX", u.serial_segments(msg,244)[0].hex(" "))
        try:
            raw = await asyncio.wait_for(ev.get(), timeout=8)
        except asyncio.TimeoutError:
            print("no response"); return
        print("RX", raw.hex(" "))
        if raw[:2] == b"\x04\x00":
            ln = struct.unpack_from("<H", raw, 2)[0]; pl = raw[4:4+ln]
            print("msg", struct.unpack_from("<H", pl, 0)[0], "payload", pl.hex(" "))
        await c.stop_notify(dc)
asyncio.run(main())
