import zipfile, os
p="faces_api/face1.zip"
print(os.path.getsize(p))
print(open(p,"rb").read(64).hex(" "))
if zipfile.is_zipfile(p):
    z=zipfile.ZipFile(p)
    for i in z.infolist(): print(i.file_size, i.filename)
else:
    print("not zip")
