import struct, glob, datetime
p = glob.glob(r"bt_capture\**\*.pklg", recursive=True)[0]
d=open(p,'rb').read(); pos=0; rx=[]
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]
    if ln==0 or pos+4+ln>len(d): break
    rec=d[pos+4:pos+4+ln]; pos+=4+ln
    if len(rec)<10: continue
    pl=rec[9:]; typ=rec[8]
    if typ!=3 or len(pl)<8: continue
    h=int.from_bytes(pl[0:2],"little")&0xfff
    l=int.from_bytes(pl[2:4],"little"); body=pl[4:4+l]
    if h!=74 or len(body)<5: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if l2 and l2[0]==0x1b and len(l2)>=3:
        v=l2[3:]
        rx.append(v)
for v in rx[:8]:
    print(len(v), v.hex(" "))
    if v[0]==4 and v[1]==0 and len(v)>=6:
        pl=v[4:]
        print("   serial len", len(pl), "msg", struct.unpack_from("<H",pl,0)[0], "bodyhex", pl[2:].hex(" "))
