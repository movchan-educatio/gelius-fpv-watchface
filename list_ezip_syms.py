from elftools.elf.elffile import ELFFile
import re
path='apk_analysis/libezip.so'
with open(path,'rb') as f:
    elf=ELFFile(f)
    for secname in ['.dynsym','.symtab']:
        sec=elf.get_section_by_name(secname)
        if not sec: continue
        print('===',secname,len(list(sec.iter_symbols())))
        syms=[]
        for s in sec.iter_symbols():
            if s.name and any(k in s.name.lower() for k in ['ezip','png','encode','decode']):
                syms.append((s['st_value'],s['st_size'],s.name))
        for v,sz,n in sorted(syms):
            print(hex(v),sz,n)
