import re
p=r"dafit_src/sources/com/example/dfulibrary/SifliDfuService.java"
lines=open(p,encoding="utf-8").read().splitlines()
print("lines",len(lines))
for i,l in enumerate(lines,1):
    if re.search(r'"(images_fs|/|\.bin|\.zip|watch|face|path|PATH|FILE|EXTRA|ACTION|action|start|source|file|cmd|CMD|write|sifli_sd)', l):
        print(i, l.strip()[:200])
