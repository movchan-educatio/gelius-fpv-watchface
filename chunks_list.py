from pathlib import Path
import struct, collections
f=Path("capture_analysis/moy_user_bg.bin").read_bytes()
offs=[struct.unpack_from(">I",f,24+4*k)[0] for k in range(117)]
starts=[492]+offs; ends=offs+[len(f)]
chunks=[f[a:b] for a,b in zip(starts,ends)]
for i,c in enumerate(chunks):
    print(f"{i:3d} len={len(c):4d} {c[:16].hex(' ')}")
