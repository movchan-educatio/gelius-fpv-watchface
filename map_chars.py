import struct, glob, collections, datetime
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d = open(p,"rb").read(); recs=[]; pos=0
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
def u16(b,o=0): return struct.unpack_from("<H",b,o)[0]
print("=== Characteristic declarations (server op 0x09) ===")
for i,(t,dr,l2) in enumerate(frames):
    if dr=="S" and l2[0]==0x09:
        ln=l2[1]
        for o in range(2,len(l2),ln):
            hnd=u16(l2,o); val=l2[o+2:o+ln]
            if len(val)!=5: continue
            props=val[0]; vh=u16(val,1); uu=val[3:5]
            uuid = f"0x{u16(uu):04x}" if u16(uu)>=0x1000 or u16(uu)<0x0100 else f"0x{u16(uu):04x}"
            print(f"  decl=0x{hnd:04x} props=0x{props:02x} value_handle=0x{vh:04x} uuid={uuid} raw={uu.hex(' ')}")
