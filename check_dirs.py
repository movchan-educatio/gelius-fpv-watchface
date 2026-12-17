import struct, glob, collections
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d = open(p, "rb").read(); recs=[]; pos=0
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]; rec=d[pos+4:pos+4+ln]
    sec,usec=struct.unpack_from(">II",rec,0); recs.append((sec+usec/1e6,rec[8],rec[9:])); pos+=4+ln
frames=[]
for t,typ,pl in recs:
    if typ not in (2,3): continue
    h=int.from_bytes(pl[0:2],"little")&0xfff; ln=int.from_bytes(pl[2:4],"little"); body=pl[4:4+ln]
    if h!=74 or len(body)<5: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if not l2: continue
    frames.append((t,typ,l2))
c=collections.Counter()
for t,typ,l2 in frames:
    op=l2[0]
    h=struct.unpack_from("<H",l2,1)[0] if op in (0x52,0x12,0x1b,0x1d,0x0a) else None
    c[(typ,op,h)]+=1
for (typ,op,h),n in sorted(c.items(), key=lambda x:(x[0][0], -x[1])):
    if n>=2 or typ==3:
        print(f"typ={typ} op=0x{op:02x} handle={('0x%04x'%h) if h is not None else '-':6} n={n}")
print("\nfirst 25 frames:")
for t,typ,l2 in frames[:25]:
    print(f"{typ} op=0x{l2[0]:02x} len={len(l2):3d} {l2.hex(' ')[:100]}")
# find writes to handle 0x1d and print neighbors
idx=[i for i,(t,typ,l2) in enumerate(frames) if l2[0]==0x52 and struct.unpack_from("<H",l2,1)[0]==0x1d]
print("\nhandle 0x1d writes:", len(idx), "first at", idx[:3])
for i in idx[:2]:
    print("--- around frame", i)
    for t,typ,l2 in frames[max(0,i-2):i+4]:
        print(f"{typ} op=0x{l2[0]:02x} {l2.hex(' ')[:110]}")
# find handle 0x12 big writes
big=[(i,len(l2),typ) for i,(t,typ,l2) in enumerate(frames) if l2[0] in (0x52,0x1b) and struct.unpack_from("<H",l2,1)[0]==0x12 and len(l2)>50]
print("\nbig handle 0x12 frames:", len(big), big[:5])
for i,_,_ in big[:2]:
    print("--- around frame", i)
    for t,typ,l2 in frames[max(0,i-2):i+2]:
        print(f"typ={typ} op=0x{l2[0]:02x} len={len(l2)} {l2[:50].hex(' ')}")
