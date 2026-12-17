import zipfile,re
z=zipfile.ZipFile('apk_analysis/dafit.apk')
d=z.read('resources.arsc')
i=d.find(b'des_iv')
print('offset',i, d[i-120:i+220])
# parse printable strings around
chunk=d[i-160:i+300]
for m in re.finditer(rb'[\x20-\x7e]{3,}', chunk):
    print(m.start()+i-160, repr(m.group().decode('latin1')))
