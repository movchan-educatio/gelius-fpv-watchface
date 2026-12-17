import zipfile,base64,re
z=zipfile.ZipFile('apk_analysis/dafit.apk')
d=z.read('assets/config.txt')
print('len',len(d),'mod4',len(d)%4,'tail',d[-40:])
b=base64.b64decode(d)
print('b64 bytes',len(b),b[:32].hex(' '))
print('entropy-ish unique',len(set(b)))
# try xor single byte to see gzip/JSON
for k in range(256):
    x=bytes(c^k for c in b[:20])
    if x[:2] in (b'\x1f\x8b',b'{\x22',b'[{',b'\x78\x9c') or x[:1] in b'{[':
        print('key',k,x)
