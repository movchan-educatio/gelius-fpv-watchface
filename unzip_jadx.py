import zipfile, os, sys, time
z=zipfile.ZipFile("jadx_with_jre.zip")
t=time.time()
z.extractall("jadx")
print("extracted", len(z.namelist()), "in", round(time.time()-t,1))
for root,dirs,files in os.walk("jadx"):
    for f in files:
        if f.lower().endswith((".bat",".exe")):
            print(os.path.join(root,f))
    if root.count(os.sep)>3: dirs[:]=[]
