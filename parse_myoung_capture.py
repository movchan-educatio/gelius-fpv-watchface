import struct, glob, collections, datetime
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d=open(p,"rb").read(); recs=[]; pos=0
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]; rec=d[pos+4:pos+4+ln]
    sec,usec=struct.unpack_from(">II",rec,0); recs.append((sec+usec/1e6,rec[8],rec[9:])); pos+=4+ln
def u16(b,o=0): return struct.unpack_from("<H",b,o)[0]
frames=[]
for t,typ,pl in recs:
    if typ not in (2,3): continue
    h=int.from_bytes(pl[0:2],"little")&0xfff; ln=int.from_bytes(pl[2:4],"little"); body=pl[4:4+ln]
    if h!=74 or len(body)<5: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if l2: frames.append((t,"C" if typ==2 else "S",l2))
def ts(t): return datetime.datetime.utcfromtimestamp(t).strftime("%H:%M:%S.%f")[:-3]
# collect writes (0x52 / 0x12) and notifications (0x1b) per handle
writes=collections.defaultdict(list); notifs=collections.defaultdict(list)
for t,dr,l2 in frames:
    op=l2[0]
    if op in (0x52,0x12):
        h=u16(l2,1); writes[h].append((t,l2[3:]))
    elif op in (0x1b,0x1d):
        h=u16(l2,1); notifs[h].append((t,l2[3:]))
print("WRITE handles:", {hex(h):(len(v),sum(len(x[1]) for x in v)) for h,v in sorted(writes.items())})
print("NOTIFY handles:", {hex(h):(len(v),sum(len(x[1]) for x in v)) for h,v in sorted(notifs.items())})
# MoYoung frames in writes/notifs to FEEA service handles
def dump_frames(store,label):
    for h,vals in sorted(store.items()):
        mys=[]
        for t,v in vals:
            if len(v)>=5 and v[0]==0xfe and v[1]==0xea:
                ln=v[3]; cmd=v[4]; pay=v[5:5+max(0,ln-5)]
                mys.append((t,cmd,pay))
        if not mys: continue
        cnt=collections.Counter(cmd for _,cmd,_ in mys)
        print(f"{label} handle 0x{h:04x}: total={len(vals)} myoung={len(mys)} cmds={ {hex(k):v for k,v in sorted(cnt.items())} }")
        for t,cmd,pay in mys[:12]:
            print("   ",ts(t),"cmd=0x%02x"%cmd,"pay=",pay[:40].hex(" "))
dump_frames(writes,"WRITE")
dump_frames(notifs,"NOTIFY")
