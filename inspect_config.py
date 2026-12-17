import zipfile
z=zipfile.ZipFile('apk_analysis/dafit.apk')
d=z.read('assets/config.txt')
print(len(d), d[:120])
print(d[:120].hex(' '))
import collections
print('chars', collections.Counter(chr(c) if 32<=c<127 else hex(c) for c in d[:2000]).most_common(20))
