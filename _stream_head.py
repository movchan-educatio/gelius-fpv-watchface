import struct
b=open('capture_analysis/stream_0x12.bin','rb').read()
print('stream len',len(b))
for i in range(0,min(400,len(b)),16):
    print(f'{i:04x}:',b[i:i+16].hex(' '),' ',''.join(chr(c) if 32<=c<127 else '.' for c in b[i:i+16]))
