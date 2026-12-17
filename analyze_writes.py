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
w=[(t,l2[3:]) for t,l2 in frames if l2[0]==0x52 and u16(l2,1)==0x12]
print("n writes", len(w))
print("write value length distribution:", collections.Counter(len(v) for _,v in w).most_common(12))
print("\nfirst 14 write payloads (len, first 24 bytes, ascii):")
for i,(t,v) in enumerate(w[:14]):
    print(f"#{i:3d} {HMS(t)} len={len(v):3d} {v[:24].hex(' '):<50} {''.join(chr(c) if 32<=c<127 else '.' for c in v[:24])}")
print("\nwrites #14..#30 first 12 bytes:")
for i,(t,v) in enumerate(w[14:30], start=14):
    print(f"#{i:3d} {HMS(t)} len={len(v):3d} {v[:12].hex(' ')}")
print("\nlast 12 writes:")
for i,(t,v) in enumerate(w[-12:], start=len(w)-12):
    print(f"#{i:3d} {HMS(t)} len={len(v):3d} {v[:24].hex(' '):<50} {''.join(chr(c) if 32<=c<127 else '.' for c in v[:24])}")
# notifications on 0x12
n=[(t,l2[3:]) for t,l2 in frames if l2[0]==0x1b and u16(l2,1)==0x12]
print("\nnotifications on 0x12:", len(n))
for i,(t,v) in enumerate(n[:20]):
    print(f"N{i:3d} {HMS(t)} len={len(v):3d} {v.hex(' ')}")
print("...")
for i,(t,v) in enumerate(n[-8:], start=len(n)-8):
    print(f"N{i:3d} {HMS(t)} len={len(v):3d} {v.hex(' ')}")
# group notifications by len and prefix
print("notif len dist:", collections.Counter(len(v) for _,v in n))
pref=collections.Counter(v[:8].hex(" ") for _,v in n)
print("notif prefixes:", pref.most_common(15))
