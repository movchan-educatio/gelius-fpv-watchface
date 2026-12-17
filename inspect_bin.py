import struct, collections
f=open("capture_analysis/moy_user_bg.bin","rb").read()
print("size", len(f))
print("first 256 bytes:")
for i in range(0,256,16):
    c=f[i:i+16]; print(f"{i:04x}  {c.hex(' '):<47}  {''.join(chr(x) if 32<=x<127 else '.' for x in c)}")
# BE u32 from offset 24 while increasing and < len
offs=[]; i=24
while i+4<=len(f):
    v=struct.unpack_from(">I",f,i)[0]
    if not offs or v>offs[-1]:
        if v < len(f)+100000:
            offs.append(v); i+=4
        else: break
    else: break
print("BE u32 table at 24: count", len(offs), "first", offs[:6], "last", offs[-6:], "end pos", i)
print("table bytes end pos", i, "hex at end:", f[i:i+32].hex(" "))
print("entries monotonic:", all(offs[k]<offs[k+1] for k in range(len(offs)-1)))
print("diffs first 20:", [offs[k+1]-offs[k] for k in range(min(20,len(offs)-1))])
print("diffs tail 20:", [offs[k+1]-offs[k] for k in range(max(0,len(offs)-21),len(offs)-1)])
print("bytes 16..32:", f[16:32].hex(" "))
# what's at first offset?
for o in offs[:3]:
    print(f"@{o}: {f[o:o+64].hex(' ')}")
# tail region around last offsets
for o in offs[-3:]:
    print(f"@{o}: {f[o:o+48].hex(' ')}")
print("tail of file:", f[-48:].hex(" "))
