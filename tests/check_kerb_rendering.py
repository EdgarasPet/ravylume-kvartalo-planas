"""Run with Playwright and Chrome from the project root to check the SVG kerb pass."""

import json
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright


def verify(source: Path) -> dict:
    template = Path("planas/index.html").read_text(encoding="utf8")
    start = template.index("const finishKerbs =")
    end = template.index("const prepareDrawing", start)
    # Exercise the detached SVG used by the live refresh, including a second pass.
    probe = """data => {
        const parse = text => new DOMParser().parseFromString(text, 'image/svg+xml').documentElement;
        const stats = svg => [
            svg.querySelectorAll('[data-kerb-joint]').length,
            svg.querySelectorAll('circle[display="none"]').length
        ];
        const test = parse(data);
        finishKerbs(test);
        const once = stats(test);
        finishKerbs(test);
        if (!once[0] || String(once) !== String(stats(test))) throw Error('Expected stable joints');

        function count(lines) {
            const groups = lines.map((d,i) => '<g data-object-id="g'+i+'">' +
                '<path fill="none" stroke="#74736c" d="'+d+'"/>' +
                '<path fill="none" stroke="#bcb9ae" d="'+d+'"/></g>');
            const svg = parse('<svg xmlns="http://www.w3.org/2000/svg">'+groups.join('')+'</svg>');
            finishKerbs(svg);
            return stats(svg)[0];
        }
        const a = 'M1 1 L1 2', b = 'M1 2 L2 2';
        const cases = [
            count([a,b]),                   // common end
            count([a,'M1.01 2 L2 2']),     // open gap
            count([a,b,'M1 2 L1 3']),      // branch
            count([a,'M1 2 L1 1']),        // retraced edge
            count([a,'M1 2 Q2 2 2 3'])     // curve
        ];
        if (String(cases) !== '1,0,0,0,1') throw Error('Unexpected joins ' + cases);
        return {joints: once[0], retired_caps: once[1], tests: cases};
    }"""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        try:
            script = probe.replace("data => {", "data => {\n" + template[start:end], 1)
            return browser.new_page().evaluate(script, source.read_text(encoding="utf8"))
        finally:
            browser.close()


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1] if len(sys.argv) > 1 else "planas/map.svg"))))
