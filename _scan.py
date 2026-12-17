import asyncio
from bleak import BleakScanner
async def main():
    print("Scanning 15s for any BLE device...")
    devices = await BleakScanner.discover(timeout=15.0)
    for d in devices:
        print(f"  {d.address}  {d.name}")
asyncio.run(main())
