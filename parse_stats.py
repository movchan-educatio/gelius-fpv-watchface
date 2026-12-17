import struct, glob, collections, datetime
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d = open(p, "rb").read()
recs=[]; pos=0
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]; rec=d[pos+4:pos+4+ln]
    sec,usec=struct.unpack_from(">II",rec,0); recs.append((sec+usec/1e6,rec[8],rec[9:])); pos+=4+ln
t0=recs[0][0]
def HMS(t): return datetime.datetime.utcfromtimestamp(t).strftime("%H:%M:%S.%f")[:-3]
frames=[]
for t,typ,pl in recs:
    if typ not in (2,3): continue
    h=int.from_bytes(pl[0:2],"little")&0xfff; ln=int.from_bytes(pl[2:4],"little"); body=pl[4:4+ln]
    if h!=74 or len(body)<5: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if not l2: continue
    frames.append((t, "OUT" if typ==3 else "IN", l2[0], l2))
print("frames",len(frames), "range", HMS(frames[0][0]), HMS(frames[-1][0]))
# per handle/op stats
stats=collections.defaultdict(lambda:[0,0])
for t,dr,op,l2 in frames:
    if op in (0x52,0x12,0x1b,0x1d,0x0a,0x0b,0x13):
        if op in (0x52,0x12,0x1b,0x1d,0x0a):
            h=struct.unpack_from("<H",l2,1)[0]; ln=len(l2)-3
        elif op==0x13: h=None; ln=0
        else: h=None; ln=len(l2)-1
        if h is not None:
            stats[(op,h)][0]+=1; stats[(op,h)][1]+=ln
for (op,h),(n,b) in sorted(stats.items(), key=lambda x:-x[1][1])[:40]:
    print(f"op=0x{op:02x} handle=0x{h:04x} count={n} bytes={b}")
# timeline in 10s buckets from connection
conn_t = frames[0][0]
print("\n10-sec buckets (OUT/IN bytes, counts) starting connection:")
buckets=collections.defaultdict(lambda:[0,0,0,0])
for t,dr,op,l2 in frames:
    b=int((t-conn_t)//10)
    if dr=="OUT": buckets[b][0]+=len(l2); buckets[b][1]+=1
    else: buckets[b][2]+=len(l2); buckets[b][3]+=1
for b in sorted(buckets):
    out_b,out_n,in_b,in_n=buckets[b]
    print(f"+{b*10:3d}s {HMS(conn_t+b*10)[:8]} out={out_b:6d}/{out_n:4d} in={in_b:6d}/{in_n:4d}")
