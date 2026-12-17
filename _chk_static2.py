import struct
b=open('test_ezip/hud_static_bin2/hud_static_rgba.bin','rb').read()
print('size',len(b))
for i in range(0,min(0x40,len(b)),16):
    print(f'{i:04x}:',b[i:i+16].hex(' '),' ',''.join(chr(c) if 32<=c<127 else '.' for c in b[i:i+16]))
res_hdr=struct.unpack_from("<I",b,0)[0]
fmt=res_hdr&0x1f; w=(res_hdr>>10)&0x7ff; h=(res_hdr>>21)&0x7ff
print(f'resource header: fmt={fmt} w={w} h={h}')
stream=b[4:]
declared_size,control,depth,block_rows_hdr,flags,sw,sh,filt=struct.unpack_from(">IBBBBHHB",stream,0)
print(f"stream: declared_size={declared_size} control={control:#04x} depth={depth} w={sw} h={sh}")
