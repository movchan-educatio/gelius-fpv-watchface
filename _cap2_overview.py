import struct, collections, datetime
p="bt_capture2/bluetoothd-hci-latest.pklg"
d=open(p,"rb").read(); pos=0; recs=[]
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]
    if ln==0 or pos+4+ln>len(d): break
    rec=d[pos+4:pos+4+ln]; pos+=4+ln
    if len(rec)<9: continue
    sec,usec=struct.unpack_from(">II",rec,0); typ=rec[8]; pl=rec[9:]
    recs.append((sec+usec/1e6,typ,pl))
print("records",len(recs),"dur",round(recs[-1][0]-recs[0][0],1),"types",collections.Counter(r[1] for r in recs))
t0=recs[0][0]
# ACL frames
frames=[]
for t,typ,pl in recs:
    if typ not in (2,3) or len(pl)<5: continue
    h=int.from_bytes(pl[0:2],"little")&0xfff
    ln=int.from_bytes(pl[2:4],"little")
    body=pl[4:4+ln]
    if len(body)<4: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if len(l2)>=3:
        frames.append((t,typ,h,l2,pl[0]))
print("ATT frames",len(frames),"from t0",round(frames[0][0]-t0,1),"to",round(frames[-1][0]-t0,1))
print("ACL handles:",collections.Counter(h for _,_,h,_,_ in frames))
# Group by connection handle: find handles with most frames
hc=collections.Counter(h for _,_,h,_,_ in frames)
for h,n in hc.most_common(8):
    sub=[f for f in frames if f[2]==h]
    print(f"\n=== handle {h} (0x{h:x}) frames={len(sub)} span {sub[0][0]-t0:.1f}..{sub[-1][0]-t0:.1f} ===")
    ops=collections.Counter((f[1],f[3][0]) for f in sub)
    print(" ops:", {f"typ{k[0]} op0x{k[1]:02x}":v for k,v in sorted(ops.items())})
    # writes by att handle
    wh=collections.defaultdict(lambda:[0,0,[]])
    for t,typ,hh,l2,fl in sub:
        op=l2[0]
        if op in (0x12,0x52,0x16,0x18) and len(l2)>=5:
            ah=struct.unpack_from("<H",l2,1)[0]; val=l2[3:]
            wh[(hex(ah),hex(op))][0]+=1; wh[(hex(ah),hex(op))][1]+=len(val)
            if len(wh[(hex(ah),hex(op))][2])<3: wh[(hex(ah),hex(op))][2].append((round(t-t0,2),len(val),val[:24].hex(" ")))
    for k,v in sorted(wh.items(), key=lambda x:-x[1][1])[:15]:
        print("  write",k,"n=",v[0],"sum=",v[1],"samples=",v[2])
