import re
t=open('sdk_refs/ezipa_dec.c',encoding='utf-8',errors='ignore').read()
print('LEN',len(t))
# print struct definitions at top
print(t[:6500])
