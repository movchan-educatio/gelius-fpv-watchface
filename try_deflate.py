from pathlib import Path
import struct, zlib
f=Path("capture_analysis/moy_user_bg.bin").read_bytes()
n=117
offs=[struct.unpack_from(">I",f,24+4*k)[0] for k in range(n)]
starts=[492]+offs
ends=offs+[len(f)]
chunks=[f[a:b] for a,b in zip(starts,ends)]
for skip in (0,2,4,6,8):
    ok=0; errs={}; total=0
    for i,c in enumerate(chunks):
        d=zlib.decompressobj(-15)
        try:
            out=d.decompress(c[skip:])
            if d.eof:
                ok+=1; total+=len(out)
            else:
                errs.setdefault('noeof',0); errs['noeof']+=1
        except Exception as e:
            errs.setdefault(str(e),0); errs[str(e)]+=1
    print("raw skip",skip,"ok",ok,"total",total,"errs",dict(list(errs.items())[:5]))
# detailed first few at skip4
for i in (0,1,2,3,14,15,116):
    for skip in (4,):
        c=chunks[i]; d=zlib.decompressobj(-15)
        try:
            out=d.decompress(c[skip:])
            print(i,"skip",skip,"out",len(out),"eof",d.eof,"unused",len(d.unused_data),"tail",len(d.unconsumed_tail), "first", out[:32].hex(' '))
        except Exception as e:
            print(i,"skip",skip,"ERR",e)
# check crc/adler hypotheses on header value 0x00032907
target=struct.unpack_from(">I",f,4)[0]
print("target",target,hex(target))
print("crc32 full",hex(zlib.crc32(f)), "adler full",hex(zlib.adler32(f)))
for a in (0,2,4,8,9,16,20,24,492,628):
    print(a, hex(zlib.crc32(f[a:])), hex(zlib.adler32(f[a:])))
