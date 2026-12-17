import urllib.request, json, time, sys
sys.stdout.reconfigure(encoding="utf-8")
out={}
for i in range(0,61):
    try:
        req=urllib.request.Request(f"https://api.moyoung.com/sifli/faces/{i}", headers={"User-Agent":"DaFit/2.5.0 (Android)"})
        r=urllib.request.urlopen(req, timeout=15).read().decode("utf-8","replace")
        try: j=json.loads(r)
        except: j={"raw":r}
        out[i]=j
        d=j.get("data") if isinstance(j,dict) else None
        if isinstance(d,dict):
            print(i, d.get("name"), "|", d.get("file"), "|", d.get("size"), "|", (d.get("remark_en") or "")[:70])
        else:
            print(i, str(j)[:100])
    except Exception as e:
        print(i, "ERR", e)
    time.sleep(0.1)
open("faces_api/faces_0_60.json","w",encoding="utf-8").write(json.dumps(out,ensure_ascii=False,indent=1))
