import os
for dp,dn,fn in os.walk('SiFli-SDK'):
    for f in fn:
        if 'ezip' in f.lower(): print(os.path.join(dp,f))
