import struct, glob
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d=open(p,"rb").read(); recs=[]; pos=0
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]; rec=d[pos+4:pos+4+ln]
    sec,usec=struct.unpack_from(">II",rec,0); recs.append((sec+usec/1e6,rec[8],rec[9:])); pos+=4+ln
import datetime
def ts(x): return datetime.datetime.utcfromtimestamp(x).strftime("%H:%M:%S.%f")[:-3]
# dump notifications on 0x0012 and 0x001f, and FEE2 writes (0x001d) around upload 13:56:40..13:57:10 UTC (local-2)
rows=[]
for t,typ,pl in recs:
    if typ not in (2,3): continue
    h=int.from_bytes(pl[0:2],"little")&0xfff; ln=int.from_bytes(pl[2:4],"little"); body=pl[4:4+ln]
    if h!=74 or len(body)<5: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if not l2: continue
    op=l2[0]
    if op in (0x52,0x12) and l2[1:3]==b"\x1d\x00":
        rows.append((t,"phone->FEE2",l2[3:]))
    elif op==0x1b and l2[1:3] in (b"\x12\x00",b"\x1f\x00"):
        rows.append((t,"notify "+("sifli_sd" if l2[1]==0x12 else "FEE3"),l2[3:]))
# print window around upload
for t,kind,pay in rows:
    if t>=rows[0][0]:
        pass
# find time of path upload: first sifli_sd write
sd=[r for r in rows if r[1]=="notify sifli_sd"]
print("total rows",len(rows),"sd notifs",len(sd))
if sd:
    t0=sd[0][0]
    for t,kind,pay in rows:
        if abs(t-t0)<45 and (kind!="notify sifli_sd" or len(pay)<40):
            print(ts(t), kind, pay[:80].hex(' '), ''.join(chr(c) if 32<=c<127 else '.' for c in pay[:80]))
