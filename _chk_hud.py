import struct
b=open('test_ezip/hud8sf56/hud8.agif','rb').read()
print('size',len(b))
for i in range(0,min(0xa0,len(b)),16):
    print(f'{i:04x}:',b[i:i+16].hex(' '))
# parse: 4-byte leading hdr, then ezipa_hdr_t (16 bytes), anim_ctrl (8 bytes), palette, frame offset table
# leading
lead=b[:4]; print('leading:',lead.hex(' '))
# ezipa_hdr_t: data0[13], palette_num, data1[2]
hdr=b[4:20]
print('hdr bytes:',hdr.hex(' '))
palette_num=hdr[13]
print('palette_num:',palette_num)
anim=b[20:28]
frame_num, play_num = struct.unpack_from('<II', anim, 0)
print('frame_num:',frame_num,'play_num:',play_num)
# check color type: data0[4] & 0xF
print('color type:', hdr[4] & 0x0F)
print('frame offset table (8 frames *4 = 32 bytes) starts at 28:')
for j in range(frame_num):
    off=struct.unpack_from('<I', b, 28+j*4)[0]
    print(f'  frame {j} offset={off} (0x{off:04x})')
