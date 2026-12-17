import json
d=json.load(open('faces_api/faces_0_60.json',encoding='utf-8'))
print(type(d))
if isinstance(d,dict):
    print(d.keys())
    for k,v in d.items():
        print(k, type(v), (len(v) if hasattr(v,'__len__') else ''))
        break
    # print compact summary
    def walk(o,pre=''):
        if isinstance(o,dict):
            for k,v in o.items():
                if isinstance(v,(dict,list)): walk(v,pre+'/'+str(k))
                else: print(pre+'/'+str(k),'=',repr(v)[:120])
        elif isinstance(o,list):
            print(pre,'list len',len(o))
            if o: walk(o[0],pre+'[0]')
    walk(d)
