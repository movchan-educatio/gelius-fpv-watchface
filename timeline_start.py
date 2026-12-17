import struct, glob, collections, datetime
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
    if l2: frames.append((t,l2))
def u16(b,o=0): return struct.unpack_from("<H",b,o)[0]
def HMS(t): return datetime.datetime.fromtimestamp(t).strftime("%H:%M:%S.%f")[:-3]
# timeline of key op codes around start of 0x12 writes
idx=[i for i,(t,l2) in enumerate(frames) if l2[0]==0x52 and u16(l2,1)==0x12]
start=idx[0]
print("first 0x12 write frame index", start, "time", HMS(frames[start][0]))
print("\n=== frames around first 0x12 write ===")
for i in range(max(0,start-25), start+40):
    t,l2=frames[i]; op=l2[0]; dr="->" if op in (0x52,0x12,0x02,0x04,0x06,0x08,0x0a,0x10,0x16,0x18) else "<-"
    body=l2[3:] if op in (0x52,0x12,0x1b,0x1d) else l2[1:]
    h=u16(l2,1) if op in (0x52,0x12,0x1b,0x1d) else None
    extra=f" h=0x{h:04x}" if h is not None else ""
    print(f"{i:4d} {HMS(t)} {dr} op=0x{op:02x}{extra} len={len(l2):3d} {l2[:50].hex(' ')}")
