import importlib.util, struct, glob
spec = importlib.util.spec_from_file_location("u", "upload_moy_bg.py")
u = importlib.util.module_from_spec(spec); spec.loader.exec_module(u)

# rebuild captured phone->watch stream S (same logic as parse_proto2.py)
p = glob.glob(r"bt_capture\**\*.pklg", recursive=True)[0]
d=open(p,'rb').read(); pos=0; frames=[]
while pos+4<=len(d):
    ln=struct.unpack_from(">I",d,pos)[0]; rec=d[pos+4:pos+4+ln]
    if len(rec)>=10:
        t,s,pl=struct.unpack_from(">II",rec,0)[0]+struct.unpack_from(">II",rec,0)[1]/1e6, rec[8], rec[9:]
        if s in (2,3) and len(pl)>=4:
            h=int.from_bytes(pl[0:2],"little")&0xfff; l=int.from_bytes(pl[2:4],"little"); body=pl[4:4+l]
            if h==74 and len(body)>=5:
                l2len,cid=struct.unpack_from("<HH",body,0)
                if cid==4:
                    l2=body[4:4+l2len]
                    if l2 and l2[0]==0x52:
                        att=struct.unpack_from("<H",l2,1)[0]; v=l2[3:]
                        if att==0x12: frames.append(v)
    pos+=4+ln
# keep frames from the ctrl0 start (find 04000b0000000700020001)
start=None
for i,v in enumerate(frames):
    if v.startswith(bytes.fromhex("04000b00000007000200 01".replace(" ",""))): start=i; break
print("frames total", len(frames), "start frame", start, frames[start][:16].hex(' '))
S_cap=b"".join(frames[start:])
# find end2 marker 0400040008000000 and stop right after
end=S_cap.find(bytes.fromhex("0400040008000000"))
print("end2 at", end, "len S_cap", len(S_cap))
S_cap=S_cap[:end+8]

orig=open("capture_analysis/moy_user_bg.bin","rb").read()
tr=u.wrap_for_transfer(orig)
print("orig:", len(orig), "-> transfer:", len(tr), "identical to captured last payload?", tr==orig)
blocks=u.build_data_blocks(tr)
S_ours=u.build_ctrl0(len(tr))+u.build_ctrl1()+u.build_ctrl_path(len(tr))+b"".join(blocks)+u.build_ctrl_end1()+u.build_ctrl_end2()
print("S_ours len:", len(S_ours), "S_cap len:", len(S_cap), "byte-identical:", S_ours==S_cap)
if S_ours!=S_cap:
    for i,(a,b) in enumerate(zip(S_ours,S_cap)):
        if a!=b: print("first diff at", i, hex(a), hex(b)); break

hud=open("test_ezip/chip_sf55x/hud_static_rgba.bin","rb").read()
trh=u.wrap_for_transfer(hud)
print("hud:", len(hud), "-> transfer:", len(trh), "blocks:", len(u.build_data_blocks(trh)), "stream:", len(b"".join(u.build_data_blocks(trh))))
print("hud ctrl0:", u.build_ctrl0(len(trh)).hex(' '))
print("hud ctrl_path:", u.build_ctrl_path(len(trh))[:16].hex(' '))
print("hud crc:", trh[-4:].hex(' '))
