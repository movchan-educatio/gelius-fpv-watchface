import struct, glob, collections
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
def u16(b,o): return struct.unpack_from("<H",b,o)[0]
def uuid_str(b):
    if len(b)==2: return f"0x{u16(b,0):04x}"
    if len(b)==16: return "LEUUID:"+b.hex(" ")
    return b.hex(" ")
for t,dr,l2 in frames:
    if dr!="S": continue
    op=l2[0]
    if op==0x11:
        ln=l2[1]
        for o in range(2,len(l2)-ln+1,ln):
            print(f"SVC {u16(l2,o):04x}-{u16(l2,o+2):04x} uuid={uuid_str(l2[o+4:o+ln])}")
    elif op==0x09:
        ln=l2[1]
        for o in range(2,len(l2)-ln+1,ln):
            hnd=u16(l2,o); val=l2[o+2:o+ln]
            if len(val)>=5:
                print(f"  CHAR decl=0x{hnd:04x} props=0x{val[0]:02x} vh=0x{u16(val,1):04x} uuid={uuid_str(val[3:])}")
            else:
                print(f"  CHAR decl=0x{hnd:04x} val={val.hex(' ')}")
