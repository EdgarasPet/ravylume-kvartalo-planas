import sys,importlib,json,time
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from map_engine import patches as p,zones as z
import xml.etree.ElementTree as ET
src=Path('planas/map.svg').read_bytes()
registry=json.loads(Path('map_engine/registry.json').read_bytes())
ops=[]
for name in sys.argv[1:]:
 batch=importlib.import_module(name).build(ET.fromstring(src))
 print(name,len(batch),flush=True)
 ops+=batch
req={'title':'K5–K14 · Liepojos kvartalo jungtys, dangos ir ženklinimas','reason':'Pagal 7 pateiktus vaizdus išvalyti sandūras ir grafikos dubliavimą. Esamos prieigos ir atramos išsaugomos. Grafiniai sprendimai nėra matavimai vietoje.','operations':ops}
prefix=Path('.map-work/k5-all')
prefix.with_suffix('.json').write_text(json.dumps(req,ensure_ascii=False,indent=1),encoding='utf8')
