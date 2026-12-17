import json
d=json.load(open("jadx_rel.json",encoding="utf-8"))
print(d.get("tag_name"))
for a in d.get("assets",[]): print(a["name"], a["size"], a["browser_download_url"])
