import struct
f=open("capture_analysis/moy_user_bg.bin","rb").read()
offs=[struct.unpack_from(">I",f,24+4*k)[0] for k in range(117)]
print("first offs:", offs[:8], "last:", offs[-3:])
ends=offs[1:]+[len(f)]
for k,(o,e) in enumerate(zip(offs,ends)):
    if k<24 or k>=len(offs)-8:
        print(f"#{k:3d} off={o:6d} len={e-o:4d} head={f[o:o+16].hex(' ')} tail={f[e-8:e].hex(' ')}")
# frequency of 4-byte prefixes
import collections
c=collections.Counter(f[o:o+4] for o in offs)
print("common 4-byte prefixes at chunk starts:", [(k.hex(),v) for k,v in c.most_common(8)])
c2=collections.Counter(f[o+4:o+9] for o in offs)
print("common bytes 4..9 at chunk starts:", [(k.hex(),v) for k,v in c2.most_common(8)])
# what's between table end 492 and first offset 628?
mid=f[492:628]
print("mid 492..628 len", len(mid), "hex", mid.hex(" "))
