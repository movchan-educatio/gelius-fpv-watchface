import struct, glob, datetime
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d=open(p,'rb').read(); recs=[]; pos=0
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]; rec=d[pos+4:pos+4+ln]
    if len(rec)>=10:
        sec,usec=struct.unpack_from(">II",rec,0)
        recs.append((sec+usec/1e6,rec[8],rec[9:]))
    pos+=4+ln
msgs=[]
for t,typ,pl in recs:
    if typ not in (2,3) or len(pl)<4: continue
    h=int.from_bytes(pl[0:2],"little")&0xfff
    ln=int.from_bytes(pl[2:4],"little")
    body=pl[4:4+ln]
    if h!=74 or len(body)<5: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if l2: msgs.append((t,typ,l2))
def u16(b,o=0): return struct.unpack_from("<H",b,o)[0]

print("=== all cmd 0x0a messages in capture ===")
for t,typ,l2 in msgs:
    if l2[0] not in (0x52,0x1b): continue
    if u16(l2,1) not in (0x12,0x13): continue
    v=l2[3:]
    if len(v)>=6 and v[0]==0x04 and v[1]==0x00:
        ln=u16(v,2); payload=v[4:4+ln]
        if payload[:1]==b"\x0a":
            print(datetime.datetime.fromtimestamp(t).strftime("%H:%M:%S.%f")[:-3], "PHONE" if typ==2 else "WATCH", payload.hex(' '))

# find upload start again
idx=None
for i,(t,typ,l2) in enumerate(msgs):
    if l2[0]==0x52 and u16(l2,1)==0x12:
        v=l2[3:]
        if v.startswith(bytes.fromhex("04000b0000000700020001")): idx=i; break
t0=msgs[idx][0]

print("\n=== data block starts vs credits (first 8 / last 8) ===")
events=[]
for t,typ,l2 in msgs[idx:]:
    if l2[0]!=0x52 or u16(l2,1)!=0x12: continue
    v=l2[3:]
    if len(v)<4 or v[0]!=0x04 or v[1]!=0x00: continue
    ln=u16(v,2); payload=v[4:4+ln]
    dt=t-t0
    if dt>60: break
    if payload[:2]==b"\x05\x00": events.append((dt,"CREDIT"))
    elif payload[:2]==b"\x04\x01": events.append((dt,"BLOCK"))
for i,(dt,k) in enumerate(events):
    if i<16 or i>len(events)-16:
        print(f"{dt:+8.3f}s {k}")
    elif i==16: print("  ...")
