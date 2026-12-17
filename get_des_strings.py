from androguard.core.apk import APK
import logging
logging.getLogger().setLevel(logging.ERROR)
a=APK('apk_analysis/dafit.apk')
for k,v in a.get_android_resources().get_resolved_strings().items():
    pass
# better: get_res_id
try:
    rid=a.get_android_resources().get_res_id('string','des_key')
    print('rid',rid)
except Exception as e: print(e)
# search all strings values
rs=a.get_android_resources()
for pkg in rs.get_packages_names():
    for loc in ['', 'en', 'en-rUS', 'uk', 'uk-rUA', 'ru', 'zh-rCN']:
        try:
            vals=rs.get_strings(pkg, loc)
            hits={k:v for k,v in vals.items() if isinstance(v,str) and k in ('des_key','des_iv')}
            if hits: print(pkg,loc,hits)
        except Exception as e: pass
