#!/usr/bin/env python3
"""Read-only acceptance of KL-Z001 capacity geometry, 6 W + 6 E + 2 N.

Measures the supplied SVG, not its bay-count metadata. A separate manoeuvre
audit is required. This is not a real-world or regulatory certificate.
Only the selected JSON evidence file is written.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
HELPER = HERE/'KL-Z001-layout-audit.py'
spec = importlib.util.spec_from_file_location('court_geometry_helpers', HELPER)
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

TOL = 0.000002  # SVG rounding tolerance, not construction tolerance.
BASE = 'f9bbc222-1eb7-4dc4-b981-2ea3b1bd75f0'
SERVICE = 'court61-service-strip'
WALK = 'court-redesign-walk-network'
WEST = 'court-redesign-row-west'
EAST = 'court-redesign-row-east'
NORTH = 'court-capacity-row-north'
VERGE = 'court-capacity-entry-verge'
REMOVED = {'court-refined-accessible-a', 'court-redesign-garden-east-north',
           'court-redesign-garden-west-south', 'court-redesign-garden-east-south'}
CHANGED = {BASE, SERVICE, WALK, WEST, EAST}
ADDED = {NORTH, VERGE}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def near(actual, expected, tolerance=TOL):
    return len(actual) == len(expected) and max(abs(a-b) for a,b in zip(actual,expected)) <= tolerance


def overlap(a,b):
    return min(min(a[2],b[2])-max(a[0],b[0]), min(a[3],b[3])-max(a[1],b[1])) > TOL


def world(u,v):
    return (g.ORIGIN[0]+g.C*u-g.S*v, g.ORIGIN[1]+g.S*u+g.C*v)


def quad(b):
    return [world(b[0],b[1]),world(b[2],b[1]),world(b[2],b[3]),world(b[0],b[3])]


def raw_reference(raw, ref):
    if ref.startswith('svg:'):
        matches=[n for n in raw.nodes if n.attributes.get('id') == ref[4:]]
        if len(matches) != 1:
            raise ValueError('Expected one raw SVG anchor '+ref)
        return raw.fragment(matches[0])
    return raw.fragment(raw.objects[ref])


def audit(before_bytes, after_bytes, registry):
    old, new = g._Document(before_bytes), g._Document(after_bytes)
    old_raw, new_raw = g.ByteDocument(before_bytes), g.ByteDocument(after_bytes)
    zone = next(z for z in registry['zones'] if z['id']=='small-courtyard')
    boundary = g._boundary(new, zone)
    checks=[]
    result={'schema':'ravylume.capacity-layout.v1','baseline_hash':sha(before_bytes),
            'candidate_hash':sha(after_bytes),'checks':checks,'metrics':{},'warnings':[],
            'limits':['Drawing coordinates only; no cadastral, as-built or whole-site accessibility certificate.',
                      'Parking manoeuvres and main-street pedestrian/service safety are separate checks.',
                      'The southern pedestrian pavement supplies the end margins; its real level and use remain unverified.']}
    def check(name, ok, **details):
        checks.append({'name':name,'ok':bool(ok),**details})

    check('fixed_work_boundary', g._boundary(old,zone)==boundary)
    anchors=zone['protected_object_ids']
    altered=[ref for ref in anchors if old.anchor_signature(ref)!=new.anchor_signature(ref)]
    check('all_protected_anchor_geometry_fixed', not altered, count=len(anchors),changed=altered)
    altered_raw=[ref for ref in anchors if raw_reference(old_raw,ref)!=raw_reference(new_raw,ref)]
    check('all_protected_anchor_fragments_byte_identical', not altered_raw,changed=altered_raw)
    altered_connections=[c['id'] for c in zone['connections'] if
        old.reference_geometry_signature(c['geometry_ref'])!=new.reference_geometry_signature(c['geometry_ref'])]
    check('all_external_connections_fixed',not altered_connections,count=len(zone['connections']),changed=altered_connections)
    old_defs,new_defs=g.raw_definitions(old_raw),g.raw_definitions(new_raw)
    check('all_svg_definitions_unchanged',old_defs==new_defs,count=len(new_defs))
    check('court_footprint_unchanged',
          g.points(old,g.one_part(old,BASE,'court-footprint'))==g.points(new,g.one_part(new,BASE,'court-footprint')))
    old_ids,new_ids=set(old_raw.objects),set(new_raw.objects)
    modified={i for i in old_ids & new_ids if old_raw.fragment(old_raw.objects[i])!=new_raw.fragment(new_raw.objects[i])}
    check('native_changes_scoped',modified==CHANGED and old_ids-new_ids==REMOVED and new_ids-old_ids==ADDED,
          modified=sorted(modified),removed=sorted(old_ids-new_ids),added=sorted(new_ids-old_ids))
    result['metrics']['native_groups']={'before':len(old_ids),'after':len(new_ids),
        'modified':len(modified),'removed':len(old_ids-new_ids),'added':len(new_ids-old_ids),
        'byte_identical':len((old_ids & new_ids)-modified)}

    measured={}
    expected={WEST:([6.20001,6.2,11.20001,21.2],6,5.,2.5),
              EAST:([19.2,6.2,24.2,21.2],6,5.,2.5),
              NORTH:([8.2,.7,22.2,2.7],2,7.,2.)}
    all_bays=[]
    for owner,(bounds,count,u_size,v_size) in expected.items():
        row=g.rectangle(new,g.one_part(new,owner,'parking-surface'))
        bay_nodes=g.parts(new,owner,'bay-surface')
        bays=[g.rectangle(new,n) for n in bay_nodes]
        measured[owner]=row['uv_bbox']
        valid=len(bays)==count and all(abs(x['u_size_m']-u_size)<=TOL and abs(x['v_size_m']-v_size)<=TOL for x in bays)
        check(owner+'_actual_bay_count_and_sizes',valid,actual_count=len(bays),
              actual_sizes_uv_m=[[x['u_size_m'],x['v_size_m']] for x in bays])
        check(owner+'_actual_row_surface',near(row['uv_bbox'],bounds),uv_bbox=row['uv_bbox'])
        check(owner+'_bays_tessellate_row',
              abs(sum(x['u_size_m']*x['v_size_m'] for x in bays)-row['u_size_m']*row['v_size_m'])<=.0001
              and not any(overlap(a['uv_bbox'],b['uv_bbox']) for i,a in enumerate(bays) for b in bays[i+1:]),
              all_use_ordinary=all(n.get('data-use')=='ordinary' for n in bay_nodes))
        all_bays.extend((owner,b['uv_bbox']) for b in bays)
    check('fourteen_actual_bays',len(all_bays)==14,actual_count=len(all_bays))
    bay_conflicts=[(ao,bo) for i,(ao,a) in enumerate(all_bays) for bo,b in all_bays[i+1:] if overlap(a,b)]
    check('parking_bays_do_not_overlap',not bay_conflicts,conflicts=bay_conflicts)

    door=g.rectangle(new,g.one_part(new,NORTH,'door-clear-strip'))
    check('north_complete_0_75m_door_strip',near(door['uv_bbox'],[8.2,-.05,22.2,.7]),
          actual_uv_bbox=door['uv_bbox'],actual_width_m=door['v_size_m'])
    north_lane=[measured[NORTH][0],measured[NORTH][3],measured[NORTH][2],min(measured[WEST][1],measured[EAST][1])]
    check('north_complete_3_5m_approach_lane',north_lane[3]-north_lane[1]>=3.5-TOL
          and g.polygon_contains(boundary,quad(north_lane)),uv_bbox=north_lane,actual_depth_m=north_lane[3]-north_lane[1])
    result['metrics']['north_lane']=north_lane

    # Known hard features are separate from pavement/paint that may be shared.
    hard=[]
    old_service_nodes=list(new.resolve(SERVICE))
    fixed_buildings=set(zone.get('protected_footprint_ids',[]))
    for record in new.records:
        part=record.element.get('data-part','')
        is_hard=(record.owner in fixed_buildings
                 or record.owner=='d1404555-9f35-4da3-9b2f-e4de92ead552'
                 or record.owner==SERVICE and record.element in set(old_service_nodes[1:31])
                 or part in {'wheel-stop','rear-curb','narrow-entry-verge-curb','garden-footprint','low-shrub','low-groundcover'}
                 or record.element.get('id','') in {'court-fixed-south-curb-base','court-fixed-south-curb-finish'})
        shape=g._shape(record) if is_hard else None
        if g.has_paint(shape):
            hard.append((record.owner,part or str(record.key),g.paint_uv_bounds(record,shape)))
    reserves={'north-door':door['uv_bbox'],'north-lane':north_lane,
              'west-north':[measured[WEST][0],measured[WEST][1]-.6,measured[WEST][2],measured[WEST][1]],
              'east-north':[measured[EAST][0],measured[EAST][1]-.6,measured[EAST][2],measured[EAST][1]],
              'west-south':[measured[WEST][0],measured[WEST][3],measured[WEST][2],measured[WEST][3]+.6],
              'east-south':[measured[EAST][0],measured[EAST][3],measured[EAST][2],measured[EAST][3]+.6]}
    conflicts=[{'reserve':name,'owner':owner,'part':part,'bounds':bounds} for name,b in reserves.items()
               for owner,part,bounds in hard if overlap(b,bounds)]
    check('complete_reserves_clear_of_known_hard_features',not conflicts,conflicts=conflicts)
    check('complete_reserves_inside_fixed_boundary',all(g.polygon_contains(boundary,quad(b)) for b in reserves.values()))
    south_points=g.points(new,g.one_part(new,WALK,'south-walk'))
    check('south_0_6m_margins_supported_by_fixed_walk',all(g.polygon_contains(south_points,quad(reserves[n]))
          for n in ['west-south','east-south']),margins={n:reserves[n] for n in ['west-south','east-south']})
    result['metrics']['complete_clearance_reserves']=reserves
    result['warnings'].append({'code':'north_door_margin_tight',
        'message':'Near U8.2 the 0.75 m strip has only about 5.3 mm beyond its nominal width before the drawn garden kerb. This is a drawing check, not an as-built tolerance.'})

    outside=[]; beyond_own=[]; row_paint={i:[] for i in expected}
    envelopes={**{i:v[0] for i,v in expected.items()},NORTH:[8.2,-.05,22.2,2.7]}
    for record in new.records:
        if record.owner not in set(expected)|{VERGE}:continue
        shape=g._shape(record)
        if shape and not g._shape_inside(shape,boundary):outside.append(record.key)
        if not g.has_paint(shape):continue
        box=g.paint_uv_bounds(record,shape)
        if record.owner in expected:
            row_paint[record.owner].append(box);envelope=envelopes[record.owner]
            if box[0]<envelope[0]-TOL or box[1]<envelope[1]-TOL or box[2]>envelope[2]+TOL or box[3]>envelope[3]+TOL:
                beyond_own.append(record.key)
    check('parking_and_entry_verge_paint_inside_zone',not outside,outside=outside)
    check('parking_details_within_own_envelopes',not beyond_own,outside=beyond_own)
    aisle=min(b[0] for b in row_paint[EAST])-max(b[2] for b in row_paint[WEST])
    check('approximately_8m_central_painted_clearance',abs(aisle-7.99999)<=TOL,actual_m=aisle,
          note='West row is deliberately inset 0.00001 m from the rounded historical boundary.')

    before_service=list(old_raw.objects[SERVICE].children);after_service=list(new_raw.objects[SERVICE].children)
    bins_same=len(after_service)==31 and all(old_raw.fragment(a)==new_raw.fragment(b)
        for a,b in zip(before_service[7:31],after_service[7:31]))
    check('six_bins_24_primitives_byte_identical',bins_same,count=24)
    check('platform_and_five_dividers_byte_identical',all(old_raw.fragment(a)==new_raw.fragment(b)
        for a,b in zip(before_service[1:7],after_service[1:7])))
    apron=g.points(new,g.one_part(new,SERVICE,'service-apron'));apron_uv=[g.uv(p) for p in apron]
    platform=g.points(new,list(new.resolve(SERVICE))[1]);platform_uv=[g.uv(p) for p in platform]
    check('rear_bin_apron_clipped_to_4_55',abs(max(p[0] for p in apron_uv)-4.55)<=TOL
          and g.polygon_contains(boundary,apron) and g.polygon_contains(apron,platform),uv_points=apron_uv)
    result['metrics']['bin_rear']={'platform_max_u_m':max(p[0] for p in platform_uv),
        'apron_max_u_m':max(p[0] for p in apron_uv),
        'minimum_remaining_apron_m':max(p[0] for p in apron_uv)-max(p[0] for p in platform_uv),
        'gap_platform_to_west_parking_m':measured[WEST][0]-max(p[0] for p in platform_uv),
        'former_rear_pavement_reclassified':'drive surface; no dedicated rear pedestrian route claimed'}
    inside_old_apron_parts=g._linear_paths(g.one_part(new,WALK,'internal-drive-surface').get('d'))
    check('rear_drive_surface_has_two_closed_components',len(inside_old_apron_parts)==2 and all(c for p,c in inside_old_apron_parts))
    verge=g.points(new,g.one_part(new,VERGE,'entry-verge-footprint'));verge_uv=[g.uv(p) for p in verge]
    verge_south=max(p[1] for p in verge_uv);apron_north=min(p[1] for p in apron_uv)
    curb_south=max(b[3] for owner,part,b in hard if part=='narrow-entry-verge-curb')
    throat=apron_north-max(verge_south,curb_south)
    check('3_5m_internal_entry_throat',throat>=3.5-TOL,actual_m=throat,
          note='Internal throat; preserved outer W-ENTRY geometry is not claimed to have changed.')
    join=g.rectangle(new,g.one_part(new,WALK,'north-verge-flush-join'))
    check('north_external_connection_has_open_flush_join',near(join['uv_bbox'],[6.2,0,8,.1]))

    remnants=[]
    forbidden={'accessible-symbol','accessible-symbol-field','accessible-marking','transfer-hatching',
               'crossing-paint','entrance-crossing','service-garden-north','service-garden-south','garden-footprint'}
    local_owners={BASE,SERVICE,WALK,WEST,EAST,NORTH,VERGE}
    for record in new.records:
        if record.owner in local_owners and record.element.get('data-part') in forbidden:
            remnants.append((record.owner,record.element.get('data-part')))
    check('removed_accessibility_crossing_and_internal_garden_remnants_absent',not remnants
          and not (REMOVED & set(new.objects)),remnants=remnants)
    underlay=g.one_part(new,WALK,'retained-pavement-underlay')
    check('retained_underlay_explicitly_passive',underlay.get('data-function')=='passive-underlay'
          and g.points(old,g.one_part(old,WALK,'west-walk'))==g.points(new,underlay))
    result['warnings'].append({'code':'retained_underlay_render_seam',
        'message':'A faint antialias seam above the west row corresponds to a retained historic underlay and 0.00001 m paint inset, not a reinstated broad pedestrian walkway.'})
    engine=g.validate_zone_change(before_bytes,after_bytes,registry,{'zone_id':'KL-Z001'})
    check('engine_zone_guard',engine['ok'],errors=engine.get('errors',[]))
    result['passed_checks']=sum(c['ok'] for c in checks);result['total_checks']=len(checks)
    result['ok']=result['passed_checks']==result['total_checks']
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',required=True,type=Path)
    parser.add_argument('--candidate',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    output=args.output.resolve()
    allowed=HERE/'KL-Z001-capacity-layout-2026-12-08.json'
    if output!=allowed.resolve() and not output.is_relative_to((REPO/'.map-work').resolve()):
        parser.error('Write the designated evidence JSON or a report below .map-work.')
    if output in {args.baseline.resolve(),args.candidate.resolve(),Path(__file__).resolve()}:
        parser.error('Evidence must not overwrite an input.')
    registry_bytes=(REPO/'map_engine/registry.json').read_bytes()
    result=audit(args.baseline.read_bytes(),args.candidate.read_bytes(),json.loads(registry_bytes))
    result.update(baseline=str(args.baseline.resolve()),candidate=str(args.candidate.resolve()),
                  registry_hash=sha(registry_bytes),script_sha256=sha(Path(__file__).read_bytes()),
                  helper_sha256=sha(HELPER.read_bytes()))
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'ok':result['ok'],'passed':result['passed_checks'],'total':result['total_checks'],
        'candidate_hash':result['candidate_hash'],'report':str(output),
        'failed':[c for c in result['checks'] if not c['ok']]},ensure_ascii=False,indent=2))
    return 0 if result['ok'] else 1


if __name__=='__main__':
    raise SystemExit(main())
