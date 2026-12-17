from pathlib import Path
import struct
f=Path("capture_analysis/moy_user_bg.bin").read_bytes()
print("len",len(f))
res=struct.unpack_from("<I",f,0)[0]
print("resource header",hex(res),"h",(res>>21)&0x7ff,"w",(res>>10)&0x7ff,"fmt",res&0x1f,"res9:5",(res>>5)&0x1f)
inner_off=4
size,flags,depth,brows,bflags,w,h,filt=struct.unpack_from(">IBBBBHHB",f,inner_off)
print("inner size",size,"flags",hex(flags),"depth",depth,"block_rows",brows,"bflags",bflags,"w",w,"h",h,"filter",filt,"reserved",f[inner_off+13:inner_off+16].hex())
print("inner end (exclusive) if start at 4:",inner_off+size,"file len",len(f),"trailer bytes:",f[inner_off+size:].hex(' '))
brc,bc=struct.unpack_from(">HH",f,inner_off+16)
print("block_row_count",brc,"block_count",bc)
offs=struct.unpack_from(">"+str(bc)+"I",f,inner_off+20)
print("offsets rel to inner:",offs[:5],offs[-3:])
print("abs offsets:",[inner_off+o for o in offs[:5]],[inner_off+o for o in offs[-3:]])
print("inner table ends at inner",20+4*bc,"abs",inner_off+20+4*bc)
print("bytes inner 488..628:",f[inner_off+20+4*bc:inner_off+offs[0]].hex(' '))
for k in (0,1,2,3,116):
    a=inner_off+offs[k]; b=inner_off+(offs[k+1] if k+1<len(offs) else size)
    c=f[a:b]
    print(f"block {k} abs {a}..{b} len {len(c)} first16 {c[:16].hex(' ')} last12 {c[-12:].hex(' ')}")
print("last 64 bytes of file:", f[-64:].hex(' '))
