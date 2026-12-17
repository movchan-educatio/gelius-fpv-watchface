import re
from pathlib import Path
p=Path("bt_capture/sysdiagnose_2026.12.16_19-57-19+0200_iPhone-OS_iPhone_24A446/logs/Bluetooth/bluetoothd-hci-latest.pklg")
b=p.read_bytes()
print(len(b))
# find ascii runs >= 4
runs=[(m.start(), m.group().decode('latin1')) for m in re.finditer(rb"[\x20-\x7e]{4,}", b)]
print("n runs", len(runs))
kw=re.compile(r"images_fs|watch|face|\.bin|\.zip|dafit|crrepa|/mnt|/data|/sdcard|moy_|dynamic|gallery|dial|theme|ota|OTA|update|\.png|\.jpg|\.gif|\.json|\.e?zip", re.I)
for off,s in runs:
    if kw.search(s):
        print(hex(off), repr(s[:200]))
