import asyncio, sys
from bleak import BleakClient

ADDR = sys.argv[1] if len(sys.argv) > 1 else "F3:09:05:07:F2:AD"

READABLE = [
    ("2a00", "Device Name"),
    ("2a01", "Appearance"),
    ("2aa6", "Central Address Resolution?"),
    ("2ac9", "Resolvable Private Address Only?"),
    ("00000000-0000-0100-6473-5f696c666973", "SiFli SD ctrl (read)"),
    ("00000000-0000-0200-6473-5f696c666973", "SiFli SD data (read)"),
    ("2a19", "Battery Level"),
    ("fee1", "FEE1 (notify,read)"),
    ("fee4", "FEE4 (read)"),
    ("2a38", "Body Sensor Location"),
    ("fea1", "FEA1 (Tencent/notify,read)"),
    ("fec9", "FEC9 (Tencent/read)"),
]

def full(u):
    if len(u) == 4:
        return f"0000{u}-0000-1000-8000-00805f9b34fb"
    return u

async def main():
    async with BleakClient(ADDR, timeout=20.0) as c:
        print("connected:", c.is_connected)
        print("mtu:", getattr(c, "mtu_size", "?"))
        for u, label in READABLE:
            try:
                v = bytes(await c.read_gatt_char(full(u)))
                printable = "".join(chr(b) if 32 <= b < 127 else "." for b in v)
                print(f"{label:34s} {full(u)}: len={len(v)} hex={v.hex(' ')} ascii={printable!r}")
            except Exception as e:
                print(f"{label:34s} {full(u)}: <{type(e).__name__}: {e}>")

asyncio.run(main())
