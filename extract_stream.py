import struct, glob, collections, datetime, zlib, os
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d=open(p,"rb").read(); recs=[]; pos=0
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]; rec=d[pos+4:pos+4+ln]
    sec,usec=struct.unpack_from(">II",rec,0); recs.append((sec+usec/1e6,rec[8],rec[9:])); pos+=4+ln
t0=recs[0][0]
# determine true direction from ACL handle flags? Use ATT semantics
frames=[]
for t,typ,pl in recs:
    if typ not in (2,3): continue
    h=int.from_bytes(pl[0:2],"little")&0xfff; ln=int.from_bytes(pl[2:4],"little"); body=pl[4:4+ln]
    if h!=74 or len(body)<5: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if l2: frames.append((t,typ,l2,pl[0]))
print("acl flags byte for typ2:", collections.Counter(x[3] for x in frames if x[1]==2))
print("acl flags byte for typ3:", collections.Counter(x[3] for x in frames if x[1]==3))
def u16(b,o=0): return struct.unpack_from("<H",b,o)[0]
def HMS(t): return datetime.datetime.fromtimestamp(t).strftime("%H:%M:%S.%f")[:-3]
# classify by opcode semantics
REQ={0x02,0x04,0x06,0x08,0x0a,0x0c,0x0e,0x10,0x12,0x16,0x18,0x52}
RSP={0x01,0x03,0x05,0x07,0x09,0x0b,0x0d,0x0f,0x11,0x13,0x15,0x17,0x19,0x1b,0x1d,0x1e,0x1f}
print("typ2 op->direction:", collections.Counter(("REQ" if l2[0] in REQ else "RSP" if l2[0] in RSP else "?") for t,typ,l2,_ in frames if typ==2))
print("typ3 op->direction:", collections.Counter(("REQ" if l2[0] in REQ else "RSP" if l2[0] in RSP else "?") for t,typ,l2,_ in frames if typ==3))
# phone->watch writes to 0x12
out12=[]; out12_rq=[]
writes_summary=collections.defaultdict(lambda:[0,0])
for t,typ,l2,_ in frames:
    op=l2[0]
    if op in (0x52,0x12):
        h=u16(l2,1); val=l2[3:]
        if op==0x52: writes_summary[(hex(h),"cmd")][0]+=1; writes_summary[(hex(h),"cmd")][1]+=len(val)
        else: writes_summary[(hex(h),"req")][0]+=1; writes_summary[(hex(h),"req")][1]+=len(val)
        if h==0x12:
            if op==0x52: out12.append((t,val))
            else: out12_rq.append((t,val))
print("writes summary:", dict(writes_summary))
print("writes to 0x12: cmd", len(out12), "sum", sum(len(v) for _,v in out12), "| req", len(out12_rq), "sum", sum(len(v) for _,v in out12_rq))
if out12:
    print("first 3 / last 2 timestamps:", HMS(out12[0][0]), HMS(out12[1][0]), HMS(out12[2][0]), "...", HMS(out12[-1][0]))
    print("first payload:", out12[0][1][:80].hex(" "))
    print("last payload:", out12[-1][1][:80].hex(" "))
# concatenate
stream=b"".join(v for _,v in out12)
print("stream len", len(stream), "head hex:", stream[:64].hex(" "), "tail:", stream[-32:].hex(" "))
os.makedirs("capture_analysis", exist_ok=True)
open("capture_analysis/stream_0x12.bin","wb").write(stream)
# writes to other handles: print samples
for hh in (0x1d,0x28,0x33,0x10,0x16,0x1a,0x22,0x24,0x2e,0x2b,0x31,0x34):
    vals=[(t,l2[3:]) for t,typ,l2,_ in frames if l2[0] in (0x52,0x12) and u16(l2,1)==hh]
    if vals:
        print(f"handle 0x{hh:04x}: n={len(vals)} first={vals[0][1].hex(' ')} second={vals[1][1].hex(' ') if len(vals)>1 else ''}")
# notifications from watch
notif=collections.defaultdict(list)
for t,typ,l2,_ in frames:
    if l2[0] in (0x1b,0x1d):
        h=u16(l2,1); notif[h].append((t,l2[3:]))
for h,vals in sorted(notif.items()):
    print(f"NOTIFY handle 0x{h:04x}: n={len(vals)} total={sum(len(v) for _,v in vals)} first3={[v.hex(' ')[:80] for _,v in vals[:3]]}")
    open(f"capture_analysis/notify_{h:04x}.bin","wb").write(b"".join(v for _,v in vals))
