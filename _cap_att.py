import struct, glob, datetime, collections
p = glob.glob(r"bt_capture\**\*.pklg", recursive=True)[0]
print("pklg:", p)
d=open(p,'rb').read(); pos=0; att=[]
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]
    if ln==0 or pos+4+ln>len(d): break
    rec=d[pos+4:pos+4+ln]; pos+=4+ln
    if len(rec)<10: continue
    sec,usec=struct.unpack_from(">II",rec,0); t=sec+usec/1e6
    typ=rec[8]; pl=rec[9:]
    if typ not in (2,3) or len(pl)<5: continue
    h=int.from_bytes(pl[0:2],"little")&0xfff
    l=int.from_bytes(pl[2:4],"little")
    body=pl[4:4+l]
    if h!=74 or len(body)<5: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if not l2: continue
    att.append((t,typ,l2))
print("att pdus:", len(att))
# show ATT ctrl pdus around the transfer start
def u16(b): return struct.unpack_from("<H",b,0)[0]
for i,(t,typ,l2) in enumerate(att):
    if l2[0] in (0x12,0x52) and u16(l2[1:3]) in (0x11,0x12,0x13,0x14):
        print("first matching write at", i, l2[0], hex(u16(l2[1:3])), len(l2)-3); break
# summarize ops/handles/lengths during window 21:57:05-22:00
lo=datetime.datetime(2026,12,16,21,57,0).timestamp(); hi=datetime.datetime(2026,12,16,22,5,0).timestamp()
cnt=collections.Counter()
for t,typ,l2 in att:
    if lo<=t<=hi:
        op=l2[0]
        if op in (0x52,0x12,0x1b,0x1a,0x13,0x1d,0x1e,0x1f):
            cnt[(("TX" if typ==2 else "RX"),hex(op),hex(u16(l2[1:3])) if len(l2)>=3 else "")]+=1
for k,v in sorted(cnt.items()): print(k,v)
