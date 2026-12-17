from pathlib import Path
import struct
p=Path('test_ezip/gif56/tiny.agif')
b=p.read_bytes()
print('size',len(b))
print(' '.join(f'{x:02x}' for x in b[:96]))
# also list all files under test_ezip
for f in Path('test_ezip').rglob('*'):
    if f.is_file(): print(f, f.stat().st_size)
