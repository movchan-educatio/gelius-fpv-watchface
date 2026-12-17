from loguru import logger
logger.remove()
import zipfile
from androguard.core.axml import ARSCParser
z=zipfile.ZipFile('apk_analysis/dafit.apk')
arsc=ARSCParser(z.read('resources.arsc'))
print([m for m in dir(arsc) if not m.startswith('_')])
pkg=arsc.get_packages_names()[0]
print('configs', arsc.get_configurations(pkg)[:3], len(arsc.get_configurations(pkg)))
# inspect RES_TABLE_TYPE_TYPE chunks
for t in arsc.values:
    pass
print(type(arsc.values))
