from capstone import *
from elftools.elf.elffile import ELFFile
import re
path='faces_api/face1.zip'
import zipfile
z=zipfile.ZipFile(path)
open('faces_api/ex00001.so','wb').write(z.read('ex00001.so'))
with open('faces_api/ex00001.so','rb') as f:
    elf=ELFFile(f)
    print('machine',elf.header.e_machine,'class',elf.elfclass)
    symtab=elf.get_section_by_name('.dynsym') or elf.get_section_by_name('.symtab')
    syms=[]
    for s in symtab.iter_symbols():
        if s.name:
            syms.append((s['st_value'],s['st_size'],s.name))
    print('nsyms',len(syms))
    for v,sz,n in syms:
        if any(k in n.lower() for k in ['anim','img','lv_','dlmodule','face','init','start','timer']):
            print(hex(v),sz,n)
    # strings
    d=open('faces_api/ex00001.so','rb').read()
    for m in re.finditer(rb'[\x20-\x7e]{4,}', d):
        s=m.group().decode('latin1')
        if re.search(r'anim|lv_|num|week|bg|res|img|clock|time|date|step|kcal|heart|bat', s, re.I):
            print('STR',hex(m.start()),s[:160])
