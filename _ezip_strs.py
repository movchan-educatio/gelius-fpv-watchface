import re
d=open('sdk_refs/ezip.exe','rb').read()
for m in re.finditer(rb'[ -~]{4,}', d):
    s=m.group().decode('ascii','ignore')
    if any(k in s.lower() for k in ['gif','apng','frame','anim','multi','usage','chip','sf5','ezipa']):
        print(s[:160])
