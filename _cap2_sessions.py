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
print("writes",len(W),"first t",round(W[0][0]-t0,2),"last",round(W[-1][0]-t0,2))
# sessions by gap > 1.5s
sess=[]; cur=[W[0]]
for x in W[1:]:
    if x[0]-cur[-1][0] > 1.5: sess.append(cur); cur=[x]
    else: cur.append(x)
sess.append(cur)
print("sessions",len(sess))
for i,s in enumerate(sess):
    print(f"session {i}: t={s[0][0]-t0:.2f}..{s[-1][0]-t0:.2f} n={len(s)} bytes={sum(len(v) for _,v in s)} first={s[0][1][:40].hex(' ')} last={s[-1][1][-20:].hex(' ')}")
