"""Inspect a K3 SVG in memory using exact NSS conversions at two requested viewport scales.

Run with Inkscape and Python with Pillow and NumPy from repository root.
Standalone command: python map_engine/reviews/K-dangos-2026-12-10/visual.py planas/map.svg
No live map, draft, source asset or approval state is changed.
"""
from pathlib import Path
from io import BytesIO
import json
import math
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

from PIL import Image
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from map_engine import zones as z
from map_engine.geometry import IDENTITY

OLD = 'd314fb7c-67f5-4526-926e-05ec0702a9e9'
PROPOSAL = 'k3-north-asphalt-restoration-20261210'


def render(source, scale, pixels, exclude):
    doc = z._Document(source)
    for key in exclude:
        node = doc.objects[key]
        doc.parents[node].remove(node)
    side_m = pixels/scale
    doc.root.set('viewBox', f'{41.75-side_m/2} {182.15-side_m/2} {side_m} {side_m}')
    doc.root.set('width', str(pixels))
    doc.root.set('height', str(pixels))
    for r in doc.records:
        if r.style.get('vector-effect') == 'non-scaling-stroke' and r.style.get('stroke', 'none') != 'none':
            if r.matrix != IDENTITY:
                raise ValueError(r.key)
            r.element.set('vector-effect', 'none')
            r.element.set('stroke-width', str(z._number(r.style['stroke-width'])/scale))
    ET.register_namespace('', 'http://www.w3.org/2000/svg')
    ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
    with tempfile.TemporaryDirectory() as temp:
        env = dict(os.environ, HOME=temp, TMPDIR=temp, XDG_CACHE_HOME=temp, XDG_CONFIG_HOME=temp)
        png = subprocess.run(['inkscape', '--pipe', '--export-background=#f6f5f2',
                              '--export-background-opacity=1', '--export-type=png', '--export-filename=-'],
                             input=ET.tostring(doc.root, encoding='utf-8'), check=True, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout
    return np.asarray(Image.open(BytesIO(png)).convert('RGB'), dtype='int32')


def inspect(source):
    length = math.hypot(9.113, -9.751)
    ux, uy = 9.113/length, -9.751/length
    results = {}
    for scale, w in [(3.6, 110), (30, 440)]:
        proposed, isolated, prior, control = [render(source, scale, w, ids)
                                             for ids in [(), (OLD,), (PROPOSAL,), (OLD, PROPOSAL)]]
        y, x = np.indices((w,w))
        dx, dy = 41.75+(x+.5-w/2)/scale-37.204, 182.15+(y+.5-w/2)/scale-187.02
        along, perp = ux*dx+uy*dy, ux*dy-uy*dx
        sample = (along >= 2.2) & (along <= length-2.2) & (np.abs(perp) <= 1.)
        diff_old = np.abs(prior-control).max(axis=2)
        diff_new = np.abs(proposed-isolated).max(axis=2)
        changed_before = int((sample & (diff_old > 0)).sum())
        changed_after = int((sample & (diff_new > 0)).sum())
        if not changed_before or changed_after:
            raise ValueError(f'central source-line influence {scale}: {changed_before} to {changed_after}')
        results[scale] = dict(sampled_centers=int(sample.sum()), prior_differing=changed_before,
                              new_differing=changed_after, largest_remaining=int(diff_new[sample].max()),
                              other_differing=int(((~sample) & (diff_new > 0)).sum()))
    return results


if __name__ == '__main__':
    path = Path(sys.argv[1] if len(sys.argv) > 1 else 'planas/map.svg')
    print(json.dumps(inspect(path.read_bytes()), indent=2))
