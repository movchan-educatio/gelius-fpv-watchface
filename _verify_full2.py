import importlib.util, struct, glob
spec = importlib.util.spec_from_file_location("u", "upload_moy_bg.py")
u = importlib.util.module_from_spec(spec); spec.loader.exec_module(u)

# --- captured phone writes (handle 0x12) from transfer START to END ---
p = glob.glob(r"bt_capture\**\*.pklg", recursive=True)[0]
d=open(p,'rb').read(); pos=0; att=[]
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]
    if ln==0 or pos+4+ln>len(d): break
    rec=d[pos+4:pos+4+ln]; pos+=4+ln
    if len(rec)<10: continue
    pl=rec[9:]; typ=rec[8]
    if typ not in (2,3) or len(pl)<8: continue
    h=int.from_bytes(pl[0:2],"little")&0xfff
    l=int.from_bytes(pl[2:4],"little"); body=pl[4:4+l]
    if h!=74 or len(body)<5: continue
    l2len,cid=struct.unpack_from("<HH",body,0)
    if cid!=4: continue
    l2=body[4:4+l2len]
    if l2 and l2[0]==0x52:
        att.append((typ,l2[1:3],l2[3:]))
# transfer writes on handle 0x13? earlier we saw handle 0x12; try whichever holds our START
ti=None
for i,(typ,h,v) in enumerate(att):
    if v.startswith(bytes.fromhex("04000b0000000700020001")):
        ti=i; hdata=h; break
print("transfer start write idx", ti, "handle", hdata.hex())
seq=[v for typ,h,v in att[ti:] if typ==2 and h==hdata]
# stop after END 0x08 frame (04 00 04 00 08 00 00 00)
for j,v in enumerate(seq):
    if v==bytes.fromhex("0400040008000000"): seq=seq[:j+1]; break
print("captured transfer ATT writes:", len(seq), "total bytes", sum(map(len,seq)))

# --- rebuild with our script at MTU 247 ---
orig=open("capture_analysis/moy_user_bg.bin","rb").read()
tr=u.wrap_for_transfer(orig)
assert tr==orig, "wrap(orig) != orig"
msgs=[u.build_ctrl0(len(tr)),u.build_ctrl1(),u.build_ctrl_path(len(tr))]
msgs+=[u.build_data_message(s,c) for s,c in u.split_data(tr)]
msgs+=[u.build_ctrl_end1(),u.build_ctrl_end2()]
ours=[]
for m in msgs: ours+=u.serial_segments(m,244)
print("ours ATT writes:", len(ours), "total bytes", sum(map(len,ours)))
print("write-by-write identical to capture:", ours==seq)
if ours!=seq:
    for i,(a,b) in enumerate(zip(ours,seq)):
        if a!=b: print("first diff write",i,len(a),len(b),a[:12].hex(),b[:12].hex()); break

# --- HUD ---
hud=open("test_ezip/chip_sf55x/hud_static_rgba.bin","rb").read()
trh=u.wrap_for_transfer(hud)
print("\nHUD raw",len(hud),"transfer",len(trh),"crc",trh[-4:].hex(" "))
hmsgs=[u.build_ctrl0(len(trh)),u.build_ctrl1(),u.build_ctrl_path(len(trh))]
hmsgs+=[u.build_data_message(s,c) for s,c in u.split_data(trh)]+[u.build_ctrl_end1(),u.build_ctrl_end2()]
for m in hmsgs[:3]+hmsgs[-2:]:
    segs=u.serial_segments(m,244); print(" msg",m[:4].hex(" "),"->",[len(s) for s in segs])
hs=[]
for m in hmsgs: hs+=u.serial_segments(m,244)
print("HUD ATT writes:",len(hs),"total",sum(map(len,hs)))
# every segment <= 244, data msgs 5 segments [244*4,68]
dm=[u.serial_segments(u.build_data_message(s,c),244) for s,c in u.split_data(trh)]
print("HUD block segment sizes:", set(tuple(len(x) for x in segs) for segs in dm))

# --- simulate watch receiver reassembly at max_value=244 and max_value=20 ---
def watch_reassemble(segments):
    # mirror of ble_serial_tran_set_cbk (category 0x04 only)
    out=[]; buf=None; total=0; off=0
    for val in segments:
        cate=val[0]; flag=val[1]
        if flag!=0 and buf is None:
            assert flag==1, ("first flag", flag)
            total=struct.unpack_from("<H",val,2)[0]; buf=bytearray(val[4:]); off=len(val)-4
        elif flag!=0 and buf is not None:
            assert cate==4
            assert off+(len(val)-2)<=total, ("over", off+len(val)-2, total)
            buf+=val[2:]; off+=len(val)-2
            if flag==3:
                assert off==total, ("assemble error", off, total)
                out.append(bytes(buf)); buf=None
        elif flag==0:
            buf=None
            out.append(bytes(val[4:4+struct.unpack_from("<H",val,2)[0]]))
    return out
for lim in (244, 20, 64):
    segs=[]
    for m in hmsgs: segs+=u.serial_segments(m,lim)
    assert all(len(s)<=lim for s in segs)
    got=watch_reassemble(segs)
    assert got==hmsgs, ("reassembly mismatch", lim)
    print(f"reassembly OK at ATT value limit {lim}: {len(segs)} ATT writes")
