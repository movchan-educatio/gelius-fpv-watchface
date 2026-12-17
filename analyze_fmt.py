from pathlib import Path
import struct
p=Path("capture_analysis/moy_user_bg.bin")
f=p.read_bytes()
print(len(f))
for i in range(0, 0x140, 16):
    c=f[i:i+16]
    print(f"{i:06x}  {c.hex(' '):<47}  {''.join(chr(x) if 32<=x<127 else '.' for x in c)}")
print("--- table area 0x18..0x200 as u32 BE")
for i in range(24, 512, 16):
    row=struct.unpack_from(">4I", f, i)
    print(f"{i:06x}  "+"  ".join(f"{x:10d}" for x in row))
print("--- 0x1ec..0x300")
for i in range(0x1ec, 0x300, 16):
    c=f[i:i+16]
    print(f"{i:06x}  {c.hex(' '):<47}  {''.join(chr(x) if 32<=x<127 else '.' for x in c)}")
