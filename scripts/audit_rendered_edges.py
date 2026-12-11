"""Compare actual browser output with the source scanner, outside the public viewer."""
from collections import defaultdict
from hashlib import sha256
from html import unescape
import json
from math import atan2, degrees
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
        path.write_text(page.replace(marker, marker+'\n'+probe+'\nreturn;'), encoding='utf-8')
        result = subprocess.run([chrome, '--headless', '--no-first-run', '--disable-background-networking',
                                 '--user-data-dir='+str(path.parent/'profile'), '--dump-dom', path.as_uri()],
                                capture_output=True, timeout=90, check=True)
        match = re.search(r'<pre id="edge-observations">(.*?)</pre>', result.stdout.decode('utf-8'), re.S)
        if not match:
            raise RuntimeError('Chrome produced no audit output')
        return json.loads(unescape(match[1]))


def summarize(data, source, expected):
    nodes = defaultdict(list)
    fits = defaultdict(set)
    paired = set()
    errors = list(data['errors'])
    for row in data['lines']:
        key = row['id']
        paired.add(key)
        if row['fit']:
            fits[row['fit']].add(key)
        for x,y,dx,dy in row['ends']:
            nodes[x,y].append((key,dx,dy))
    turns = []
    for (x,y), arms in nodes.items():
        if len(arms) != 2:
            continue
        (a,u,v),(b,w,z) = arms
        if a == b:
            continue
        angle = degrees(atan2(abs(u*z-v*w), -(u*w+v*z)))
        if 5 < angle < 55:
            turns.append(dict(ids=sorted([a,b]), degrees=round(angle,2),
                              view=[round(x-3,3),round(y-2,3),6,4]))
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
    return dict(groups=data['groups'], scanner=len(source), paired=len(paired),
                both=len(source & paired), scanner_only=sorted(source-paired),
                viewer_only=sorted(paired-source), filled_candidates=sorted(ribbon_ids),
                filled_outside_both=sorted(ribbon_ids-source-paired),
                fits={k:sorted(v) for k,v in fits.items()},
                review_turns=sorted(turns,key=lambda t:-t['degrees']), errors=errors)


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
    report['version'] = manifest
    target = ROOT/'.map-work/rendered-edges.json'
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({k:len(v) if isinstance(v,list) else v for k,v in report.items()
                      if k not in ('fits','version','errors')},ensure_ascii=False))
    import os
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:
            print('### Bortų patikra', file=f)
            print(f"Atpažinta abiem būdais {report['both']}. Atrinkta peržiūrai {len(report['review_turns'])}.",file=f)
            for t in report['review_turns']:
                view=','.join(map(str,t['view']))
                print(f"- [{t['degrees']}°](https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view={view})",file=f)
    print({k:len(v) for k,v in report['fits'].items()}, report['errors'])
    return int(bool(report['errors']))


if __name__ == '__main__':
    sys.exit(main())
