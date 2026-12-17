import struct, glob, datetime
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d=open(p,"rb").read(); pos=0; t0=None; rows=[]
def u16(b,o=0): return struct.unpack_from("<H",b,o)[0]
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]; rec=d[pos+4:pos+4+ln]; pos+=4+ln
    if len(rec)<10: continue
    sec,usec=struct.unpack_from(">II",rec,0); t=sec+usec/1e6
    if t0 is None: t0=t
    typ=rec[8]; pl=rec[9:]
    if typ not in (2,3): continue
    h=int.from_bytes(pl[0:2],"little")&0xfff; l=int.from_bytes(pl[2:4],"little"); body=pl[4:4+l]
    if h!=74 or len(body)<5: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if not l2: continue
    op=l2[0]
    if op==0x52 and u16(l2,1)==0x12: rows.append((t,typ,"W",l2))
    elif op==0x1b and u16(l2,1)==0x12: rows.append((t,typ,"N",l2))
    elif op==0x12 and u16(l2,1)==0x12: rows.append((t,typ,"WR",l2))
# print around upload 19:56:40..19:57:12 local (UTC+2 => unix ts; find absolute via datetime local)
out=[]
for t,typ,kind,l2 in rows:
    dt=datetime.datetime.fromtimestamp(t)
    if dt.hour==19 and ((dt.minute==56 and dt.second>=40) or (dt.minute==57 and dt.second<=12)):
        out.append((dt.strftime('%H:%M:%S.%f')[:-3],typ,kind,l2))
print('total in window',len(out),'total conn rows',len(rows))
for dt,typ,kind,l2 in out[:80]:
    val=l2[3:]
    print(dt,'typ',typ,kind,'len',len(val),val[:44].hex(' '))
print('... last 70 ...')
for dt,typ,kind,l2 in out[-70:]:
    val=l2[3:]
    print(dt,'typ',typ,kind,'len',len(val),val[:64].hex(' '))
