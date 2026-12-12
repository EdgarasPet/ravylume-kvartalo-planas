"""Sample existing high vegetation in metres. Only LAZ import needs laspy + lazrs."""

import hashlib
import json
from math import hypot, pi
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np


def read_tile(svg_bytes, filename, *, expected_hash=None):
    """Stream a single registered district. Do not copy the whole tile to the map."""
    import laspy

    metadata = json.loads(ET.fromstring(svg_bytes).findtext("{*}metadata"))
    if metadata["coordinateSystem"] != "LKS94 / EPSG:3346" or metadata["units"] != "meters":
        raise ValueError("Expected registered SVG in metres")
    x, z = map(float, metadata["center"])
    east, north = map(float, metadata["origin"])
    with Path(filename).open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    if expected_hash and digest != expected_hash:
        raise ValueError("Unexpected LiDAR source")
    chunks = []
    with laspy.open(filename) as tile:
        # Keep a 12 m halo. A cut through a sample window needs the adjacent tile.
        if not all(lo <= center - 112 and center + 112 <= hi
                   for lo, center, hi in zip(tile.header.mins, (east+x, north-z), tile.header.maxs)):
            raise ValueError("LiDAR tile does not cover this district and its margins")
        for chunk in tile.chunk_iterator(500_000):
            px = np.asarray(chunk.x) - east
            pz = north - np.asarray(chunk.y)
            code = np.asarray(chunk.classification)
            mask = ((abs(px - x) <= 112) & (abs(pz - z) <= 112)
                    & ((code == 2) | (code == 5)))
            if mask.any():
                chunks.append(np.column_stack((px[mask], pz[mask], np.asarray(chunk.z)[mask], code[mask])))
    if not chunks:
        raise ValueError("No classified vegetation or ground")
    return np.vstack(chunks), digest


def measure(cloud, row, neighbours, spread):
    """Estimate a crown inside an existing silhouette, never infer a trunk from a peak.

    Radial samples stop at a sustained opening, a drop in height or an
    adjacent stem. A lidar return is not a botanical identification.
    """
    x, z = row["x"], row["z"]
    local = cloud[(abs(cloud[:, 0]-x) <= 10) & (abs(cloud[:, 1]-z) <= 10)]
    dx, dz, h, codes = local.T
    dx, dz = dx-x, dz-z
    d = np.hypot(dx, dz)
    ground = h[(codes == 2) & (d < 7)]
    if ground.size < 12:
        return None
    h = h - np.median(ground)
    high = (codes == 5) & (h >= 3)
    # A nearby stem can produce most of the high returns in a shared core.
    # Take the Voronoi part nearest this stem, excluding exact ties.
    owned = high & (d <= 1.6)
    shared = False
    neighbours_xy = []
    for other in neighbours:
        if other["id"] == row["id"]:
            continue
        a, b = other["x"]-x, other["z"]-z
        distance = hypot(a, b)
        if distance < .50:
            return None
        if distance < 3.2:
            owned &= d < np.hypot(dx-a, dz-b)
            shared |= distance <= 1.6
        if distance <= 10:
            neighbours_xy.append((a, b, distance))
    core = h[owned]
    if len(core) < 8:
        return None
    height = float(np.percentile(core, 95))
    if not 3 <= height <= 42:
        return None
    # The outer limit is a drawing prior. Measured branches can stop sooner.
    limit = min(6.6, max(1.35, spread*height))
    angles = np.arange(24) * (2*pi / 24)
    ux, uz = np.cos(angles), np.sin(angles)
    bound = np.full(len(angles), limit)
    for a, b, distance in neighbours_xy:
        # Slight crown interlock while leaving the other stem clear.
        projection = np.maximum(.001, a*ux + b*uz)
        bound = np.minimum(bound, .66 * distance**2 / projection)
    mask = high & (d <= limit+.6) & (h >= .48*height)
    dx, dz = dx[mask], dz[mask]
    radii = np.zeros(len(angles))
    for k, (u, v) in enumerate(zip(ux, uz)):
        along = dx*u + dz*v
        sample = along[(along > 0) & (abs(dx*v-dz*u) < .44 + .07*along)]
        bins = np.histogram(sample, bins=np.arange(0, limit+1, .4))[0] > 0
        # Bridge one missed bin only. Never reach across an empty metre.
        end = next((i for i in range(len(bins)-1) if not bins[i] and not bins[i+1]), len(bins))
        radii[k] = min(.4*end, bound[k])
    if np.count_nonzero(radii >= .8) < 17:
        return None
    smooth = .25*np.roll(radii, 1) + .5*radii + .25*np.roll(radii, -1)
    return dict(height=round(height, 1), hits=len(core), shared=shared,
                radii=np.minimum(smooth, bound).round(2).tolist())
