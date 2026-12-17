import zipfile
z=zipfile.ZipFile('apk_analysis/dafit.apk')
for i in z.infolist():
    n=i.filename
    if n.startswith('assets/') or n.endswith('.db') or n.endswith('.sqlite') or n.endswith('.json') or n.endswith('.txt') or 'band' in n.lower() or 'watch' in n.lower():
        print(i.file_size, n)
