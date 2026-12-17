import asyncio
from bleak import BleakScanner
async def main():
    print("Scanning 45s for GP-SW010... KEEP WATCH SCREEN ON (tap it periodically)")
    devices = await BleakScanner.discover(timeout=45.0)
    found=False
    for d in devices:
        print(f"  {d.address}  {d.name}")
        if d.address.upper()=='F3:09:05:07:F2:AD': found=True; print(">>> FOUND GP-SW010")
    if not found: print(">>> GP-SW010 NOT FOUND")
asyncio.run(main())
