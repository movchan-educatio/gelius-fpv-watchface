import zipfile, re, struct
# inspect official face sample contents and strings
z=zipfile.ZipFile('faces_api/face1.zip')
for n in z.namelist():
    b=z.read(n)
    print(n,len(b),b[:32].hex(' '))
res=z.read('ex00001_res.so')
print('res ascii strings with anim/frame/ezip:')
ss=[(m.start(),m.group().decode('latin1')) for m in re.finditer(rb'[\x20-\x7e]{4,}', res)]
for off,s in ss:
    if re.search(r'anim|frame|ezip|ROM3|\.bin|img', s, re.I):
        print(hex(off),s[:120])
