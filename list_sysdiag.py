import tarfile, re, sys, time
p="sysdiagnose_2026_12_16_19_57_19+0200_iPhone_OS_iPhone_24A446_tar.gz"
t0=time.time()
out=open("sysdiag_list.txt","w",encoding="utf-8")
pat=re.compile(r"(dafit|crrepa|watch|bluetooth|logd|MobileBluetooth|sysdiagnose)", re.I)
hits=[]
with tarfile.open(p, "r|gz") as tf:
    for m in tf:
        out.write(m.name+"\n")
        if pat.search(m.name):
            hits.append((m.name,m.size))
out.close()
print("elapsed",round(time.time()-t0,1),"total entries written")
print("hits",len(hits))
for n,s in hits[:200]:
    print(s, n)
