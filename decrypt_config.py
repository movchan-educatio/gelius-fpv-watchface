from cryptography.hazmat.primitives.ciphers import Cipher, modes
from cryptography.hazmat.decrepit.ciphers.algorithms import TripleDES
b=open('apk_analysis/config_des.bin','rb').read()
key=('CB'+''.join(chr(i) for i in range(67,89))).encode()
iv=b'20160808'
d=Cipher(TripleDES(key), modes.CBC(iv)).decryptor()
pt=d.update(b)+d.finalize()
pad=pt[-1]
print('key',key,'pad',pad,'pt head',pt[:80])
if 1<=pad<=8: pt=pt[:-pad]
open('apk_analysis/config.txt.dec','wb').write(pt)
print('len',len(pt),pt[:300])
