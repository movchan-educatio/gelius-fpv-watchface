import zipfile,base64,subprocess,os
z=zipfile.ZipFile('apk_analysis/dafit.apk')
d=z.read('assets/config.txt')
b=base64.b64decode(d)
out=open('apk_analysis/config_des.bin','wb').write(b)
print('raw',len(b))
