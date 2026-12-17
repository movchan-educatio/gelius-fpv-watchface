for fn in ['capture_analysis/moy_user_bg.bin','test_ezip/gif56/tiny.agif']:
    b=open(fn,'rb').read()
    print('====',fn,len(b))
    for i in range(0,min(len(b),0x80),16):
        print(f'{i:04x}:',b[i:i+16].hex(' '))
