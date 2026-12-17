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
    if op in (0x52,0x12,0x1b,0x1d):
        att=struct.unpack_from("<H",l2,1)[0] if len(l2)>=3 else None
        val=l2[3:] if op!=0x1d else l2[1:]
        rows.append((t,typ,op,att,val))
print('rows',len(rows))
if rows:
    print('first',datetime.datetime.fromtimestamp(rows[0][0]),'last',datetime.datetime.fromtimestamp(rows[-1][0]))
    # find biggest len write on 0x12
    big=[r for r in rows if r[2]==0x52 and r[3]==0x12 and len(r[4])>100]
    print('big writes',len(big), datetime.datetime.fromtimestamp(big[0][0]) if big else None)
    t0=big[len(big)//2][0]
    lo=t0-25; hi=t0+35
    def fmt(t): return datetime.datetime.fromtimestamp(t).strftime('%H:%M:%S.%f')[:-3]
    n=0
    for t,typ,op,att,val in rows:
        if not (lo<=t<=hi): continue
        if op==0x52 and att==0x12 and len(val)>100:
            continue # skip bulk data
        n+=1
        print(fmt(t),'typ',typ,'op',hex(op),'h',hex(att) if att else att,'len',len(val),val[:48].hex(' '))
    print('nonbulk printed',n)
    # bulk summary first/last 3
    for t,typ,op,att,val in big[:4]+big[-4:]:
        print('BULK',fmt(t),'typ',typ,'len',len(val),val[:48].hex(' '))
