import zipfile,re
z=zipfile.ZipFile('apk_analysis/dafit.apk')
d=z.read('resources.arsc')
for pat in [b'des_key', b'des_iv']:
    for enc in ['utf-16le','utf-8']:
        p=pat.decode().encode(enc)
        idx=d.find(p)
        print(pat,enc,idx)
# dump utf16 strings around des_key occurrences
for m in re.finditer('des_'.encode('utf-16le'), d):
    i=m.start()
    print(i, d[i:i+120])
