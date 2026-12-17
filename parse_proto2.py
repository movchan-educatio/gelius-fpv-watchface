import struct, glob, collections, datetime, os
p = glob.glob(r"C:\Users\USER_UA\Desktop\gelius-watchface\bt_capture\**\*.pklg", recursive=True)[0]
d=open(p,"rb").read(); recs=[]; pos=0
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]; rec=d[pos+4:pos+4+ln]
    sec,usec=struct.unpack_from(">II",rec,0); recs.append((sec+usec/1e6,rec[8],rec[9:])); pos+=4+ln
frames=[]
for t,typ,pl in recs:
    if typ not in (2,3): continue
    h=int.from_bytes(pl[0:2],"little")&0xfff; ln=int.from_bytes(pl[2:4],"little"); body=pl[4:4+ln]
    if h!=74 or len(body)<5: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if l2: frames.append((t,l2))
def u16(b,o=0): return struct.unpack_from("<H",b,o)[0]
S=b"".join(l2[3:] for t,l2 in frames if l2[0]==0x52 and u16(l2,1)==0x12)
out=[]; i=0
while i < len(S):
    assert S[i]==0x04, (i, S[i])
    typ=S[i+1]
    if typ==0:
        ln=u16(S,i+2); payload=S[i+4:i+4+ln]; out.append(("ctrl",i,payload)); i+=4+ln
    elif typ==1:
        total=u16(S,i+2)
        payload=bytearray(S[i+4:i+244]); j=i+244
        need=total-240
        while need>0:
            assert S[j]==0x04, (j, S[j])
            ct=S[j+1]
            if ct==2:
                take=min(242, need); payload+=S[j+2:j+2+take]; j+=2+take; need-=take
            elif ct==3:
                take=need; payload+=S[j+2:j+2+take]; j+=2+take; need-=take
            else: raise Exception(f"bad cont {ct} at {j}")
        assert len(payload)==total
        out.append(("data",i,bytes(payload))); i=j
    else: raise Exception(f"bad type {typ} at {i}")
print("parsed to", i, "of", len(S), "messages", len(out))
ctrl=[(k,o[2]) for k,o in enumerate(out) if o[0]=="ctrl"]
data=[(k,o[2]) for k,o in enumerate(out) if o[0]=="data"]
print("ctrl:", len(ctrl), "data:", len(data))
for k,p in ctrl: print(f"  ctrl#{k} len={len(p)} {p.hex(' ')}  ascii={''.join(chr(c) if 32<=c<127 else '.' for c in p)}")
blocks=[]
for k,p in data:
    assert p[:2]==b"\x04\x00"; ilen=u16(p,2); inner=p[4:4+ilen]; seq=struct.unpack_from("<I",inner,0)[0]; blocks.append((seq,inner[4:]))
print("seqs contiguous:", [b[0] for b in blocks]==list(range(1,len(blocks)+1)), "count", len(blocks))
filedata=b"".join(b[1] for b in blocks)
open("capture_analysis/moy_user_bg.bin","wb").write(filedata)
print("file size", len(filedata), "hex head:", filedata[:64].hex(" "))
print("hex tail:", filedata[-64:].hex(" "))
print("ascii:", ''.join(chr(c) if 32<=c<127 else '.' for c in filedata[:80]))
