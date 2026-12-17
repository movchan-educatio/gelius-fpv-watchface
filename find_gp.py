import json,re,sys,io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
cfg=json.load(open('apk_analysis/config.txt.dec',encoding='utf-8'))
print('total',len(cfg['list']))
for x in cfg['list']:
    s=json.dumps(x,ensure_ascii=False)
    if re.search(r'GP.?SW|SW.?010|GELIUS|AMAZWATCH|AMAZ', s, re.I):
        print('HIT', s[:1500])
# find all entries having chip SFL or mcu 86 count
sfl=[x for x in cfg['list'] if x.get('chip')=='SFL' or x.get('mcu')==86]
print('SFL count',len(sfl))
# distinct values for keys across config
for k in ['is_faces','face_number','chip','mcu']:
    from collections import Counter
    print(k, Counter(str(x.get(k)) for x in sfl).most_common(20))
