import struct, glob, datetime
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d=open(p,'rb').read(); recs=[]; pos=0
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]; rec=d[pos+4:pos+4+ln]
    if len(rec)>=10:
        sec,usec=struct.unpack_from(">II",rec,0)
        recs.append((sec+usec/1e6,rec[8],rec[9:]))
    pos+=4+ln
lo=datetime.datetime(2026,12,16,21,57,4).timestamp()
hi=datetime.datetime(2026,12,16,21,57,10).timestamp()
for t,typ,pl in recs:
    if typ not in (2,3) or not (lo<=t<=hi) or len(pl)<4: continue
    h=int.from_bytes(pl[0:2],"little")&0xfff
    ln=int.from_bytes(pl[2:4],"little")
    body=pl[4:4+ln]
    if h!=74 or len(body)<5: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if len(l2)<3: continue
    op=l2[0]
    if op in (0x52,0x12,0x1b,0x1a,0x13):
        att=struct.unpack_from("<H",l2,1)[0]
        val=l2[3:]
        if att in (0x1c,0x1d,0x1e,0x1f,0x20):
            who="PHONE" if typ==2 else "WATCH"
            ts=datetime.datetime.fromtimestamp(t).strftime("%H:%M:%S.%f")[:-3]
            print(f"{ts} {who} op={op:#04x} att={att:#x} len={len(val)} {val[:48].hex(' ')}")
