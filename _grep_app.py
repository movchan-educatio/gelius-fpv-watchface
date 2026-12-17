import os,re
roots=['dafit_src/sources']
pats=['CRPWatchFaceLayoutInfo','setCompressionType','x3.d','new d(','sifli_sd','0x84','b4','WatchFaceBackgroundInfo']
for pat in ['new d\\(\\)','x3\\.d','getCompressionType','setCompressionType','CRPWatchFaceBackgroundInfo','setBackgroundPictureMd5']:
    print('=====',pat)
    rx=re.compile(pat)
    n=0
    for root,dirs,files in os.walk('dafit_src/sources'):
        for f in files:
            if not f.endswith('.java'): continue
            p=os.path.join(root,f)
            try: lines=open(p,encoding='utf-8',errors='ignore').read().splitlines()
            except: continue
            for i,l in enumerate(lines,1):
                if rx.search(l):
                    print(f'{p}:{i}: {l.strip()[:220]}')
                    n+=1
                    if n>50: break
            if n>50: break
        if n>50: break
