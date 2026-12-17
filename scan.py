import asyncio
from bleak import BleakScanner

TARGET_HINTS = ("gp-sw010", "amazwatch", "gelius", "gt3", "dafit", "da fit", "moyoung")

async def main():
    print("Scanning BLE for 12s...")
    devices = await BleakScanner.discover(timeout=12.0, return_adv=True)
    rows = []
    for addr, (dev, adv) in devices.items():
        name = (adv.local_name or dev.name or "").strip()
        uuids = [str(u) for u in (adv.service_uuids or [])]
        rows.append((addr, name, adv.rssi, uuids))
    rows.sort(key=lambda r: r[2], reverse=True)
    print(f"\nFound {len(rows)} BLE devices:")
    for addr, name, rssi, uuids in rows:
        mark = "  <== TARGET?" if any(h in name.lower() for h in TARGET_HINTS) else ""
        print(f"{rssi:>4} dBm  {addr}  {name!r}  services={uuids}{mark}")
    print("\nAll named devices:")
    for addr, name, rssi, uuids in rows:
        if name:
            print(f"  {name} [{addr}] {rssi} dBm")

asyncio.run(main())
