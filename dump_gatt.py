import asyncio, sys
from bleak import BleakClient

ADDR = sys.argv[1] if len(sys.argv) > 1 else "F3:09:05:07:F2:AD"

async def main():
    async with BleakClient(ADDR, timeout=20.0) as c:
        print("connected:", c.is_connected, "mtu:", getattr(c, "mtu_size", "?"))
        for s in c.services:
            print(f"service {s.uuid}  ({s.description})")
            for ch in s.characteristics:
                props = ",".join(ch.properties)
                print(f"    char {ch.uuid}  [{props}]")
        uuids = {str(ch.uuid).lower() for s in c.services for ch in s.characteristics}
        print("\nchecks:")
        print("  0x180A (Device Info):", any(u.startswith("0000180a-") for u in uuids))
        print("  0xFEE6 (MoYoung data):", "0000fee6-0000-1000-8000-00805f9b34fb" in uuids)
        print("  MOYOUNG-V2 service/manufacturer: unavailable (no 0x180A)")

asyncio.run(main())
