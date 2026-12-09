#!/usr/bin/env python3
"""Check or replay the immutable H vegetation graphic proposal without live mutations.

--check needs only the Python standard library. --replay additionally needs the
pinned requirements and Inkscape 1.4. The base is loaded from the recorded Git
commit, or from --base-svg after exact SHA-256 verification. Output always goes
into a scratch folder. This is not an approval/apply command.
"""
from pathlib import Path
import argparse,concurrent.futures,copy,hashlib,json,subprocess,sys,xml.etree.ElementTree as ET
PACKAGE=Path(__file__).resolve().parent
ROOT=PACKAGE.parents[2]
BASE_COMMIT='1a2031f7b9d0dda4a059c45d3c2e94638b1e2ff0'
BASE_SHA='bb1e90de7ad2718857cf3a7913dfbbee2de194f62f51625b6ec786a714cb1b98'
CANDIDATE_SHA='69cacd28ca1a1b09ed66c5cc8a465d20da420d007b326622229272deaf0d720d'
sha=lambda b:hashlib.sha256(b).hexdigest()

def check_payload():
    manifest=json.loads((PACKAGE/'file-manifest.json').read_text())
    for item in manifest['files']:
        path=(PACKAGE/item['path']).resolve()
        if not path.is_relative_to(PACKAGE):raise ValueError('Manifest path leaves package')
        data=path.read_bytes()
        if len(data)!=item['size'] or sha(data)!=item['sha256']:
            raise ValueError('Payload byte mismatch: '+item['path'])
    return {'status':'passed','payload_files':len(manifest['files'])}

def get_base(path):
    if path:
        raw=Path(path).read_bytes()
    else:
        try:raw=subprocess.run(['git','-C',str(ROOT),'show',BASE_COMMIT+':planas/map.svg'],check=True,capture_output=True).stdout
        except subprocess.CalledProcessError as e:
            raise ValueError('Recorded G commit is missing locally. Supply --base-svg from that exact commit.') from e
    if sha(raw)!=BASE_SHA:raise ValueError('Expected exact G base '+BASE_SHA)
    return raw

