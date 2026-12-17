import struct, glob, datetime
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d=open(p,"rb").read(); recs=[]; pos=0
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]; rec=d[pos+4:pos+4+ln]
    sec,usec=struct.unpack_from(">II",rec,0); recs.append((sec+usec/1e6,rec[8],rec[9:])); pos+=4+ln
def u16(b,o=0): return struct.unpack_from("<H",b,o)[0]
def ts(t): return datetime.datetime.fromtimestamp(t,datetime.timezone.utc).strftime("%H:%M:%S.%f")[:-3]
for t,typ,pl in recs:
    if typ not in (2,3): continue
    h=int.from_bytes(pl[0:2],"little")&0xfff; ln=int.from_bytes(pl[2:4],"little"); body=pl[4:4+ln]
    if h!=74 or len(body)<5: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if not l2: continue
    op=l2[0]
    if op in (0x52,0x12) and u16(l2,1)==0x1d:
        v=l2[3:]
        if len(v)>=5 and v[0]==0xfe and v[1]==0xea and v[4]==0x84:
            pay=v[5:5+max(0,v[3]-5)]
            print(ts(t),'TX FEE2 cmd=84 len',len(pay),pay.hex(' '))
    elif op==0x1b and u16(l2,1) in (0x1f,0x27,0x1a,0x12):
        v=l2[3:]; hh=u16(l2,1)
        if len(v)>=5 and v[0]==0xfe and v[1]==0xea and v[4]==0x84:
            pay=v[5:5+max(0,v[3]-5)]
            print(ts(t),f'RX h={hh:04x} cmd=84 len',len(pay),pay.hex(' '))
