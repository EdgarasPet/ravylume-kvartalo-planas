"""Compare actual browser output with the source scanner, outside the public viewer."""
from collections import defaultdict
from hashlib import sha256
from html import unescape
import json
from math import atan2, degrees, hypot, isfinite
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from map_engine.edge_quality import _lines


def observe(page):
    marker = '    prepareDrawing(canvas);'
    if page.count(marker) != 1:
        raise ValueError("Missing or ambiguous viewer initialization")
    probe = Path(__file__).with_name('inspect_rendered_edges.js').read_text(encoding='utf-8')
    chrome = shutil.which('google-chrome') or shutil.which('chromium') or shutil.which('chrome')
    if not chrome:
        chrome = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
    with TemporaryDirectory() as folder:
        path = Path(folder) / 'audit.html'
        # Record original stations in the disposable browser only. Matching
        # by element (not by group ID) handles several pairs within one owner.
        before = """const originalEnds = new WeakMap();
        for (const p of canvas.querySelectorAll('g[data-object-id] > path[stroke][fill="none"]')) {
          originalEnds.set(p, [0,p.getTotalLength()].map(s => {
            const q=p.getPointAtLength(s);
            return [q.x,q.y];
          }));
        }"""
        path.write_text(page.replace(marker, before+'\n'+marker+'\n'+probe+'\nreturn;'), encoding='utf-8')
        result = subprocess.run([chrome, '--headless', '--no-first-run', '--disable-background-networking',
                                 '--user-data-dir='+str(path.parent/'profile'), '--dump-dom', path.as_uri()],
                                capture_output=True, timeout=90, check=True)
        match = re.search(r'<pre id="edge-observations">(.*?)</pre>', result.stdout.decode('utf-8'), re.S)
        if not match:
            raise RuntimeError('Chrome produced no audit output')
        return json.loads(unescape(match[1]))


def summarize(data, source, expected):
    nodes = defaultdict(list)
    original = defaultdict(list)
    fits = defaultdict(set)
    paired = set()
    errors = list(data['errors'])
    for row in data['lines']:
        key = row['id']
        paired.add(key)
        if row['fit']:
            fits[row['fit']].add(key)
        for i, (x,y,dx,dy) in enumerate(row['ends']):
            nodes[x,y].append((key,dx,dy))
            if 'original' in row:
                original[tuple(row['original'][i])].append((key,x,y))
    # A fit can move a joint along a straight, but must move all its arms
    # together. Never snap nearby free ends at a driveway or crossing.
    junctions = 0
    moved = set()
    for (ox, oy), arms in original.items():
        if len(arms) < 2:
            continue
        junctions += 1
        for i, (_, x, y) in enumerate(arms):
            if hypot(x-ox, y-oy) > .001:
                moved.add((x,y))
            for key, u, v in arms[i+1:]:
                if hypot(x-u, y-v) > .003:
                    errors.append([key,'split-junction'])
    turns = []
    for (x,y), arms in nodes.items():
        if len(arms) != 2:
            continue
        (a,u,v),(b,w,z) = arms
        if a == b:
            continue
        angle = degrees(atan2(abs(u*z-v*w), -(u*w+v*z)))
        if angle > 2 and (a in fits['return'] or b in fits['return']):
            errors.append([a if a in fits['return'] else b,'return-tangent'])
        if angle > 3 and (x,y) in moved:
            if a in fits['lead'] or b in fits['lead']:
                errors.append([a if a in fits['lead'] else b,'lead-tangent'])
            if a in fits['splice'] and b in fits['splice']:
                errors.append([a,'splice-tangent'])
        if 5 < angle < 55:
            turns.append(dict(ids=sorted([a,b]), degrees=round(angle,2),
                              view=[round(x-3,3),round(y-2.5,3),6,5]))
    for kind, keys in expected['fits'].items():
        for key in sorted(set(keys)-fits[kind]):
            errors.append([key,'missing-'+kind])
    if not source or not paired or not data['groups']:
        errors.append(['viewer','empty-audit'])
    ribbon_ids = {r['id'] for r in data['ribbons']}
    for key in sorted(set(expected['required_pairs'])-paired):
        errors.append([key,'lost-pair'])
    deviations = {'scanner_only': source-paired, 'viewer_only': paired-source,
                  'filled_outside_both': ribbon_ids-source-paired}
    for role, ids in deviations.items():
        for key in sorted(ids-set(expected[role])):
            errors.append([key,'unclassified-'+role])
    return dict(groups=data['groups'], scanner=len(source), paired=len(paired), junctions=junctions,
                openings=data.get('openings', []),
                adjusted_junctions=len(moved),
                both=len(source & paired), scanner_only=sorted(source-paired),
                viewer_only=sorted(paired-source), filled_candidates=sorted(ribbon_ids),
                filled_outside_both=sorted(ribbon_ids-source-paired),
                fits={k:sorted(v) for k,v in fits.items()},
                review_turns=sorted(turns,key=lambda t:-t['degrees']), errors=errors)


