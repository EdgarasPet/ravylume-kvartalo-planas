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


def release_errors(report, quality, manifest, minima):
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
        if (symbol['profile'] != ref['profile'] or len(axis) != 4
                or not all(isinstance(v, (int, float)) and isfinite(v) for v in axis)
                or any(hypot(axis[i]-ref['axis'][i], axis[i+1]-ref['axis'][i+1]) > .001 for i in (0, 2))):
            errors.append([key, 'door-frame-mismatch'])
        if not isinstance(symbol['depth'], (int, float)) or not abs(symbol['depth'] - .2) < .0001:
            errors.append([key, 'door-frame-depth'])
        if not ref['mounted'] or ref['status'] != 'ok':
            errors.append([key, 'door-approach-unchecked'])
    errors.extend([key, 'missing-door'] for key in frames)
    for issue in quality.get('issues', []):
        if issue['severity'] == 'error' or not str(issue.get('note') or '').strip():
            errors.append([issue['id'], 'unreviewed-'+issue['code']])
    for key, floor in minima.items():
        value = {'viewer': report, 'quality': quality['coverage']}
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
    source = {k for k,_ in _lines(ET.fromstring(svg))}
    expected = json.loads((ROOT/'map_engine/edge_expectations.json').read_bytes())
    report = summarize(data,source,expected)
    quality = json.loads((folder / f"quality.{manifest['map_hash']}.json").read_bytes())
    report['errors'].extend(release_errors(report, quality, manifest, expected['minimum_coverage']))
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
