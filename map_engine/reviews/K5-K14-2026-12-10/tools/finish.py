from copy import deepcopy
from xml.etree import ElementTree as ET
def xml(e):
    for n in e.iter(): n.tag=n.tag.split('}')[-1]
    return ET.tostring(e,encoding='unicode')
def build(root):
    ops=[]
    for el in root.iter():
        key=el.get('id','')
        if key=='site-finish-pavement-_23df846c':
            p=deepcopy(el)
            for c in p[1:]:
                c.set('opacity',str(round(float(c.get('opacity','1'))*.27,3)))
                c.set('r',str(round(float(c.get('r'))*.68,5)))
            ops.append(dict(op='replace_definition',object_id='svg:'+key,xml=xml(p)))
    # Match the actual north kerb and carry the last paver course to the edge.
    # Existing 6 stall limits and vehicle aisle untouched.
    bays=next(n for n in root.iter() if n.get('data-object-id')=='inner-court-west-bays')
    ops.append(dict(op='set_attributes',object_id=bays.get('data-object-id'),target=[0],attributes={'d':'M8.961 239.318 L10.105 223.458 L10.199 221.838 L10.138 221.902 L10.023 222.004 L9.9 222.105 L9.768 222.205 L5.197 222.052 L3.913 238.954 Z'}))
    return ops

