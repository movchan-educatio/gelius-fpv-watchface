import os,time,datetime
root=r'C:\Users\USER_UA\Desktop'
print('--- Desktop entries ---')
for n in sorted(os.listdir(root)):
    p=os.path.join(root,n)
    try:
        st=os.stat(p)
        print(datetime.datetime.fromtimestamp(st.st_mtime).strftime('%m-%d %H:%M'), 'DIR ' if os.path.isdir(p) else 'FILE', n)
    except Exception as e: print('ERR',n,e)
print('--- recent files (today) depth<=4 ---')
now=time.time()
for dp,dn,fn in os.walk(root):
    if dp.count(os.sep)-root.count(os.sep)>4: dn[:]=[]; continue
    if any(x in dp for x in ['node_modules','\\.git','dafit_src','jadx','SiFli-SDK','bt_capture']): dn[:]=[]; continue
    for f in fn:
        p=os.path.join(dp,f)
        try:
            st=os.stat(p)
            if now-st.st_mtime < 36*3600 and f.lower().endswith(('.png','.gif','.webp','.bmp','.jpg','.jpeg','.py','.json')):
                print(datetime.datetime.fromtimestamp(st.st_mtime).strftime('%H:%M'), st.st_size, p)
        except: pass
