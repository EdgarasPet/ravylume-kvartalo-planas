"""Preserve source silhouette, tree count, shadow position and lawn pitch."""
from copy import deepcopy
from xml.etree import ElementTree as ET

CANOPY='k10-existing-leaf-light'
GRASS='site-finish-lawn-_23859c76'
def fragment(x):
    e=deepcopy(x)
    for node in e.iter():node.tag=node.tag.rsplit('}',1)[-1]
    return ET.tostring(e,encoding='unicode')
def build(root):
    p=deepcopy(next(x for x in root.iter() if x.get('id')==GRASS))
    assert len(p)==129 and p[0].get('fill')=='#859c76'
    for blade in p[1:]:
        blade.set('stroke','#bfd19d' if blade.get('stroke')=='#d7e3ab' else '#557353')
        blade.set('opacity','0.43')
        blade.set('stroke-width',f"{float(blade.get('stroke-width'))*.78:.5f}")
    out=[dict(op='replace_definition',object_id='svg:'+GRASS,xml=fragment(p))]
    grad=(f'<radialGradient id="{CANOPY}" cx="37%" cy="31%" r="74%">'
          '<stop offset="0" stop-color="#98ad80"/><stop offset="0.65" stop-color="#79966b"/>'
          '<stop offset="1" stop-color="#617e60"/></radialGradient>')
    out.append(dict(op='replace_definition',object_id='svg:'+CANOPY,create=True,xml=grad))
    for oid in ['h-foliage-f88132bf-outer','h-foliage-11c19a2b-outer']:
        group=deepcopy(next(x for x in root.iter() if x.get('data-object-id')==oid))
        for child in group:
            part=child.get('data-part','')
            if part.startswith('canopy-foliage-'):
                child.set('fill',f'url(#{CANOPY})')
                child.set('fill-opacity',{'canopy-foliage-1':'.78','canopy-foliage-2':'.58'}.get(part,'.38'))
            elif part=='canopy-lower-shade':
                child.set('fill','#3e624e')
                child.set('fill-opacity','0.48')
        out.append(dict(op='replace_object',object_id=oid,xml=fragment(group)))
    return out
