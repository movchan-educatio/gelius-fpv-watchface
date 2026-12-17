from capstone import *
from elftools.elf.elffile import ELFFile
import sys, struct
path='apk_analysis/libezip.so'
with open(path,'rb') as f:
    elf=ELFFile(f)
    print('arch',elf.header.e_machine,'class',elf.elfclass,'bits',elf.elfclass)
    symtab=elf.get_section_by_name('.dynsym') or elf.get_section_by_name('.symtab')
    funcs=[]
    for s in symtab.iter_symbols():
        if 'png2Ezip' in s.name or 'sifliEzip' in s.name:
            print('SYM',s.name,hex(s['st_value']),s['st_size'],s['st_info']['type'])
            funcs.append((s.name,s['st_value'],s['st_size']))
    # find .text section and disassemble around exported function
    text=elf.get_section_by_name('.text')
    base=text['sh_addr']; data=text.data()
    for name,addr,size in funcs:
        off=addr-base
        md=Cs(CS_ARCH_ARM64, CS_MODE_ARM)
        print('=====',name,hex(addr),size)
        for ins in md.disasm(data[off:off+min(size if size else 400, 800)], addr):
            print(' %x: %-8s %s'%(ins.address,ins.mnemonic,ins.op_str))
