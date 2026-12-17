import re
t=open('sdk_refs/ezipa_dec.c',encoding='utf-8',errors='ignore').read()
# print function names and key parsing lines
for m in re.finditer(r'^(?:static\s+)?(?:int32_t|int|void|bool|uint32_t|ezipa_obj_t\s*\*)\s+([a-zA-Z0-9_]+)\s*\(', t, re.M):
    print(m.start(), m.group(1))
