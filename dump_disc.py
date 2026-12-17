import struct, glob
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d=open(p,"rb").read(); recs=[]; pos=0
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
    if l2: frames.append((t,"C" if typ==2 else "S",l2))
def u16(b,o): return struct.unpack_from("<H",b,o)[0]
for i,(t,dr,l2) in enumerate(frames[:300]):
    op=l2[0]
    if op==0x1b and u16(l2,1)==0x27: continue  # skip accel spam
    if op in (0x52,0x13) and dr=="C": pass
    print(f"{i:4d} {dr} op=0x{op:02x} len={len(l2):3d} {l2[:80].hex(' ')}")
