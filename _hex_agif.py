b=open('test_ezip/gif56/tiny.agif','rb').read()
for i in range(0,len(b),16):
    ch=b[i:i+16]
    print(f'{i:04x}:',ch.hex(' '),' ',''.join(chr(c) if 32<=c<127 else '.' for c in ch))
