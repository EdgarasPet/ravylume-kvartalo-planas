"""Audit the built plan at street scale. Images and reports stay in .map-work/."""
from __future__ import annotations

import argparse
import hashlib
from io import BytesIO
import json
from math import ceil, floor
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PITCH, SIZE, WIDTH = 16, 18, 896


def district():
    svg = ET.parse(ROOT / "planas/map.svg")
    frame = svg.find('.//*[@id="district"]/{http://www.w3.org/2000/svg}circle')
    if frame is None:
        raise ValueError("Expected the circular district clip, update the camera mask for a new frame")
    return tuple(float(frame.get(k)) for k in ("cx", "cy", "r"))


def cameras(cx, cy, radius):
    n = ceil(2 * radius / PITCH)
    bleed = (SIZE - PITCH) / 2
    x, y = (floor(c - n * PITCH / 2 - bleed / 2) for c in (cx, cy))
    return {f"r{i:02}c{j:02}": [x + PITCH * j, y + PITCH * i, SIZE, SIZE]
            for i in range(n) for j in range(n)}


def western_grid(frame):
    """Cover the rectangular extension plus a 50 cm overlap at the join."""
    from shapely import Point, box

    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from map_engine.west_approach import _extent

    cx, cy, r = frame
    footprint = _extent().difference(Point(cx, cy).buffer(r - .5, quad_segs=512))
    poses = cameras(-26.5, 196, 80)
    x, y = poses["r00c00"][:2]
    reach = round(len(poses)**.5) * PITCH
    margin = (SIZE - PITCH) / 2
    coverage = box(x+margin, y+margin, x+margin+reach, y+margin+reach)
    if not coverage.covers(footprint):
        raise ValueError("Western outline has grown past its cameras")
    return poses, footprint


def sample_pixels(array, pose, frame, background):
    """Count background strictly inside the active footprint, once per point, excluding AA edges."""
    import numpy as np
    x, y, w, h = pose
    height, width = array.shape[:2]
    dx, dy = w / width, h / height
    left = x + (np.arange(width) + .5) * dx
    top = y + (np.arange(height) + .5) * dy
    core = ((np.abs(left - x - w / 2) < PITCH / 2)[None, :] &
            (np.abs(top - y - h / 2) < PITCH / 2)[:, None])
    inset = 2 * max(dx, dy)
    if isinstance(frame, tuple):
        cx, cy, r = frame
        inside = (left - cx) ** 2 + (top[:, None] - cy) ** 2 < (r - inset) ** 2
    else:
        from shapely import contains_xy
        inside = contains_xy(frame.buffer(-inset), left, top[:, None])
    dark = inside & core
    for channel, value in enumerate(background):
        dark &= np.abs(array[:, :, channel].astype('int16') - value) <= 3
    rows, cols = np.nonzero(dark)
    if not len(rows):
        return None
    return {"pixels": len(rows), "area_m2": round(len(rows)*dx*dy, 5),
            "bounds": [round(float(z), 3) for z in (left[cols.min()], top[rows.min()],
                                                    left[cols.max()], top[rows.max()])]}


def is_new_gap(sector, key, issue):
    """Only the previously reviewed roof seam can keep its own small AA allowance."""
    # K62-2026-12-12/grid.json: Windows 72 px, Linux 71 px and x_min +0.020 m.
    # Keep the reference fixed; a previous run is never a new acceptance baseline.
    if sector != "district" or key != "r02c11":
        return True
    left, top, right, bottom = issue["bounds"]
    margin = .04
    return not (0 < issue["pixels"] <= 72 + 3
                and 132.247 - margin <= left <= right <= 132.448 + margin
                and 157.365 - margin <= top <= bottom <= 157.586 + margin)


def folder(name):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", name):
        raise ValueError("Use a folder name within .map-work")
    return ROOT / ".map-work" / name


