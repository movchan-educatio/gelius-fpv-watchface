import struct
b=open('test_ezip/hud_static_bin/hud_static.bin','rb').read()
print('size',len(b))
for i in range(0,min(0x80,len(b)),16):
    print(f'{i:04x}:',b[i:i+16].hex(' '),' ',''.join(chr(c) if 32<=c<127 else '.' for c in b[i:i+16]))
# parse like decode_ezip.py
res_hdr=struct.unpack_from("<I",b,0)[0]
fmt=res_hdr&0x1f; w=(res_hdr>>10)&0x7ff; h=(res_hdr>>21)&0x7ff
print(f'resource header: fmt={fmt} w={w} h={h}')
stream=b[4:]
declared_size,control,depth,block_rows_hdr,flags,sw,sh,filt=struct.unpack_from(">IBBBBHHB",stream,0)
print(f"stream: declared_size={declared_size} control={control:#04x} depth={depth} block_rows_hdr={block_rows_hdr} flags={flags} w={sw} h={sh} filter_mode={filt&0x0f}")
# compare to original
o=open('capture_analysis/moy_user_bg.bin','rb').read()
print('orig head:',o[:16].hex(' '))
