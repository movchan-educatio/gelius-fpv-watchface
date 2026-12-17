import struct, collections, os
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
s=W[1017:]
# reassemble serial payloads
msgs=[]; buf=b""
for idx,(t,v) in enumerate(s):
    assert v[0]==4, (idx,v[:8].hex())
    fl=v[1]
    if fl==0x00:
        tl=struct.unpack_from("<H",v,2)[0]; msgs.append((idx,t,v[4:4+tl]))
    elif fl==0x01:
        tl=struct.unpack_from("<H",v,2)[0]; buf=bytearray(v[4:]); # count
        buf_total=tl
    elif fl==0x02:
        buf+=v[2:]
    elif fl==0x03:
        buf+=v[2:]; assert len(buf)==buf_total,(len(buf),buf_total); msgs.append((idx,t,bytes(buf))); buf=b""
    else: raise Exception(("flag",fl,v[:8].hex()))
print("writes",len(s),"msgs",len(msgs))
curfile=None; expected={}; got={}; seqs=[]; nfiles=0; nchunks=0; total_bytes=0; order=[]
def on_msg(i,idx,t,pl):
    global curfile,expected,got,seqs,nfiles,nchunks,total_bytes
    mid,dlen=struct.unpack_from("<HH",pl,0); data=pl[4:4+dlen]
    assert len(data)==dlen,(mid,dlen,len(data))
    if mid==0:
        typ=struct.unpack_from("<H",data,0)[0]; pt=data[2]; sz=struct.unpack_from("<I",data,3)[0]
        print(f"[{i}] START t={t-t0:.2f} type={typ} phone_type={pt} all_files_len={sz} raw={pl.hex(' ')}")
    elif mid==0x0d:
        print(f"[{i}] FILE_INFO data={data.hex(' ')} n_blocks={struct.unpack_from('<I',data,0)[0]}")
    elif mid==2:
        flen=struct.unpack_from("<I",data,0)[0]; nlen=struct.unpack_from("<H",data,4)[0]; name=data[6:6+nlen].decode("utf-8","replace")
        print(f"[{i}] FILE_START flen={flen} name={name} extra={data[6+nlen:].hex(' ')}")
        curfile=name; expected[name]=flen; got[name]=0; seqs=[]; nfiles+=1
        order.append(name)
    elif mid==4:
        seq=struct.unpack_from("<I",data,0)[0]; chunk=len(data)-4
        if not seqs: print(f"    first DATA seq={seq} chunk={chunk}")
        seqs.append(seq); got[curfile]+=chunk; nchunks+=1; total_bytes+=chunk
    elif mid==6:
        print(f"[{i}] FILE_END {curfile}: got={got[curfile]} expected={expected[curfile]} nseq={len(seqs)} seq_first={seqs[0] if seqs else None} seq_last={seqs[-1] if seqs else None} data={data.hex(' ')}")
        curfile=None
    elif mid==8:
        print(f"[{i}] END data={data.hex(' ')}")
    else:
        print(f"[{i}] OTHER mid={mid:#x} dlen={dlen} data={data[:80].hex(' ')}")
for i,(idx,t,pl) in enumerate(msgs): on_msg(i,idx,t,pl)
print("files",nfiles,"declared total",sum(expected.values()),"data bytes",total_bytes,"chunks",nchunks,"writes",len(s))
# sum extracted files
tot=0
for r,ds,fs in os.walk("capture_analysis/wf_ex00712"):
    for f in fs: tot+=os.path.getsize(os.path.join(r,f))
print("extracted disk bytes",tot)
