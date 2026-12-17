import json,re
cfg=json.load(open('apk_analysis/config.txt.dec',encoding='utf-8'))
print('total',len(cfg['list']))
# all SFL entries
for x in cfg['list']:
    if x.get('chip')=='SFL' or x.get('mcu')==86:
        print('SFL', x.get('id'), repr(x.get('name')), repr(x.get('cn_name')), 'mcu',x.get('mcu'),'chip',x.get('chip'),'lcm',x.get('lcm'),'shape',x.get('shape'),'is_faces',x.get('is_faces'),'face_number',x.get('face_number'),'pid',x.get('pid'),'version',x.get('version'),'screen_wake_up',x.get('screen_wake_up'),'is_screen',x.get('is_screen'))
print('--- pid 10131 ---')
for x in cfg['list']:
    if x.get('pid')==10131:
        print(x.get('id'),repr(x.get('name')),repr(x.get('cn_name')),'mcu',x.get('mcu'),'chip',x.get('chip'),'lcm',x.get('lcm'),'shape',x.get('shape'),'is_faces',x.get('is_faces'),'face_number',x.get('face_number'),'version',x.get('version'))
print('--- search names ---')
for x in cfg['list']:
    s=str(x.get('name'))+' '+str(x.get('cn_name'))
    if re.search(r'GP.?SW|GELIUS|AMAZWATCH|GT3',s,re.I):
        print('NAME',json.dumps(x,ensure_ascii=False))
print('--- fields containing face/watch/store ---')
ks=set()
for x in cfg['list']:
    for k in x: ks.add(k)
print(sorted(k for k in ks if re.search('face|watch|store|sif|plat|mcu|chip',k,re.I)))
