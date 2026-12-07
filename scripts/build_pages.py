import json
import os
from pathlib import Path
from shutil import copyfile
project = Path(__file__).resolve().parents[1]
root = project / 'public'
root.mkdir(exist_ok=False)
for asset in ('index.html', 'atlasas-vietinei-patikrai.jpg', 'polygon-clipping-0.15.7.js',
              'pakopos-ir-iejimai-25-etapas.focus.js'):
    copyfile(project / asset, root / asset)
p = root / 'pakopos-ir-iejimai-25-etapas.focus.js'
text = p.read_text(encoding='utf-8')
marker, sep, remainder = text.partition('\n')
prefix = 'window.latestPlanChange='
if not marker.startswith(prefix) or not marker.rstrip().endswith(';'):
    raise ValueError('Invalid plan revision marker')
state = json.loads(marker[len(prefix):].strip().rstrip(';'))
revision = os.environ['GITHUB_SHA']
state['revision'] = revision
output = prefix + json.dumps(state) + ';' + sep + remainder
p.write_text(output, encoding='utf-8')
# New pages use a fresh script URL. Keep the stable URL for the
# revision poller, including on tabs opened before this deploy.
versioned = f'{p.name[:-len(".focus.js")]}.{revision}.focus.js'
(root / versioned).write_text(output, encoding='utf-8')
index = root / 'index.html'
html = index.read_text(encoding='utf-8')
tag = f'<script src="{p.name}"></script>'
poll = """const source=document.querySelector('script[src$=".focus.js"]')?.src;"""
reload = 'reloading=true;location.reload();'
fresh = """reloading=true;
    const updated = new URL(location.href);
    // Same tab, fresh HTML cache key; keep map and tool parameters.
    updated.searchParams.set('rev', revision);
    if(updated.href===location.href) location.reload();
    else location.replace(updated.href);"""
if html.count(tag) != 1 or html.count(poll) != 1 or html.count(reload) != 1:
    raise ValueError('Could not locate the map bootstrap and revision poller')
stable = 'const source=new URL(' + json.dumps(p.name) + ',document.baseURI).href;'
html = html.replace(tag, f'<script src="{versioned}"></script>').replace(poll, stable).replace(reload, fresh)
index.write_text(html, encoding='utf-8')
