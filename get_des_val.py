from loguru import logger
logger.remove()
import zipfile
from androguard.core.axml import ARSCParser
z=zipfile.ZipFile('apk_analysis/dafit.apk')
arsc=ARSCParser(z.read('resources.arsc'))
pkg=arsc.get_packages_names()[0]
for key in ['des_key','des_iv']:
    rid=arsc.get_res_id_by_key(pkg,'string',key)
    print(key,rid)
    print('res configs', arsc.get_res_configs(rid))
    print('resolved', arsc.get_resolved_res_configs(rid))
