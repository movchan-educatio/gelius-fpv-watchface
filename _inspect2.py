import struct
b=open('test_ezip/gif56/tiny.agif','rb').read()
for i in range(0,0x60): print(f'{i:02x}:{b[i]:02x}', end='  ' if (i+1)%8 else '\n')
print()
# guess frame block starts: repeated '13 08 20' pattern
import re
for m in re.finditer(b'\x13\x08\x20\x00\x00\x40\x00\x40', b):
    o=m.start(); print('pattern at',hex(o))