def _route_errors(quality, allowed_local, *, no_steps=False):
    """Recount the released paths, including unused crossing landings."""
    def number(x):
        return type(x) in (float, int) and isfinite(x)

    def point(p):
        return isinstance(p, list) and len(p) == 2 and all(number(v) for v in p)

    errors = []
    field = 'route_no_steps' if no_steps else 'route'
    counter = 'routes_no_steps' if no_steps else 'routes'
    prefix = 'quality.' + counter
    counts = quality.get('coverage', {}).get(counter)
    if not isinstance(counts, dict):
        return [[prefix, 'missing-route-coverage']]
    landings = quality.get('landings')
    if not isinstance(landings, dict):
        errors.append([prefix, 'missing-landings'])
        landings = {}
    for key, position in landings.items():
        if not key.strip() or not point(position):
            errors.append([key, 'invalid-landing'])
    actual = dict(pedestrian_starts=0, linked=0, to_crossing=0, landings=len(landings))
    seen = set()
    for frame in quality.get('openings', []):
        key, route = frame['id'], frame.get(field)
        if key in seen:
            errors.append([key, 'duplicate-route-owner'])
            continue
        seen.add(key)
        if frame['profile'] == 'loading':
            if route is not None:
                errors.append([key, 'unexpected-vehicle-route'])
            continue
        actual['pedestrian_starts'] += 1
        if not isinstance(route, dict):
            errors.append([key, 'missing-route'])
            continue
        status, target = route.get('status'), route.get('target')
        if no_steps:
            unknown = frame.get('threshold_level') == 'unknown'
            if unknown != (route.get('reason') == 'threshold_unknown') or (unknown and status != 'unresolved'):
                errors.append([key, 'threshold-level-mismatch'])
        if no_steps and status == 'unresolved':
            # Stairs and unknown thresholds still count as starts. Never
            # expose an old, traversable-looking path for a blocked route.
            if (route.get('points') != [] or route.get('via') != []
                    or any(name in route for name in ('length', 'target', 'lead_points'))):
                errors.append([key, 'invalid-blocked-route'])
            continue
        if status not in ('crossing', 'local'):
            errors.append([key, 'unresolved-route'])
            continue
        actual['linked'] += 1
        actual['to_crossing'] += int(status == 'crossing')
        if status == 'local' and key not in allowed_local:
            errors.append([key, 'unexpected-local-route'])
        points, lead, via = route.get('points'), route.get('lead_points'), route.get('via')
        if (not isinstance(points, list) or not all(point(p) for p in points)
                or type(lead) is not int or not 2 <= lead < len(points)
                or not isinstance(via, list) or not all(isinstance(s, str) and s.strip() for s in via)):
            errors.append([key, 'invalid-route-geometry'])
            continue
        if no_steps and any(role.strip().casefold() == 'steps' for role in via):
            errors.append([key, 'steps-in-no-steps-route'])
        # A trace starts on the exterior face of the frame, centred on
        # its jamb axis. Check both faces since winding can be reversed.
        x, y, u, v = frame['axis']
        width = hypot(u-x, v-y)
        if width:
            normal = (y-v)/width, (u-x)/width
            px, py = points[0]
            gap = min(hypot((x+u)/2+side*.1*normal[0]-px, (y+v)/2+side*.1*normal[1]-py)
                      for side in (-1, 1))
            if gap > .001:
                errors.append([key, 'route-off-threshold'])
        else:
            errors.append([key, 'route-off-threshold'])
        if (not isinstance(target, str) or not target.strip()
                or (status == 'crossing' and landings.get(target) != points[-1])):
            errors.append([key, 'invalid-route-target'])
        length = route.get('length')
        measured = sum(hypot(a[0]-b[0], a[1]-b[1]) for a, b in zip(points, points[1:]))
        # A centimetre-rounded length is computed before rounding each world
        # coordinate to 5 decimals. Allow at most one diagonal unit per leg.
        tolerance = .005 + hypot(.00001, .00001) * (len(points)-1)
        if (not number(length) or length <= 0 or length != round(length, 2)
                or not isfinite(measured) or abs(length-measured) > tolerance):
            errors.append([key, 'invalid-route-length'])
    for metric, value in actual.items():
        if type(counts.get(metric)) is not int or counts[metric] != value:
            errors.append([prefix+'.'+metric, 'route-count-mismatch'])
    return errors


def _symbol_axis(ref, door):
    """Project only a declared, linked stair label. Keep the route axis at the threshold."""
    axis = ref['axis']
    if door is None or 'data-door-projection' not in door.attrib:
        return axis
    references = (door.get('data-landing-ref'), door.get('data-flight-ref'))
    if (ref['profile'] != 'covered' or not all(references)
            or tuple(ref.get('surfaces', [])[1:3]) != references):
        return None
    try:
        metres = float(door.get('data-door-projection'))
    except ValueError:
        return None
    x, y, a, b = axis
    width = hypot(a-x, b-y)
    if not width or not 0 < metres < float('inf'):
        return None
    dx, dy = (b-y)*metres/width, (x-a)*metres/width
    return [x+dx, y+dy, a+dx, b+dy]


