import struct, glob, datetime, collections
p = glob.glob(r"bt_capture\**\*.pklg", recursive=True)[0]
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
    if l2: att.append((t,typ,l2))
# find transfer start: first write to handle 0x12 whose value starts 04 00 0b 00
ti=None
for i,(t,typ,l2) in enumerate(att):
    if l2[0]==0x52 and len(l2)>8 and l2[3:].startswith(bytes.fromhex("04000b0000000700")):
        ti=i; break
print("transfer write idx", ti, "t", datetime.datetime.fromtimestamp(att[ti][0]))
# list ATT writes around start, with lengths and first 8 bytes
w=[(i,t,l2) for i,(t,typ,l2) in enumerate(att) if l2[0]==0x52]
lens=collections.Counter(len(l2)-3 for i,t,l2 in w if abs(t-att[ti][0])<25)
print("write value length histogram around transfer:", dict(sorted(lens.items())))
# print first 25 writes from transfer start
for i,t,l2 in w:
    if i>=ti-2:
        v=l2[3:]
        print(f"off={i-ti:+d} dt={t-att[ti][0]:+.3f} len={len(v):3d} {v[:20].hex(' ')}")
        if i>ti+40: break
# ATT exchange MTU
for i,(t,typ,l2) in enumerate(att):
    if l2[0] in (0x02,0x03,0x05):
        print("ATT op", hex(l2[0]), "dir", "TX" if typ==2 else "RX", "len", len(l2)-3, "val", l2[3:].hex(' '), "dt to transfer", round(t-att[ti][0],2))
