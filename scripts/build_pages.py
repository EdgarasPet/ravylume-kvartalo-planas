"""Build the only supported map viewer from the authoritative Map Engine source."""
import hashlib
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from shutil import rmtree

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project))
from map_engine.validation import validate_map

report = validate_map(project)
if not report['ok']:
    raise SystemExit(json.dumps(report, ensure_ascii=False, indent=2))
revision = os.environ.get('GITHUB_SHA', report['map_hash'])
if not re.fullmatch(r'[a-f0-9]{40,64}', revision):
    raise ValueError('Invalid publication revision')
root = project / 'public'
if root.is_symlink():
    raise ValueError('The generated public directory must not be a symlink')
if root.exists():
    rmtree(root)
root.mkdir()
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

# The old entry URL now leads to the same authoritative viewer. Legacy sources
# stay in Git for provenance; they are no longer another published editor.
(root / 'index.html').write_text('''<!doctype html>
<html lang="lt"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="0;url=./planas/"><title>RAVYLUME · Kvartalo planas</title></head>
<body><a href="./planas/">Atidaryti kvartalo planą</a></body></html>''', encoding='utf-8')
# Already-open legacy tabs can discover the new publication and follow the redirect.
(root / 'pakopos-ir-iejimai-25-etapas.focus.js').write_text(
    'window.latestPlanChange=' + json.dumps({'revision': revision}) + ';\n', encoding='utf-8')
(root / '.nojekyll').write_text('', encoding='utf-8')
print(json.dumps({'status': 'ready', 'source': 'planas/map.svg', 'objects': report['object_count'],
                  'map_hash': map_hash, 'viewer_hash': viewer_hash, 'output': 'public/planas/'}, ensure_ascii=False))