def review_finishes(page):
    """Check material bindings in an idle, high-detail browser frame, including offscreen objects."""
    return page.locator("#rv-plan-canvas").evaluate(r"""svg => {
      const all = selector => [...svg.querySelectorAll(selector)];
      const failures = [];
      const check = (ok, node, rule) => {
        if (!ok) failures.push({rule, id:node.closest('[data-object-id]')?.dataset.objectId || node.id});
      };
      const lawns = all('pattern[id^="site-finish-lawn-"]');
      for (const lawn of lawns) {
        const texture = lawn.querySelector('[data-rv-tufts]');
        check(texture && getComputedStyle(texture).fill.includes('#rv-tufts')
          && getComputedStyle(texture).display !== 'none', lawn, 'lawn-tile');
      }
      const crowns = all('[data-rv-crown],[data-part="tree-crown"]');
      const leaves = all('[data-rv-leaves]');
      const leafPaths = new Set(leaves.map(node => node.getAttribute('d')));
      for (const crown of crowns) {
        check(leafPaths.has(crown.getAttribute('d')), crown, 'foliage-shape');
      }
      for (const leaf of leaves) {
        const style = getComputedStyle(leaf);
        check(style.fill.includes('#rv-leaves') && style.display !== 'none', leaf, 'foliage-paint');
      }
      const doors = all('g[data-door-axis]');
      for (const door of doors) {
        const symbols = door.querySelectorAll('[data-door-symbol]');
        const [x,y,a,b] = door.dataset.doorAxis.trim().split(/\s+/).map(Number);
        const width = Math.hypot(a-x,b-y);
        const frame = symbols[0]?.querySelector('rect');
        check(symbols.length === 1 && symbols[0].dataset.doorSymbol === door.dataset.doorProfile
          && frame && Math.abs(frame.width.baseVal.value-width) < .00001, door,'opening-frame');
      }
      const banks = all('g[data-object-id] > path[fill="url(#court-bond)"]')
        .filter(p=>!p.closest('defs,[transform]') && ['', 'parking'].includes(p.parentNode.dataset.kind || ''));
      for (const bank of banks) {
        const angle = +bank.dataset.rvBondAngle;
        const id = 'rv-bank-' + Math.round(100*angle);
        const tile = svg.querySelector('#'+id);
        check(Number.isFinite(angle) && tile?.getAttribute('href') === '#court-bond'
          && tile.getAttribute('patternTransform') === 'rotate('+angle+')'
          && getComputedStyle(bank).fill.includes('#'+id+'"'),bank,'parking-grid');
      }
      const lines = all('path[data-paint-id^="paint-east-paver-"][fill="none"]:not([data-part])');
      for (const line of lines) {
        check(getComputedStyle(line).strokeLinecap === 'butt', line, 'parking-end');
      }
      const roofs = all('pattern[data-finish-note]');
      for (const roof of roofs) {
        check(all('[fill="url(#'+roof.id+')"]').some(n=>getComputedStyle(n).fill.includes('#'+roof.id)),
          roof, 'roof-material');
      }
      return {lawns:lawns.length, crowns:crowns.length, leaves:leaves.length, roofs:roofs.length,
        doors:doors.length, parking_panels:banks.length, square_ends:lines.length, failures};
    }""")