def replay(args):
    import numpy as np
    from PIL import Image,ImageFilter
    from shapely import contains_xy
    from shapely.geometry import Polygon,box
    from shapely.ops import unary_union
    sys.path.insert(0,str(ROOT))
    from map_engine.patches import _operation,_Document as PatchDocument
    from map_engine.zones import _linear_paths,_Document,validate_zone_change
    from map_engine.validation import validate_map
    ET.register_namespace('','http://www.w3.org/2000/svg')
    base=get_base(args.base_svg)
    out=Path(args.output).resolve()
    if out.is_relative_to(ROOT) and not out.is_relative_to(ROOT/'.map-work'):
        raise ValueError('Replay output inside repository must be under .map-work/')
    if out.exists() and any(out.iterdir()):raise ValueError('Choose an empty replay output directory')
    out.mkdir(parents=True,exist_ok=True)
    source_before=(ROOT/'planas/map.svg').read_bytes()
    registry=json.loads((ROOT/'map_engine/registry.json').read_text())
    bindings=json.loads((PACKAGE/'source-bindings.json').read_text())
    for relative,expected in bindings['engine_and_registry_sha256'].items():
        if sha((ROOT/relative).read_bytes())!=expected:
            raise ValueError('Engine/registry binding changed; review before replay: '+relative)
    candidate=base;checks=[];new_ids=set()
    for filename in ['request-outside-required.json','request-small-courtyard.json']:
        request=json.loads((PACKAGE/filename).read_text());previous=candidate
        for op in request['operations']:
            candidate,_=_operation(candidate,op);new_ids.add(op['object_id'])
        guard=validate_zone_change(previous,candidate,registry,request)
        if not guard['ok']:raise ValueError('Sequential zone guard failed: '+json.dumps(guard))
        checks.append({'request':filename,'zone_guard':guard})
    if sha(candidate)!=CANDIDATE_SHA:raise ValueError('Replayed candidate differs from reviewed exact bytes')
    (out/'before.svg').write_bytes(base);(out/'candidate.svg').write_bytes(candidate)
    validation=validate_map(ROOT,out/'candidate.svg')
    if not validation['ok']:raise ValueError('Candidate source validation failed')
    before_doc,after_doc=PatchDocument(base),PatchDocument(candidate)
    if set(after_doc.objects)-set(before_doc.objects)!=new_ids:raise ValueError('Added object set differs')
    for identity,node in before_doc.objects.items():
        n=after_doc.objects[identity]
        if base[node.start:node.end]!=candidate[n.start:n.end]:raise ValueError('Original object changed: '+identity)
    bz,az=_Document(base),_Document(candidate)
    original_keys={r.key for r in bz.records}
    old_records={r.key:r for r in bz.records}
    for r in az.records:
        if r.key in original_keys and bz.signature(old_records[r.key])!=az.signature(r):
            raise ValueError('Original leaf geometry/paint/reference changed')
    oldorder=[r.key for r in bz.records];neworder=[r.key for r in az.records if r.key in original_keys]
    if oldorder!=neworder:raise ValueError('Original leaf paint order changed')
    before,after=ET.fromstring(base),ET.fromstring(candidate)
    getdefs=lambda r:{e.get('id'):ET.tostring(e) for d in r.iter() if d.tag.endswith('defs') for e in d}
    if getdefs(before)!=getdefs(after):raise ValueError('Original definitions changed')
    parents={c:p for p in after.iter() for c in p}
    def poly(node):
        rings=[Polygon(p) for p,closed in _linear_paths(node.get('d','')) if closed]
        if not rings:return Polygon()
        result=rings[0]
        for p in rings[1:]:result=result.symmetric_difference(p)
        return result
    pattern=next(e for e in before.iter() if e.get('id')=='surveyed-turf-819a78')
    canopy=unary_union([poly(e).intersection(box(-85,90,155,330)) for e in pattern if e.tag.endswith('path')])
    owners={e.get('data-object-id'):e for e in before.iter() if e.get('data-object-id')}
    shapes=[];outside=0.0;new_paths=0
    for node in after.iter():
        if node.get('data-object-id') not in new_ids:continue
        receiver_id=node.get('data-source-receiver');receiver=owners[receiver_id]
        turf=unary_union([poly(e) for e in receiver.iter() if e.get('fill')=='url(#surveyed-turf-819a78)'])
        parent=parents[node];sibs=list(parent);idx=sibs.index(node)
        prev=[e for e in sibs[:idx] if e.get('data-object-id') in owners][-1]
        if prev.get('data-object-id')!=receiver_id:raise ValueError('Receiver paint order changed')
        for p in node:
            g=poly(p);shapes.append(g);new_paths+=1
            extra=g.difference(canopy.intersection(turf)).area;outside+=extra
            if extra>1e-7:raise ValueError('New paint leaves original canopy/turf intersection')
    # Original visible-canopy mask retains every later occluder and source stroke.
    mask_doc=_Document(base)
    for r in mask_doc.records:
        if r.element.get('fill')!='url(#surveyed-turf-819a78)' and r.style.get('fill','black')!='none':r.element.set('fill','#ffffff')
        if r.style.get('stroke','none')!='none':r.element.set('stroke','#ffffff')
    for e in mask_doc.ids['surveyed-turf-819a78']:
        if e.tag.endswith('rect'):e.set('fill','#ffffff');e.set('fill-opacity','1')
        elif e.tag.endswith('path'):e.set('fill','#000000');e.set('fill-opacity','1');e.set('stroke','none')
    views=json.loads((PACKAGE/'render-manifest.json').read_text())['views'];jobs=[]
    for name,(view,width,height) in views.items():
        for state,drawing in [('before',before),('after',after),('visible-original-canopy',mask_doc.root)]:
            n=copy.deepcopy(drawing);n.set('viewBox',' '.join(map(str,view)));n.set('width',str(width));n.set('height',str(height));n.set('preserveAspectRatio','xMidYMid meet')
            p=out/f'{state}-{name}.svg';p.write_bytes(ET.tostring(n,encoding='utf-8',xml_declaration=True));jobs.append(p)
    def render(path):
        subprocess.run(['inkscape',str(path),'--export-filename='+str(path.with_suffix('.png')),'--export-background=#ffffff','--export-background-opacity=1'],check=True,capture_output=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(render,jobs))
    paint=unary_union(shapes);pixels=[]
    for name,(view,width,height) in views.items():
        a=np.array(Image.open(out/f'before-{name}.png').convert('RGB'));b=np.array(Image.open(out/f'after-{name}.png').convert('RGB'))
        mask=np.array(Image.open(out/f'visible-original-canopy-{name}.png').convert('RGB'))
        changed=np.any(a!=b,axis=2);ys,xs=np.nonzero(changed)
        scale=min(width/view[2],height/view[3]);ox=(width-scale*view[2])/2;oy=(height-scale*view[3])/2
        inside=contains_xy(paint.buffer(1.1/scale),(xs+.5-ox)/scale+view[0],(ys+.5-oy)/scale+view[1])
        visible=np.any(mask<254,axis=2);expanded=np.array(Image.fromarray((visible*255).astype('uint8')).filter(ImageFilter.MaxFilter(3)))>0
        row={'view':name,'changed_pixels':int(changed.sum()),'outside_finite_art_plus_1_1px_AA':int(np.count_nonzero(~inside)),'changed_outside_original_visible_canopy_mask':int(np.count_nonzero(changed&~visible)),'changed_outside_visible_canopy_plus_1px_AA':int(np.count_nonzero(changed&~expanded))}
        if row['outside_finite_art_plus_1_1px_AA'] or row['changed_outside_visible_canopy_plus_1px_AA']:raise ValueError('Pixel support failed: '+json.dumps(row))
        pixels.append(row)
    if (ROOT/'planas/map.svg').read_bytes()!=source_before:raise ValueError('Canonical source unexpectedly changed')
    result={'status':'passed','base_sha256':sha(base),'candidate_sha256':sha(candidate),'original_raw_groups_preserved':len(before_doc.objects),'original_leaf_signatures_and_order_preserved':len(original_keys),'new_graphic_groups':len(new_ids),'new_fill_paths':new_paths,'new_paint_outside_original_canopy_and_receiver_m2':outside,'new_plantings':0,'canonical_source_unchanged':True,'sequential_checks':checks,'source_validation':validation,'pixel_checks':pixels,'limits':['Source silhouette groups do not define new tree counts or trunk positions.','Declared native render views and antialiasing bounds only; live review remains separate.']}
    (out/'replay-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    return {'status':'passed','candidate_sha256':sha(candidate),'new_graphic_groups':len(new_ids),'new_fill_paths':new_paths,'output':str(out)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true');parser.add_argument('--replay',action='store_true')
    parser.add_argument('--base-svg');parser.add_argument('--output',default=str(ROOT/'.map-work/h-replay'))
    args=parser.parse_args()
    if not(args.check or args.replay):parser.error('Choose --check and/or --replay')
    result={'payload':check_payload()}
    if args.replay:result['replay']=replay(args)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
