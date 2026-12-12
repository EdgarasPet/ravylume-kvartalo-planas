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


def sample_pixels(array, pose, frame, background):
    """Count background strictly inside the circle, once per point, excluding AA edges."""
    import numpy as np
    x, y, w, h = pose
    cx, cy, r = frame
    height, width = array.shape[:2]
    dx, dy = w / width, h / height
    left = x + (np.arange(width) + .5) * dx
    top = y + (np.arange(height) + .5) * dy
    core = ((np.abs(left - x - w / 2) < PITCH / 2)[None, :] &
            (np.abs(top - y - h / 2) < PITCH / 2)[:, None])
    inside = (left - cx) ** 2 + (top[:, None] - cy) ** 2 < (r - 2 * max(dx, dy)) ** 2
    dark = inside & core
    for channel, value in enumerate(background):
        dark &= np.abs(array[:, :, channel].astype('int16') - value) <= 3
    rows, cols = np.nonzero(dark)
    if not len(rows):
        return None
    return {"pixels": len(rows), "area_m2": round(len(rows)*dx*dy, 5),
            "bounds": [round(float(z), 3) for z in (left[cols.min()], top[rows.min()],
                                                    left[cols.max()], top[rows.max()])]}


def folder(name):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", name):
        raise ValueError("Use a folder name within .map-work")
    return ROOT / ".map-work" / name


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
              "background": background, "gaps": gaps, "review_pixels": sum(g["pixels"] for g in gaps.values()),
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
    args = parser.parse_args()
    frame = district()
    report = capture(args.out, cameras(*frame), frame, args.compare)
    print(f"{report['frames']} frames, {len(report['gaps'])} for review, "
          f"{report['review_pixels']} background pixels. {args.out / 'report.json'}")
    for key, issue in report["gaps"].items():
        print(f"{key} {issue['pixels']} px, bounds {issue['bounds']}")
    return int(args.max_background is not None and report["review_pixels"] > args.max_background)


if __name__ == "__main__":
    sys.exit(main())
