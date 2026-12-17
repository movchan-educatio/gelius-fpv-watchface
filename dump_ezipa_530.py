t=open('sdk_refs/ezipa_dec.c',encoding='utf-8',errors='ignore').read().splitlines()
print('\n'.join(f'{i+1}: {t[i]}' for i in range(530,745)))
