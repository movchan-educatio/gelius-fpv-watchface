import asyncio
from bleak import BleakScanner
async def main():
    print("Scanning 20s for GP-SW010...")
    devices = await BleakScanner.discover(timeout=20.0)
    for d in devices:
        print(f"  {d.address}  {d.name}")
asyncio.run(main())
