import asyncio
from bleak import BleakScanner

async def main():
    print("Scanning BLE for 15s...")
    devices = await BleakScanner.discover(timeout=15.0, return_adv=True)
    rows = []
    for addr, (dev, adv) in devices.items():
        name = (adv.local_name or dev.name or "").strip()
        rows.append((addr, name, adv.rssi, list(adv.service_uuids or []), adv.manufacturer_data))
    rows.sort(key=lambda r: r[2], reverse=True)
    print(f"\nFound {len(rows)} BLE devices:")
    for addr, name, rssi, uuids, mfr in rows:
        print(f"{rssi:>4} dBm  {addr}  {name!r}")
        if uuids:
            print(f"          services: {[u[:8] for u in uuids]}")
        if mfr:
            print(f"          mfr: { {hex(k): v.hex() for k, v in mfr.items()} }")

asyncio.run(main())
