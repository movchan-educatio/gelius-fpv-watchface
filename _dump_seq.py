import struct, glob, datetime
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d=open(p,"rb").read(); pos=0; rows=[]
def u16(b,o=0): return struct.unpack_from("<H",b,o)[0]
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]; rec=d[pos+4:pos+4+ln]; pos+=4+ln
    if len(rec)<10: continue
    sec,usec=struct.unpack_from(">II",rec,0); t=sec+usec/1e6
    typ=rec[8]; pl=rec[9:]
    if typ not in (2,3): continue
    h=int.from_bytes(pl[0:2],"little")&0xfff; l=int.from_bytes(pl[2:4],"little"); body=pl[4:4+l]
    if h!=74 or len(body)<5: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if not l2: continue
    op=l2[0]
    if op in (0x52,0x12,0x1b):
        att=struct.unpack_from("<H",l2,1)[0] if len(l2)>=3 else None
        val=l2[3:] if len(l2)>=3 else b''
        rows.append((t,typ,op,att,val))
def fmt(t): return datetime.datetime.fromtimestamp(t).strftime('%H:%M:%S.%f')[:-3]
# find first write to 0x13 0100 and first bulk write
bulk=[r for r in rows if r[2]==0x52 and r[3]==0x12 and len(r[4])>=240]
t0=bulk[0][0]
print('first bulk',fmt(t0))
# print everything in t0-6 .. t0+17 except 0x12/0x1d bulk writes and 0x12/0x1f bulk notifies
start=t0-6; end=t0+17
lastbulk=None; skipped=0
for t,typ,op,att,val in rows:
    if not (start<=t<=end): continue
    if op==0x52 and att in (0x12,0x1d) and len(val)>=40:
        if lastbulk is None or t-lastbulk>0.5:
            print(fmt(t),'>>> BULK WRITE h',hex(att),'len',len(val),val[:12].hex(' '))
        lastbulk=t
        continue
    print(fmt(t),'typ',typ,'op',hex(op),'h',hex(att) if att else att,'len',len(val),val[:80].hex(' '))
