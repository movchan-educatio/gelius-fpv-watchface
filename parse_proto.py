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
def HMS(t): return datetime.datetime.fromtimestamp(t).strftime("%H:%M:%S.%f")[:-3]
# Reassemble phone->watch stream to 0x12
S=b"".join(l2[3:] for t,l2 in frames if l2[0]==0x52 and u16(l2,1)==0x12)
print("stream len", len(S))
# parse outer frames
out=[]; i=0
while i < len(S):
    b0=S[i]
    if b0 != 0x04:
        print("unexpected byte at", i, hex(b0)); break
    if i+2 > len(S): print("truncated hdr at", i); break
    typ=S[i+1]
    if typ==0:
        ln=u16(S,i+2)
        payload=S[i+4:i+4+ln]
        if len(payload)!=ln: print("short ctrl at", i, ln, len(payload)); break
        out.append(("ctrl", i, payload)); i+=4+ln
    elif typ==1:
        total=u16(S,i+2)
        # gather continuation frames
        payload=bytearray(S[i+4:i+4+240])
        j=i+244
        while True:
            if j+2>len(S): print("truncated cont at", j); j=len(S); break
            if S[j]!=0x04: print("bad cont magic at", j, hex(S[j])); break
            ct=S[j+1]
            if ct==2:
                payload+=S[j+2:j+244]; j+=244
            elif ct==3:
                payload+=S[j+2:j+2+66]; j+=68; break
            else:
                print("unexpected cont type", ct, "at", j); break
        if len(payload)!=total: print("LEN MISMATCH at", i, "total", total, "got", len(payload))
        out.append(("data", i, bytes(payload))); i=j
    else:
        print("unexpected type", typ, "at", i); break
print("parsed to", i, "of", len(S), "messages", len(out))
ctrl=[(k,o[2]) for k,o in enumerate(out) if o[0]=="ctrl"]
data=[(k,o[2]) for k,o in enumerate(out) if o[0]=="data"]
print("ctrl msgs", len(ctrl), "data msgs", len(data))
print("\nControl messages (phone->watch):")
for k,p in ctrl:
    print(f"  msg#{k} len={len(p)} {p.hex(' ')}")
# parse data blocks
os.makedirs("capture_analysis", exist_ok=True)
blocks=[]; bad=0
for k,p in data:
    # p starts with inner 04 00 <len16> then <seq u32> + data
    if p[:2] != b"\x04\x00":
        print("inner not 0400 in msg", k, p[:8].hex()); bad+=1; continue
    ilen=u16(p,2); inner=p[4:4+ilen]
    if len(inner)!=ilen: print("inner len mismatch msg", k, ilen, len(inner)); bad+=1; continue
    seq=u32=struct.unpack_from("<I", inner, 0)[0]
    blocks.append((k, seq, inner[4:]))
print("\ndata blocks:", len(blocks), "bad", bad)
print("seqs: first", [b[1] for b in blocks[:5]], "last", [b[1] for b in blocks[-5:]])
print("seqs contiguous:", [b[1] for b in blocks] == list(range(1, len(blocks)+1)))
print("data lens:", collections.Counter(len(b[2]) for b in blocks).most_common(5))
filedata=b"".join(b[2] for b in blocks)
open("capture_analysis/moy_user_bg.bin","wb").write(filedata)
print("filedata len:", len(filedata), "saved capture_analysis/moy_user_bg.bin")
# Also strip frame headers from the whole 0x12 stream for reference
print("\nnon-block ctrl after blocks:")
for k,p in ctrl[-6:]:
    print(f"  msg#{k} len={len(p)} {p.hex(' ')}")
