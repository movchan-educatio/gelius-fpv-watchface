import struct, collections
p="bt_capture2/bluetoothd-hci-latest.pklg"
d=open(p,"rb").read(); pos=0; frames=[]
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]; rec=d[pos+4:pos+4+ln]; pos+=4+ln
    if len(rec)<9: continue
    sec,usec=struct.unpack_from(">II",rec,0); typ=rec[8]; pl=rec[9:]
    if typ not in (2,3) or len(pl)<5: continue
    h=int.from_bytes(pl[0:2],"little")&0xfff
    if h!=74: continue
    ln2=int.from_bytes(pl[2:4],"little"); body=pl[4:4+ln2]
    if len(body)<4: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    frames.append((sec+usec/1e6,typ,l2))
t0=frames[0][0]
W=[(t,l2[3:]) for t,typ,l2 in frames if typ==2 and l2[0]==0x52 and len(l2)>=3 and struct.unpack_from("<H",l2,1)[0]==0x12]
sess=[]; cur=[W[0]]
for x in W[1:]:
    if x[0]-cur[-1][0] > 1.5: sess.append(cur); cur=[x]
    else: cur.append(x)
sess.append(cur)
s=sess[1]
# serial reassembly: each write is one serial segment: 04 00/01/02/03 then optional len...
# Reassemble messages: accumulate payload of segments until frag flag 0x03 (last) or single 0x00 (unfragmented)
msgs=[]; buf=b""; infrag=False
for idx,(t,v) in enumerate(s):
    flag=v[1]
    if flag==0x00:
        pl=v[2:]; buf=b""; infrag=False
        # 0x00 = single unfragmented: 04 00 <payload...>? Wait 04 00 0b 00 00 00 07...
        # In capture, START: 04 00 0b 00 00 00 07 00... -> payload starts at v[2:] = 0b 00 ...
        # Hmm earlier serial format says 04 00 <total_len u16> + payload for flag 0? Let's check: 0b 00 = 11 bytes follow (msg 11 bytes: 00 00 07 00 02 00 01 10 29 03 00). Yes.
        msgs.append((idx,t,pl))
        continue
    if flag==0x01:
        buf=v[2:]; infrag=True
    elif flag==0x02:
        buf+=v[2:]
    elif flag==0x03:
        buf+=v[2:]; msgs.append((idx,t,buf)); buf=b""; infrag=False
print("session1 writes",len(s),"msgs",len(msgs))
cnt=collections.Counter()
for i,(idx,t,pl) in enumerate(msgs):
    if len(pl)<4: print("short",i,pl.hex(" ")); continue
    mid,dlen=struct.unpack_from("<HH",pl,0); data=pl[4:4+dlen]
    cnt[mid]+=1
    if mid==4:  # DATA
        if i<12 or i>len(msgs)-12:
            print(f"msg#{i} write#{idx} t={t-t0:.2f} DATA len={dlen} seq={struct.unpack_from('<I',data,0)[0] if len(data)>=4 else None} head={data[:16].hex(' ')}")
        continue
    if mid==0x0d:
        print(f"msg#{i} write#{idx} t={t-t0:.2f} FILE_INFO raw={pl.hex(' ')}")
    elif mid==2:
        flen=struct.unpack_from("<I",data,0)[0]; nlen=struct.unpack_from("<H",data,4)[0]; nm=data[6:6+nlen]
        print(f"msg#{i} write#{idx} t={t-t0:.2f} FILE_START file_len={flen} name_len={nlen} name={nm!r} rest={data[6+nlen:].hex(' ')}")
    elif mid==0:
        print(f"msg#{i} write#{idx} t={t-t0:.2f} START raw={pl.hex(' ')} data={data.hex(' ')}")
    else:
        print(f"msg#{i} write#{idx} t={t-t0:.2f} msg 0x{mid:04x} len={dlen} data={data.hex(' ')}")
print("counts", {hex(k):v for k,v in cnt.items()})
