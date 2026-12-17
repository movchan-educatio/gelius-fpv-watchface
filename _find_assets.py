import os
for root,dirs,files in os.walk('.'):
    if any(x in root for x in ['dafit_src','jadx','SiFli-SDK','.git']):
        dirs[:]=[]; continue
    for f in files:
        low=f.lower()
        if any(k in low for k in ['frame','hud','skeleton','cyber','anim','face','apng','gif']) and not low.endswith(('.class','.java')):
            print(os.path.join(root,f), os.path.getsize(os.path.join(root,f)))
