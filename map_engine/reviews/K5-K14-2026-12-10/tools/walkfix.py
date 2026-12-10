"""Restore equal hardscape topology by eliminating a retraced 68.9 mm spur."""
import re
from shapely.geometry import Polygon
ID='facade-paving-south-walk-0'
def build(root):
    g=next(x for x in root.iter() if x.get('data-object-id')==ID)
    d=g[0].get('d')
    spur=' L58.945 250.305 L58.934 250.237 Z'
    assert d.endswith(' L58.934 250.237'+spur)
    after=d[:-len(spur)]+' Z'
    shape=lambda line:Polygon([tuple(map(float,p)) for p in re.findall(r'[ML]([-0-9.]+) ([-0-9.]+)',line)])
    old,new=shape(d),shape(after)
    assert not old.is_valid and new.is_valid and old.buffer(0).equals(new) and old.area==new.area
    return [dict(op='set_attributes',object_id=ID,target=[0],attributes={'d':after})]
