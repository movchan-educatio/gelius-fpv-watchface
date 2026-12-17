import os,time,datetime
root=r'C:\Users\USER_UA\Desktop'
now=time.time(); out=[]
for dp,dn,fn in os.walk(root):
    if any(x in dp for x in ['node_modules','\\.git','dafit_src','jadx','SiFli-SDK','bt_capture','site-packages','AppData']): dn[:]=[]; continue
    for f in fn:
        if not f.lower().endswith(('.png','.gif','.webp','.apng','.bmp','.jpg','.jpeg')): continue
        p=os.path.join(dp,f)
        try:
            st=os.stat(p)
            if now-st.st_mtime < 72*3600:
                out.append((st.st_mtime,st.st_size,p))
        except: pass
print('recent images',len(out))
for mt,sz,p in sorted(out,reverse=True)[:120]:
    print(datetime.datetime.fromtimestamp(mt).strftime('%m-%d %H:%M'),sz,p)
