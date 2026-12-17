import struct, os, collections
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
msgs=[]; buf=b""; ind=False
for idx,(t,v) in enumerate(s):
    assert v[0]==4, (idx,v[:8].hex())
    fl=v[1]
    if fl==0x00:
        tl=struct.unpack_from("<H",v,2)[0]; msgs.append((idx,t,v[4:4+tl]))
    elif fl==0x01:
        buf=v[4:]; ind=True
    elif fl==0x02:
        buf+=v[2:]
    elif fl==0x03:
        buf+=v[2:]; msgs.append((idx,t,buf)); buf=b""; ind=False
    else: raise Exception("flag")
print("msgs",len(msgs))
# parse messages
events=[]; curfile=None; fh=None; files=[]
bufs=collections.defaultdict(bytearray); expected={}
for idx,t,pl in msgs:
    mid,dlen=struct.unpack_from("<HH",pl,0); data=pl[4:4+dlen]
    assert len(data)==dlen, (mid,dlen,len(data))
    if mid==0:
        typ,pt,sz=struct.unpack_from("<BBI",data,0) if len(data)>=6 else (None,None,None)
        if len(data)>=7: typ=data[0]; pt=data[1]; sz=struct.unpack_from("<I",data,2)[0]
        events.append(("START",typ,pt,sz,data.hex(" ")))
        print("START raw",data.hex(" "),"type",typ,"phone",pt,"total",sz)
    elif mid==0x0d:
        print("FILE_INFO",data.hex(" "))
    elif mid==2:
        flen=struct.unpack_from("<I",data,0)[0]; nlen=struct.unpack_from("<H",data,4)[0]; name=data[6:6+nlen].decode("utf-8","replace")
        curfile=name; expected[name]=flen; bufs[name]=bytearray()
        print(f"FILE_START len={flen} name={name} trailing={data[6+nlen:].hex(' ')}")
    elif mid==4:
        seq=struct.unpack_from("<I",data,0)[0]; chunk=data[4:]
        if curfile is None: print("DATA without file!",seq,len(chunk)); continue
        bufs[curfile]+=chunk
        if seq<=2 or len(bufs[curfile])+len(chunk)>=expected[curfile]: pass
    elif mid==6:
        got=len(bufs[curfile]); exp=expected[curfile]
        print(f"FILE_END {curfile}: got={got} expected={exp} tail={data.hex(' ')}")
        # for small files, dump hex
        if exp<500: print("   content:", bytes(bufs[curfile]).hex(" "))
        out="capture_analysis/wf_ex00712/"+curfile.replace("/dynamic_app/watchface/","").lstrip("/")
        os.makedirs(os.path.dirname(out),exist_ok=True)
        open(out,"wb").write(bufs[curfile])
        curfile=None
    elif mid==8:
        print("END msg", data.hex(" "))
    else:
        print("other msg",hex(mid),dlen,data[:60].hex(" "))
print("total declared",sum(expected.values()),"files",len(expected))
for k,v in expected.items(): print(f"  {v:7d} {k}")

