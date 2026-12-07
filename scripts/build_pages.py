import json
import os
import hashlib
import re
import xml.etree.ElementTree as ET
import time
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

# The read-only plan is published beside the existing editor. The version
# manifest describes these deployed files, not a commit awaiting deployment.
plan_source = project / 'planas'
template_bytes = (plan_source / 'index.html').read_bytes()
map_bytes = (plan_source / 'map.svg').read_bytes()
template = template_bytes.decode('utf-8')
map_text = map_bytes.decode('utf-8')
if re.search(r'<!\s*(?:DOCTYPE|ENTITY)\b', map_text, re.IGNORECASE):
    raise ValueError('The plan SVG must not contain a DTD or entity declarations')
svg = ET.fromstring(map_bytes)
svg_namespace = 'http://www.w3.org/2000/svg'
if svg.tag != f'{{{svg_namespace}}}svg':
    raise ValueError('The plan map must have an SVG root in the SVG namespace')
object_count = 0
for element in svg.iter():
    local_tag = element.tag.rsplit('}', 1)[-1].lower()
    if local_tag in ('script', 'foreignobject'):
        raise ValueError(f'Unsupported active SVG element: {local_tag}')
    object_count += bool(element.get('data-object-id'))
    for attribute, value in element.attrib.items():
        local_attribute = attribute.rsplit('}', 1)[-1].lower()
        if local_attribute.startswith('on'):
            raise ValueError(f'SVG event attributes are not allowed: {attribute}')
        if local_attribute == 'href' and value.strip() and not value.strip().startswith('#'):
            raise ValueError('The plan SVG must not refer to an external resource')
if not object_count:
    raise ValueError('The plan SVG contains no identified map objects')
if template.count('<!-- MAP_SVG -->') != 1:
    raise ValueError('The plan template must contain exactly one MAP_SVG marker')
for placeholder in ('__MAP_REVISION__', '__MAP_HASH__', '__VIEWER_HASH__', '__BUILD_TIME__'):
    if placeholder not in template:
        raise ValueError(f'Missing plan template marker: {placeholder}')

map_hash = hashlib.sha256(map_bytes).hexdigest()
viewer_hash = hashlib.sha256(template_bytes).hexdigest()
build_time = time.time_ns() // 1_000_000
manifest = {'revision': revision, 'map_hash': map_hash, 'viewer_hash': viewer_hash, 'build_time': build_time}
ET.register_namespace('', svg_namespace)
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
svg.set('id', 'rv-plan-canvas')
svg.set('role', 'img')
svg.set('aria-label', 'RAVYLUME Liepojos kvartalo planas. Priartinkite arba pastumkite vaizdą.')
svg.set('width', '100%')
svg.set('height', '100%')
# Only root presentation attributes change in the inline copy. The versioned
# standalone SVG below remains byte-for-byte identical to its source.
inline_svg = ET.tostring(svg, encoding='unicode', xml_declaration=False)
plan_html = (template.replace('__MAP_REVISION__', revision)
             .replace('__MAP_HASH__', map_hash)
             .replace('__VIEWER_HASH__', viewer_hash)
             .replace('__BUILD_TIME__', str(build_time))
             .replace('<!-- MAP_SVG -->', inline_svg))
plan_output = root / 'planas'
plan_output.mkdir()
(plan_output / f'map.{map_hash}.svg').write_bytes(map_bytes)
(plan_output / 'index.html').write_text(plan_html, encoding='utf-8')
(plan_output / f'index.{viewer_hash}.html').write_text(plan_html, encoding='utf-8')
# Write the release marker only after all referenced resources are complete.
(plan_output / 'version.json').write_text(
    json.dumps(manifest, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
