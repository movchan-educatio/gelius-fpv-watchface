import asyncio
from bleak import BleakScanner
async def main():
    print("Scanning 25s for GP-SW010...")
    devices = await BleakScanner.discover(timeout=25.0)
    for d in devices:
        print(f"  {d.address}  {d.name}")
        if d.address.upper()=='F3:09:05:07:F2:AD': print(">>> FOUND GP-SW010")
asyncio.run(main())
