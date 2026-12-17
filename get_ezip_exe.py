import urllib.request,os
url='https://raw.githubusercontent.com/OpenSiFli/SiFli-SDK/master/tools/png2ezip/ezip.exe'
try:
    d=urllib.request.urlopen(url,timeout=60).read()
    open('sdk_refs/ezip.exe','wb').write(d); print('downloaded',len(d),d[:2])
except Exception as e: print('ERR',e)
