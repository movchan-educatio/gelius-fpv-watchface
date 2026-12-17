import re, struct, zlib
s=open("capture_analysis/stream_0x12.bin","rb").read()
print("len", len(s))
# printable ascii strings >=4
strs=[(m.start(), m.group().decode("ascii","replace")) for m in re.finditer(rb"[\x20-\x7e]{4,}", s)]
print("ascii strings:", len(strs))
for o,st in strs[:80]:
    print(f"  @{o:7d} {st[:100]}")
print("\nfirst 400 bytes hex:")
for i in range(0, 400, 16):
    chunk=s[i:i+16]
    print(f"{i:06x}  {chunk.hex(' '):<47}  {''.join(chr(c) if 32<=c<127 else '.' for c in chunk)}")
# magic search
for magic,name in [(b"PK\x03\x04","ZIP"),(b"\x1f\x8b","gzip"),(b"\x78\x9c","zlib"),(b"BM","bmp"),(b"\x89PNG","png"),(b"JFIF","jpeg"),(b"RIFF","riff"),(b"SFBW","SFBW"),(b"sflb","sflb"),(b"\x00\x00\x00\x00","zeros")]:
    idx=[m.start() for m in re.finditer(re.escape(magic), s)]
    print(name, len(idx), idx[:10])
