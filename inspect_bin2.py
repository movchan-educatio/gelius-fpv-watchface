import struct
f=open("capture_analysis/moy_user_bg.bin","rb").read()
print("bytes 468..680:")
for i in range(468,680,16):
    c=f[i:i+16]; print(f"{i:04x}  {c.hex(' '):<47}  {''.join(chr(x) if 32<=x<127 else '.' for x in c)}")
print("\nheader 0..24 as BE u16/u32:")
for i in range(0,24,2): print(i, f[i:i+2].hex(), struct.unpack_from(">H",f,i)[0], "LE", struct.unpack_from("<H",f,i)[0])