def release_errors(report, quality, manifest, minima, allowed_local=None, *, door_sources=None):
    """Block lost measurement coverage and unreviewed regressions in Pages."""
    errors = []
    if quality.get('map_hash') != manifest['map_hash'] or not quality.get('ok'):
        errors.append(['quality', 'invalid-report'])
    frames = {item['id']:item for item in quality.get('openings', [])}
    for symbol in report.get('openings', []):
        key = symbol['id']
        ref = frames.pop(key, None)
        if not ref:
            errors.append([key, 'unexpected-door'])
            continue
        axis = symbol['axis']
        expected = _symbol_axis(ref, (door_sources or {}).get(key))
        if (expected is None or symbol['profile'] != ref['profile'] or len(axis) != 4
                or not all(isinstance(v, (int, float)) and isfinite(v) for v in axis)
                or any(hypot(axis[i]-expected[i], axis[i+1]-expected[i+1]) > .001 for i in (0, 2))):
            errors.append([key, 'door-frame-mismatch'])
        if not isinstance(symbol['depth'], (int, float)) or not abs(symbol['depth'] - .2) < .0001:
            errors.append([key, 'door-frame-depth'])
        if not ref['mounted'] or ref['status'] != 'ok':
            errors.append([key, 'door-approach-unchecked'])
        if symbol.get('threshold_level') != ref.get('threshold_level'):
            errors.append([key, 'threshold-level-mismatch'])
    errors.extend([key, 'missing-door'] for key in frames)
    def has_routes(field, counter):
        return (counter in quality.get('coverage', {})
                or any(field in row for row in quality.get('openings', []))
                or any(name.startswith('quality.' + counter + '.') for name in minima))

    check_no_steps = has_routes('route_no_steps', 'routes_no_steps')
    if check_no_steps or has_routes('route', 'routes'):
        if allowed_local is None:
            allowed_local = json.loads((ROOT/'map_engine/edge_expectations.json').read_bytes())['allowed_local_routes']
        errors.extend(_route_errors(quality, allowed_local))
        if check_no_steps:
            errors.extend(_route_errors(quality, allowed_local, no_steps=True))
    for issue in quality.get('issues', []):
        if issue['severity'] == 'error' or not str(issue.get('note') or '').strip():
            errors.append([issue['id'], 'unreviewed-'+issue['code']])
    for key, floor in minima.items():
        value = {'viewer': report, 'quality': quality.get('coverage', {})}
        for field in key.split('.'):
            value = value.get(field, {}) if isinstance(value, dict) else None
        if not isinstance(value, int) or value < floor:
            errors.append([key, 'lost-coverage'])
    return errors


def main():
    folder = ROOT/'public/planas'
    svg = (ROOT/'planas/map.svg').read_bytes()
    manifest = json.loads((folder/'version.json').read_bytes())
    if sha256(svg).hexdigest() != manifest['map_hash']:
        raise ValueError('Rebuild Pages before measuring the viewer')
    data = observe((folder/'index.html').read_text(encoding='utf-8'))
    root = ET.fromstring(svg)
    source = {k for k,_ in _lines(root)}
    doors = {g.get('data-object-id'): g for g in root.iter() if 'data-door-axis' in g.attrib}
    expected = json.loads((ROOT/'map_engine/edge_expectations.json').read_bytes())
    report = summarize(data,source,expected)
    report["tactile_visibility"] = data["tactile"]
    quality = json.loads((folder / f"quality.{manifest['map_hash']}.json").read_bytes())
    report['errors'].extend(release_errors(report, quality, manifest, expected['minimum_coverage'],
                                           expected['allowed_local_routes'], door_sources=doors))
    report['version'] = manifest
    target = ROOT/'.map-work/rendered-edges.json'
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({k:len(v) if isinstance(v,list) else v for k,v in report.items()
                      if k not in ('fits','version','errors')},ensure_ascii=False))
    import os
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:
            print('### Bortų, takų ir gatvių patikra', file=f)
            print(f"Bendrų jungčių {report['junctions']}. Kokybės pastabų {quality['review']}.", file=f)
            print(f"Atvaizduotų angų {len(report['openings'])}. Vientisų prieigų "
                  f"{quality['coverage']['entrances']['connected']}.", file=f)
            counts = quality['coverage']['corridors']
            print(f"Dviračių tako pjūvių {counts['cycle_sections']}, gatvės brūkšnių "
                  f"{counts['road_dashes']}, perėjų prieigų {counts['zebra_approaches']}.", file=f)
            for issue in quality['issues']:
                view = f"{issue['x']-3:.3f},{issue['y']-2.5:.3f},6,5"
                print(f"- [{issue['code']}](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view={view}) "
                      + issue.get('note',issue['message']),file=f)
            print(f"Atpažinta abiem būdais {report['both']}. Atrinkta peržiūrai {len(report['review_turns'])}.",file=f)
            for t in report['review_turns']:
                view=','.join(map(str,t['view']))
                print(f"- [{t['degrees']}°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view={view})",file=f)
    print({k:len(v) for k,v in report['fits'].items()}, report['errors'])
    return int(bool(report['errors']))


if __name__ == '__main__':
    sys.exit(main())
