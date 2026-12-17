import zipfile,os
z=zipfile.ZipFile('apk_analysis/dafit.apk')
print([n for n in z.namelist() if 'libezip' in n or n.endswith('.so')][:20])
# pull libezip
open('apk_analysis/libezip.so','wb').write(z.read('lib/arm64-v8a/libezip.so'))
print('saved', os.path.getsize('apk_analysis/libezip.so'))
