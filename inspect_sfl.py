import json,re
cfg=json.load(open('apk_analysis/config.txt.dec',encoding='utf-8'))
print('--- SFL entries ---')
for x in cfg['list']:
    if x.get('chip')=='SFL' or x.get('mcu')==86:
        print(x.get('id'),repr(x.get('name')),repr(x.get('cn_name')),'mcu',x.get('mcu'),'chip',x.get('chip'),'lcm',x.get('lcm'),'shape',x.get('shape'),'is_faces',x.get('is_faces'),'face_number',x.get('face_number'),'is_func',x.get('is_func'),'version',x.get('version'),'pid',x.get('pid'),'screens',x.get('screens_config'))
print('--- names GP-SW ---')
for x in cfg['list']:
    if re.search(r'GP.?SW|GELIUS|AMAZ', str(x.get('name'))+' '+str(x.get('cn_name')), re.I):
        print(x.get('id'),repr(x.get('name')),repr(x.get('cn_name')),'mcu',x.get('mcu'),'chip',x.get('chip'),'lcm',x.get('lcm'),'shape',x.get('shape'),'is_faces',x.get('is_faces'),'face_number',x.get('face_number'),'version',x.get('version'),'pid',x.get('pid'))
print('--- lcm 28 / 466? ---')
for x in cfg['list']:
    if x.get('lcm')==28:
        print(x.get('id'),repr(x.get('name')),'mcu',x.get('mcu'),'chip',x.get('chip'),'shape',x.get('shape'),'is_faces',x.get('is_faces'),'face_number',x.get('face_number'),'screens',x.get('screens_config'))
