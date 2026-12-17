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
idx=None
for i,(t,typ,l2) in enumerate(msgs):
    if l2[0]==0x52 and u16(l2,1)==0x12:
        v=l2[3:]
        if v.startswith(bytes.fromhex("04000b0000000700020001")): idx=i; break
t0=msgs[idx][0]
ev=[]
for t,typ,l2 in msgs[idx:]:
    if l2[0] not in (0x52,0x1b): continue
    att=u16(l2,1)
    if att not in (0x12,0x13): continue
    v=l2[3:]; dt=t-t0
    if dt>60: break
    if v[:2]==b"\x04\x00":
        ln=u16(v,2); pl=v[4:4+ln]
        if pl[:2]==b"\x05\x00": ev.append((dt,"CREDIT",len(pl)))
        elif pl[:2]==b"\x03\x00": ev.append((dt,"PATH_ACK",len(pl)))
        elif pl[:2]==b"\x07\x00": ev.append((dt,"FILE_END_ACK",len(pl)))
        elif pl[:2]==b"\x09\x00": ev.append((dt,"END_ACK",len(pl)))
        elif pl[:2]==b"\x0e\x00": ev.append((dt,"INFO_ACK",len(pl)))
        else: ev.append((dt,f"CTRL {pl[:6].hex(' ')}",len(pl)))
    elif v[:2]==b"\x04\x01": ev.append((dt,"BLOCK_START",len(v)))
    elif v[:2]==b"\x04\x03": ev.append((dt,"BLOCK_LASTCHUNK",len(v)))
# print first 20 and last 20 events
for i,e in enumerate(ev):
    if i<24 or i>len(ev)-24:
        print(f"{e[0]:+8.3f}s {e[1]:18s} n={e[2]}")
    elif i==24: print("  ...")
