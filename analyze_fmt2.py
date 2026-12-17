from pathlib import Path
import struct, collections, math, zlib
f=Path("capture_analysis/moy_user_bg.bin").read_bytes()
n=117
offs=[struct.unpack_from(">I",f,24+4*k)[0] for k in range(n)]
# include candidate pre-chunk at 492
starts=[492]+offs
ends=offs+[len(f)]
chunks=[f[a:b] for a,b in zip(starts,ends)]
print("chunk lens:", [len(c) for c in chunks[:20]], "min", min(len(c) for c in chunks), "max", max(len(c) for c in chunks))
def ent(b):
    if not b: return 0
    c=collections.Counter(b); n=len(b)
    return -sum(v/n*math.log2(v/n) for v in c.values())
print("entropies:", [round(ent(c),2) for c in chunks[:16]], "last", round(ent(chunks[-1]),2))
# how frequent are certain 4-byte prefixes at chunk[8:12] or [12:16]?
for pos in (0,4,8,12,16):
    c=collections.Counter(chunk[pos:pos+4] for chunk in chunks if len(chunk)>=pos+4)
    print(pos, [(k.hex(),v) for k,v in c.most_common(4)])
# position of "1c c0 e5 f6"
for needle in (bytes.fromhex("1cc0e5f6"), bytes.fromhex("7470b95d6e")):
    hits=[i for i in range(len(f)) if f.startswith(needle,i)]
    print(needle.hex(), "hits", len(hits), hits[:30])
    rel=collections.Counter()
    for i in hits:
        # find containing chunk
        import bisect
        j=bisect.bisect_right(starts,i)-1
        rel[(j,i-starts[j])]+=1
    print(list(rel.items())[:20])
# quick dump chunks 2,14,15
for idx in (0,1,2,3,14,15,116):
    c=chunks[idx]; print(f"== chunk[{idx}] len={len(c)}")
    for i in range(0,min(len(c),96),16):
        print(f"  {i:04x}  {c[i:i+16].hex(' ')}")
