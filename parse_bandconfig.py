import json,re
cfg=json.load(open('apk_analysis/config.txt.dec',encoding='utf-8'))
print(cfg.keys(), len(cfg.get('list',[])))
print('first item keys:', sorted(cfg['list'][0].keys()))
for x in cfg['list']:
    s=json.dumps(x,ensure_ascii=False)
    if re.search(r'GP-SW010|GP.?SW010|Gelius|SF562|Amazwatch', s, re.I):
        print('MATCH', json.dumps(x,ensure_ascii=False)[:1000])
# list distinct chips, mcu values, watch-related fields
from collections import Counter
print('mcu', Counter(x.get('mcu') for x in cfg['list']))
print('chip', Counter(x.get('chip') for x in cfg['list']))
print('keys containing face/watch:', sorted(set(k for x in cfg['list'] for k in x if re.search(r'face|watch|screen|lcm|mcu|chip|platform|id$|name|version',k,re.I))))
# search for any item with name containing 010 or SW
for x in cfg['list']:
    if re.search(r'SW0|SW1|SMART|WATCH|GT3|GELIUS', str(x.get('name',''))+str(x.get('cn_name','')), re.I):
        print('NAME',x.get('id'),x.get('name'),x.get('cn_name'),x.get('mcu'),x.get('chip'),x.get('lcm'),x.get('shape'))
