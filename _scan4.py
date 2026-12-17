import asyncio
from bleak import BleakScanner
async def main():
    print("Scanning 30s... keep watch awake (touch screen/charger)")
    devices = await BleakScanner.discover(timeout=30.0)
    found=False
    for d in devices:
        print(f"  {d.address}  {d.name}")
        if d.address.upper()=='F3:09:05:07:F2:AD': found=True
    if not found: print("GP-SW010 NOT FOUND in this window")
asyncio.run(main())
