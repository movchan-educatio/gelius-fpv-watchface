t=open('sdk_refs/ezipa_dec.c',encoding='utf-8',errors='ignore').read().splitlines()
for i in range(529,820):
    print(f'{i+1}: {t[i]}')
