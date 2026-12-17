import asyncio, sys, time
from bleak import BleakClient

ADDR = sys.argv[1] if len(sys.argv) > 1 else "F3:09:05:07:F2:AD"
FULL = lambda s: s if len(s) > 8 else f"0000{s}-0000-1000-8000-00805f9b34fb"
CTRL = FULL("fee2")
NOTIFY = [
    FULL("fee3"), FULL("fee1"), FULL("fee7"), FULL("feef"),
    "00000000-0000-0200-6473-5f696c666973",
    FULL("2a19"),
]
QUERIES = [
    ("current face (29)", bytes.fromhex("fe ea 20 05 29")),
    ("face size (39)", bytes.fromhex("fe ea 20 05 39")),
    ("face info (b4 10)", bytes.fromhex("fe ea 20 06 b4 10")),
    ("device info? (2d)", bytes.fromhex("fe ea 20 05 2d")),
]

async def main():
    events = []
    def mk(tag):
        def cb(sender, data):
            b = bytes(data)
            print(f"  NOTIFY {tag}: {b.hex(' ')}  ({b!r})", flush=True)
            events.append((tag, b))
        return cb

    async with BleakClient(ADDR, timeout=20.0) as c:
        print("connected:", c.is_connected)
        for u in NOTIFY:
            try:
                await c.start_notify(u, mk(u[:8] if "-0000-" in u else u))
                print("subscribed", u)
            except Exception as e:
                print("subscribe failed", u, type(e).__name__, e)
        for label, pkt in QUERIES:
            print(f"\n-> {label}: {pkt.hex(' ')}", flush=True)
            await c.write_gatt_char(CTRL, pkt, response=False)
            await asyncio.sleep(2.5)
        print(f"\nGot {len(events)} notify packets total.")
        # re-read value chars after the queries
        for u in (FULL("fee1"), FULL("fee4"), FULL("fec9")):
            try:
                v = bytes(await c.read_gatt_char(u))
                print(f"read {u}: {v.hex(' ')}")
            except Exception as e:
                print(f"read {u}: <{type(e).__name__}: {e}>")

asyncio.run(main())
