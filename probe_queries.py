import asyncio, sys
from bleak import BleakClient

ADDR = sys.argv[1] if len(sys.argv) > 1 else "F3:09:05:07:F2:AD"
FULL = lambda s: s if len(s) > 8 else f"0000{s}-0000-1000-8000-00805f9b34fb"
CTRL = FULL("fee2")
NOTIFY = FULL("fee3")

# All read-only query opcodes from Gadgetbridge MoyoungConstants / existing probes.
QUERIES = [
    ("display watch face (0x29)", bytes.fromhex("fe ea 20 05 29")),
    ("device version (0x2e)", bytes.fromhex("fe ea 20 05 2e")),
    ("supported watch faces (0x84)", bytes.fromhex("fe ea 20 05 84")),
    ("watch face layout (0x39)", bytes.fromhex("fe ea 20 05 39")),
    ("sedentary reminder (0x2d)", bytes.fromhex("fe ea 20 05 2d")),
]

async def main():
    replies = []
    async with BleakClient(ADDR, timeout=20.0) as c:
        print("connected:", c.is_connected)
        await c.start_notify(NOTIFY, lambda s, d: replies.append(bytes(d)))
        for label, pkt in QUERIES:
            replies.clear()
            print(f"\n-> {label}: {pkt.hex(' ')}", flush=True)
            await c.write_gatt_char(CTRL, pkt, response=False)
            await asyncio.sleep(2.0)
            if not replies:
                print("   NO REPLY on FEE3 (timeout 2s)")
            for r in replies:
                print(f"   <= ({len(r)}) {r.hex(' ')}")
                if len(r) >= 5:
                    print(f"      opcode=0x{r[4]:02x} payload({len(r)-5})={r[5:].hex(' ')}")

asyncio.run(main())
