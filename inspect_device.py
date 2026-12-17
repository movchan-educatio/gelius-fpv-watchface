import asyncio, sys
from bleak import BleakClient, BleakScanner

ADDR = sys.argv[1] if len(sys.argv) > 1 else "6B:B5:4D:E6:D8:F9"

async def main():
    print(f"Connecting to {ADDR} ...")
    async with BleakClient(ADDR, timeout=15.0) as c:
        print("connected:", c.is_connected)
        for s in c.services:
            print(f"\nSERVICE {s.uuid}  {s.description}")
            for ch in s.characteristics:
                props = ",".join(ch.properties)
                print(f"  CHAR {ch.uuid}  props={props}  handle={ch.handle}")
        # Device Information Service
        for uuid, label in [
            ("00002a29-0000-1000-8000-00805f9b34fb", "Manufacturer"),
            ("00002a24-0000-1000-8000-00805f9b34fb", "Model"),
            ("00002a25-0000-1000-8000-00805f9b34fb", "Serial"),
            ("00002a26-0000-1000-8000-00805f9b34fb", "Firmware"),
            ("00002a27-0000-1000-8000-00805f9b34fb", "Hardware"),
            ("00002a28-0000-1000-8000-00805f9b34fb", "Software"),
        ]:
            try:
                v = await c.read_gatt_char(uuid)
                print(f"{label}: {v!r}  ({v.decode('utf-8', 'replace')})")
            except Exception as e:
                print(f"{label}: <{type(e).__name__}: {e}>")

asyncio.run(main())
