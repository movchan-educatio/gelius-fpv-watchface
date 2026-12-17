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
    if op==0x12 and u16(l2,1)==0x13: val=l2[3:]
    elif op==0x52 and u16(l2,1)==0x12 and len(l2)>=3: val=l2[3:]
    elif op==0x1b and u16(l2,1)==0x12: val=l2[3:]
    else: continue
    rows.append((t,typ,op,val))
def fmt(t): return datetime.datetime.fromtimestamp(t).strftime('%H:%M:%S.%f')[:-3]
# print all short writes/notifs on 0x12 across capture, summarize repeating acks
last=None; cnt=0; ackrun=False
for t,typ,op,val in rows:
    if op==0x52 and len(val)>=240: 
        if ackrun: print('   ... bulk writes ...'); ackrun=False
        continue
    if op==0x1b and val==bytes.fromhex('040004000500000000000000'):
        if not ackrun:
            print(fmt(t),'RX ACKs (05...) start'); ackrun=True
        continue
    if ackrun: print(fmt(t),'   (prev ACK run ended)'); ackrun=False
    print(fmt(t), 'TX' if op==0x52 else ('RX' if op==0x1b else 'TXreq'), len(val), val[:100].hex(' '))
