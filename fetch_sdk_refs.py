import urllib.request, os
base='https://raw.githubusercontent.com/OpenSiFli/SiFli-SDK/master/'
files=['middleware/include/ezipa_dec.h','middleware/ezipa_dec/ezipa_dec.c','middleware/lvgl/lvsf/lvsf_ezipa.c','middleware/lvgl/lvsf/lvsf_ezipa.h','tools/png2ezip/Help.txt','middleware/ezipa_dec/Kconfig','middleware/ezipa_dec/SConscript']
os.makedirs('sdk_refs',exist_ok=True)
for f in files:
    out='sdk_refs/'+os.path.basename(f)
    try:
        d=urllib.request.urlopen(base+f,timeout=30).read()
        open(out,'wb').write(d)
        print(f,len(d),'->',out)
    except Exception as e:
        print('ERR',f,e)
