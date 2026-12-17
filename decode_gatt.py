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
    if not l2: continue
    frames.append((t,"C" if typ==2 else "S",l2))
def u16(b,o): return struct.unpack_from("<H",b,o)[0]
def uuid_str(b):
    if len(b)==2:
        v=u16(b,0); return f"0x{v:04x}"
    if len(b)==16: return b.hex(" ")
    return b.hex(" ")
# map read responses
read_handles={}
for t,dr,l2 in frames:
    if dr=="C" and l2[0]==0x0a: read_handles[len(read_handles)] = u16(l2,1)
print("GATT discovery decoded:")
for t,dr,l2 in frames:
    if dr!="S": continue
    op=l2[0]
    if op==0x11: # read by group type response
        ln=l2[1]
        for o in range(2,len(l2),ln):
            if o+ln>len(l2): break
            print(f"  SVC start=0x{u16(l2,o):04x} end=0x{u16(l2,o+2):04x} uuid={uuid_str(l2[o+4:o+ln])}")
    elif op==0x09:
        ln=l2[1]
        for o in range(2,len(l2),ln):
            if o+ln>len(l2): break
            hnd=u16(l2,o); val=l2[o+2:o+ln]
            if len(val)==5:
                props=val[0]; vh=u16(val,1); uu=val[3:5]
                print(f"  CHAR decl=0x{hnd:04x} props=0x{props:02x} value_handle=0x{vh:04x} uuid={uuid_str(uu)}")
            else:
                print(f"  RBT hnd=0x{hnd:04x} val={val.hex(' ')}")
    elif op==0x05:
        fmt=l2[1]
        step=2 if fmt==1 else 4
        if fmt==1:
            for o in range(2,len(l2),4):
                if o+4>len(l2): break
                print(f"  INFO handle=0x{u16(l2,o):04x} uuid=0x{u16(l2,o+2):04x}")
        else:
            for o in range(2,len(l2),18):
                if o+18>len(l2): break
                print(f"  INFO handle=0x{u16(l2,o):04x} uuid={l2[o+2:o+18].hex(' ')}")
    elif op==0x0b:
        idx=sum(1 for _,d2,l3 in frames if d2=="C" and l3[0]==0x0a and frames.index((t,dr,l2))>frames.index((_,d2,l3)))
        print(f"  READ_RSP len={len(l2)-1} {l2[1:60].hex(' ')}")
    elif op==0x01 and l2[1]==0x10:
        print(f"  ERROR req=0x{l2[2]:02x} handle=0x{u16(l2,3):04x} code=0x{l2[5]:02x}")