def capture(output, poses, frame, baseline=None):
    import numpy as np
    from PIL import Image
    from playwright.sync_api import sync_playwright
    html = (ROOT / "public/planas/index.html").read_bytes()
    version = json.loads((ROOT / "public/planas/version.json").read_bytes())
    if version["map_hash"] != hashlib.sha256((ROOT / "planas/map.svg").read_bytes()).hexdigest():
        raise ValueError("The map changed. Run scripts/build_pages.py")
    if baseline:
        if baseline == output or json.loads((baseline / "poses.json").read_bytes()) != poses:
            raise ValueError("The baseline must be separate, with exactly the same cameras")
    output.mkdir(exist_ok=True, parents=True)
    actual, gaps, changed, errors = {}, {}, {}, []
    step = 160
    n = round(len(poses)**.5)
    sheet = Image.new("RGB", (n * step, n * step))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": WIDTH, "height": WIDTH}, color_scheme="dark")
        page.on("pageerror", lambda e: errors.append(str(e)))
        url = "http://localhost/planas/"
        page.route(url, lambda route: route.fulfill(content_type="text/html", body=html))
        page.route("**/version.json*", lambda route: route.abort())
        page.goto(url)
        page.add_style_tag(content=".rv-controls,#rv-audit,[data-audit-pin]{display:none!important}")
        plan = page.locator("#rv-simple-plan")
        current = plan.get_attribute("data-map-hash")
        if current != version["map_hash"] or plan.get_attribute("data-viewer-hash") != version["viewer_hash"]:
            raise ValueError("Outdated HTML. Run scripts/build_pages.py")
        background = page.locator(".rv-stage").evaluate(
            "el=>getComputedStyle(el).backgroundColor.match(/[0-9]+/g).slice(0,3).map(Number)")
        for index, (key, box) in enumerate(poses.items()):
            actual[key] = page.evaluate("""async box=>{
              location.hash='view='+box.join(',');
              const el=document.querySelector('#rv-simple-plan');
              for(let i=0;i<90;i++){
                await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
                const cur=el.dataset.viewBox.split(',').map(Number);
                if(cur.every((v,k)=>Math.abs(v-box[k])<.0001)
                   && el.dataset.moving!=='true') return cur;
              }
              throw Error('Camera failed to settle '+box+' actual '+el.dataset.viewBox+' '+location.hash);
            }""", box)
            if index == 0:
                finishes = review_finishes(page)
            # Inspect the lossless frame. JPEG blocks can mimic missing paint.
            photo = Image.open(BytesIO(page.screenshot())).convert("RGB")
            issue = sample_pixels(np.asarray(photo), box, frame, background)
            if issue:
                gaps[key] = issue
            path = output / (key + ".jpg")
            photo.save(path, quality=95)
            bleed = WIDTH * (SIZE - PITCH) / (2 * SIZE)
            crop = photo.resize((step, step), Image.Resampling.LANCZOS,
                                box=(bleed, bleed, WIDTH - bleed, WIDTH - bleed))
            sheet.paste(crop, (index % n * step, index // n * step))
            if baseline:
                with Image.open(baseline / path.name) as old:
                    if old.size != photo.size:
                        raise ValueError("Baseline pixel size differs")
                    delta = np.abs(np.asarray(photo, dtype='int16') - np.asarray(old))
                    changed[key] = int((delta.max(axis=2) > 24).sum())
        browser.close()
    if errors:
        raise RuntimeError(errors)
    report = {"map_hash": current, "viewer_hash": version["viewer_hash"], "frames": len(actual),
              "finishes": finishes, "background": background, "gaps": gaps, "review_pixels": sum(g["pixels"] for g in gaps.values()),
              "changed_pixels": dict(sorted(changed.items(), key=lambda p: -p[1]))}
    sheet.save(output / "overview.jpg", quality=96)
    for name, data in [("poses", poses), ("actual", actual), ("report", report)]:
        (output / (name + ".json")).write_text(json.dumps(data, indent=2), encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="visual-grid", type=folder)
    parser.add_argument("--compare", type=folder)
    parser.add_argument("--max-background", type=int, help="Fail above this number of background pixels")
    parser.add_argument("--check-new-gaps", action="store_true",
                        help="Reject any exposed background outside the reviewed K62 roof seam")
    parser.add_argument("--sector", choices=("all", "district", "west"), default="all")
    args = parser.parse_args()
    frame = district()
    jobs = []
    if args.sector != "west":
        jobs.append(("district", args.out, cameras(*frame), frame, args.compare))
    if args.sector != "district":
        if ET.parse(ROOT / "planas/map.svg").find('.//*[@data-object-id="k62-west-lawn"]') is None:
            if args.sector == "west":
                parser.error("No western extension in this drawing")
        else:
            poses, mask = western_grid(frame)
            standalone = args.sector == "west"
            out = args.out if standalone else args.out / "west"
            previous = args.compare
            if previous and not standalone:
                # The K61 baseline predates the additional area.
                previous = previous / "west" if (previous / "west").is_dir() else None
            jobs.append(("west", out, poses, mask, previous))
    failed = False
    for sector, output, poses, mask, previous in jobs:
        report = capture(output, poses, mask, previous)
        print(f"{report['frames']} frames, {len(report['gaps'])} for review, "
              f"{report['review_pixels']} background pixels. {output / 'report.json'}")
        for key, issue in report["gaps"].items():
            print(f"{key} {issue['pixels']} px, bounds {issue['bounds']}")
            if args.check_new_gaps and is_new_gap(sector, key, issue):
                failed = True
                view = ",".join(map(str, poses[key]))
                print(f"New gap in {sector}/{key}, inspect {output / (key + '.jpg')} "
                      f"https://edgaraspet.github.io/ravylume-kvartalo-planas/planas/#view={view}")
        if report["finishes"]["failures"]:
            print(report["finishes"]["failures"][:10])
            failed = True
        if args.max_background is not None and report["review_pixels"] > args.max_background:
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
