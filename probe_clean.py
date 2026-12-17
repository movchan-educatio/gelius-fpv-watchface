import asyncio, sys
from bleak import BleakClient

ADDR = sys.argv[1] if len(sys.argv) > 1 else "F3:09:05:07:F2:AD"
FULL = lambda s: s if len(s) > 8 else f"0000{s}-0000-1000-8000-00805f9b34fb"
CTRL = FULL("fee2")
NOTIFY = FULL("fee3")
SIFLI_DATA = "00000000-0000-0200-6473-5f696c666973"

QUERIES = [
    ("current face slot (29)", bytes.fromhex("fe ea 20 05 29")),
    ("screen/face info (39)", bytes.fromhex("fe ea 20 05 39")),
    ("face info (b4 10)", bytes.fromhex("fe ea 20 06 b4 10")),
    ("device info (2d)", bytes.fromhex("fe ea 20 05 2d")),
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
                print("   NO REPLY on FEE3")
            for r in replies:
                print(f"   <= {r.hex(' ')}")
                if len(r) >= 5:
                    op = r[4]
                    payload = r[5:]
                    print(f"      opcode=0x{op:02x} total_len={len(r)} payload_len={len(payload)} payload={payload.hex(' ')}")
        try:
            v = bytes(await c.read_gatt_char(SIFLI_DATA))
            print(f"\nSiFli data char read: {v.hex(' ')}")
        except Exception as e:
            print("SiFli data read failed:", e)

asyncio.run(main())
