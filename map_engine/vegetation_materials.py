"""Shared plan artwork. Generate a patch for approval, never modify survey geometry.

Run python -m map_engine.vegetation_materials planas/map.svg > request.json.
Each colour is one compound path. Motifs crossing a tile edge wrap to the
opposite edge. Pattern units and origin are in metres, as on the original turf.
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path
from xml.etree import ElementTree as ET


def _xy(x: float, y: float) -> str:
    return f"{x:.3f} {y:.3f}"


def _motif(x, y, angle, length, width, *, blade):
    """Two quadratic spans. A blade curves to one side, a leaf tapers at both ends."""
    u, v = math.sin(angle), -math.cos(angle)
    dx, dy = u * length, v * length
    a, b = -v * width, u * width
    f = -.10 if blade else -1
    return (f"M{_xy(x, y)}q{_xy(dx * .35 + a, dy * .35 + b)} {_xy(dx, dy)}"
            f"q{_xy(-dx * .5 + a * f, -dy * .5 + b * f)} {_xy(-dx, -dy)}Z")


def _wrap(x, y, r, pitch):
    # Include the control points as well as both tips in the repeat bound.
    x %= pitch
    y %= pitch
    xs = [x, x + pitch] if x < r else [x, x - pitch] if x > pitch-r else [x]
    ys = [y, y + pitch] if y < r else [y, y - pitch] if y > pitch-r else [y]
    return [(u, v) for u in xs for v in ys]


def texture(*, grass, pitch=3.7):
    """A stable clump distribution rather than regularly spaced individual strokes."""
    rng = random.Random(5901 if grass else 5902)
    palette = (('#426448', '.35'), ('#c7da9c', '.38')) if grass else (
        ('#214c3a', '.32'), ('#a4c282', '.39'), ('#d4e5a1', '.32'))
    paths = [[] for _ in palette]
    for i in range(58 if grass else 87):
        x, y = rng.random()*pitch, rng.random()*pitch
        angle = rng.uniform(-.42, .69) if grass else rng.uniform(-math.pi, math.pi)
        size = rng.uniform(.066, .116) if grass else rng.uniform(.075, .164)
        for j in range(2+i%2 if grass else 3+i%3):
            a = angle + (j-1)*.52 if grass else angle + j*1.35
            radius = .011 if grass else rng.uniform(.01, .095)
            length = size * rng.uniform(.7, 1.15)
            width = length * (.4 if grass else .44)
            tone = (i+j) % 2 if grass else (i+j) % 3
            for u, v in _wrap(x+radius*math.sin(a), y-radius*math.cos(a), length+width, pitch):
                paths[tone].append(_motif(u, v, a, length, width, blade=grass))
    pattern = ET.Element('pattern', id='rv-tufts' if grass else 'rv-leaves',
                         width=str(pitch), height=str(pitch), patternUnits='userSpaceOnUse')
    for marks, (fill, opacity) in zip(paths, palette):
        ET.SubElement(pattern, 'path', d=''.join(marks), fill=fill, opacity=opacity)
    return pattern


def _gradient(name, colours):
    # Upper-left sunlight and a cooler lower-right rim, consistent at every zoom.
    light = ET.Element('radialGradient', id=name, cx='32%', cy='25%', r='78%')
    for offset, colour in zip(('0', '.56', '.87', '1'), colours, strict=True):
        ET.SubElement(light, 'stop', {'offset': offset, 'stop-color': colour})
    return light


def proposal(root):
    """Idempotent operations, with no silent replacement of another resource."""
    resources = [texture(grass=True), texture(grass=False, pitch=4.3),
                 _gradient('rv-leaf-light', ('#a1b982', '#86a574', '#6b946d', '#527b60')),
                 _gradient('rv-leaf-cool', ('#91b07c', '#71996d', '#577e5f', '#446950'))]
    ops = []
    for material in resources:
        identity = material.get('id')
        material.set('data-vegetation-material', '1')
        old = root.find(f'.//*[@id="{identity}"]')
        if old is not None:
            if old.get('data-vegetation-material') != '1':
                raise ValueError(f'Unrecognised existing material #{identity}')
            if _signature(old) == _signature(material):
                continue
        ops.append(dict(op='replace_definition', object_id='svg:'+identity, create=old is None,
                        xml=ET.tostring(material, encoding='unicode')))
    return dict(title='K59 · Veja ir lajos',
                reason='Bendri žolės ir lajų raštai esamoms dangoms. Scheminė lapų šviesa ir spalvos. '
                       'Vejų ribos, lajų aprėptis ir projektiniai medžiai išlaikomi.', operations=ops)


def _signature(node):
    return node.tag.split('}')[-1], node.attrib, tuple(_signature(child) for child in node)


if __name__ == '__main__':
    print(json.dumps(proposal(ET.parse(Path(sys.argv[1])).getroot())))
