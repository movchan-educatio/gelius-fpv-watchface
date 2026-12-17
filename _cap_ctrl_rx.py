import struct, glob, datetime, collections
p = glob.glob(r"bt_capture\**\*.pklg", recursive=True)[0]
d=open(p,'rb').read(); pos=0; tx=[]; rx=[]
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]
    if ln==0 or pos+4+ln>len(d): break
    rec=d[pos+4:pos+4+ln]; pos+=4+ln
    if len(rec)<10: continue
    sec,usec=struct.unpack_from(">II",rec,0); t=sec+usec/1e6
    pl=rec[9:]; typ=rec[8]
    if typ not in (2,3) or len(pl)<8: continue
    h=int.from_bytes(pl[0:2],"little")&0xfff
    l=int.from_bytes(pl[2:4],"little"); body=pl[4:4+l]
    if h!=74 or len(body)<5: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if len(l2)<3: continue
    op=l2[0]; ah=struct.unpack_from("<H",l2,1)[0]; v=l2[3:]
    if op==0x1b and ah==0x12: rx.append((t,v))
    if op==0x52 and ah==0x12: tx.append((t,v))
t0=tx[0][0] if tx else 0
# show first 12 rx and parse sifli serial
for t,v in rx[:10]:
    print(f"{t-t0:+8.3f} RX len={len(v)} {v.hex(' ')}")
    if v[0]==4 and v[1]==0:
        ln=struct.unpack_from("<H",v,2)[0]; pl=v[4:4+ln]
        print("     msg_id",struct.unpack_from("<H",pl,0)[0]," fields:", pl.hex(" "))
