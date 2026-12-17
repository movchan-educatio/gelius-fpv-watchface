import re
t=open(r"dafit_src/sources/d4/a.java",encoding="utf-8").read().splitlines()
for i,l in enumerate(t,1):
    if re.search(r'\b(O|Z0|onCharacteristicChanged)\s*\(|BluetoothGattCharacteristic|0012|sifli|Sifli|ezip|dynamic|images', l):
        print(i, l[:180])
