import struct, glob, datetime
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d=open(p,"rb").read(); recs=[]; pos=0
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]; rec=d[pos+4:pos+4+ln]
    sec,usec=struct.unpack_from(">II",rec,0); recs.append((sec+usec/1e6,rec[8],rec[9:])); pos+=4+ln
def u16(b,o=0): return struct.unpack_from("<H",b,o)[0]
def ts(t): return datetime.datetime.fromtimestamp(t,datetime.timezone.utc).strftime("%H:%M:%S.%f")[:-3]
events=[]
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
        events.append((t,f"TX FEE2 op={op:02x}",l2[3:]))
    elif op in (0x1b,0x1d) and u16(l2,1) in (0x1f,0x27,0x1a,0x12,0x1d,0x2b):
        events.append((t,f"RX h={u16(l2,1):04x} op={op:02x}",l2[3:]))
events.sort()
lo=19*3600+57*60+6.0; hi=19*3600+57*60+8.0
for t,dr,v in events:
    x=t%86400
    if lo<=x<=hi:
        if len(v)>=5 and v[:2]==b'\xfe\xea':
            cmd=v[4]; pay=v[5:5+max(0,v[3]-5)]
            print(ts(t),dr,'MY cmd=%02x len=%d'%(cmd,len(pay)),pay[:100].hex(' '))
        else:
            print(ts(t),dr,'len=%d'%len(v),v[:60].hex(' '))
