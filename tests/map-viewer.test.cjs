const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const path = require('node:path');
const os = require('node:os');
const { spawnSync } = require('node:child_process');

const repo = path.join(__dirname, '..');
const template = fs.readFileSync(path.join(repo, 'planas/index.html'), 'utf8');
const source = template.match(/<script>([\s\S]*?)<\/script>/)[1];
const sha256 = value => crypto.createHash('sha256').update(value).digest('hex');
const oldHash = 'a'.repeat(64), viewer = 'b'.repeat(64), nextViewer = 'c'.repeat(64);
const svg = '<svg xmlns="http://www.w3.org/2000/svg"><g data-object-id="new"/></svg>';
const svgHash = sha256(svg);
const settle = () => new Promise(resolve => setImmediate(resolve));
const pilot = {
  id: 'small-courtyard', code: 'KL-Z001', name: 'Mažasis kiemas',
  purpose: 'Aikštelė, takai ir želdynai', bbox: [58, 263, 96, 301],
  boundary_kind: 'work-area', boundary: { d: 'M58 263L96 263L96 301L58 301Z', fill_rule: 'nonzero' },
  status_label: 'Projektinis pasiūlymas', address_status_label: 'Adresas tikslinamas'
};
const legacy = {
  id: 'north', code: 'KL-Z002', name: 'Šiaurinė dalis', purpose: '',
  bbox: [20, 120, 80, 175], boundary_kind: 'view-window', boundary: null,
  status_label: '', address_status_label: ''
};
const manifest = (map_hash = svgHash, viewer_hash = viewer, build_time = 2000) => ({
  ok: true, json: async () => ({ map_hash, viewer_hash, revision: 'new', build_time })
});
const asset = (body = svg) => ({ ok: true, arrayBuffer: async () => Buffer.from(body) });
const htmlAsset = hash => ({ ok: true, text: async () =>
  '<main id="rv-simple-plan" data-viewer-hash="' + hash + '"><svg id="rv-plan-canvas"></svg></main>' });

function fixture(responses, initial = {}) {
  const storage = new Map(Object.entries(initial.storage || {}));
  const navRelease = [], timers = new Map(), actions = {}, listeners = {}, calls = [], navigations = [];
  let timerId = 0, replaces = 0, handler, onResize, document;
  let width = initial.width || 900, height = initial.height || 600;
  const liveUrl = new URL(initial.url || 'https://example.test/planas/');
  const location = { href: liveUrl.href, pathname: liveUrl.pathname, hash: liveUrl.hash };
  const addListener = (target, event, callback) => {
    const previous = target[event];
    target[event] = previous ? value => { previous(value); callback(value); } : callback;
  };
  const node = (tagName = 'div') => {
    const element = {
      tagName: tagName.toUpperCase(), dataset: {}, attrs: {}, children: [], listeners: {},
      hidden: false, value: '', checked: true, textContent: '',
      classList: { toggle() {} }, setPointerCapture() {},
      addEventListener(event, callback) { addListener(this.listeners, event, callback); },
      setAttribute(key, value) { this.attrs[key] = String(value); },
      getAttribute(key) { return this.attrs[key]; },
      appendChild(child) { this.children.push(child); return child; },
      focus() { document.activeElement = this; },
      closest(selector) { return selector.split(',').some(tag => tag.trim().toUpperCase() === this.tagName) ? this : null; }
    };
    Object.defineProperty(element, 'innerHTML', { set() { throw Error('Registry metadata must never enter innerHTML'); } });
    return element;
  };
  const canvas = node('svg');
  canvas.children = ['old'];
  canvas.querySelector = selector => selector === '[data-object-id="k62-west-lawn"]' &&
    (canvas.children[0] === 'old' ? initial.west : canvas.children[0]?.key === 'k62-west-lawn') ? {} : null;
  canvas.getBoundingClientRect = () => ({ left: 0, top: 0, width, height });
  canvas.replaceChildren = (...children) => { canvas.children = children; replaces++; };
  const controls = {
    '#rv-plan-canvas': canvas,
    '[data-map-action="in"]': node('button'), '[data-map-action="out"]': node('button'),
    '[data-map-action="full"]': node('button'), '[data-map-status]': node(),
    '[data-zone-action="toggle"]': node('button'),
    '[data-zone-notes-toggle]': node('input')
  };
  for (const name of ['panel', 'select', 'card', 'name', 'purpose', 'kind', 'status', 'address',
    'boundary-control', 'boundary-toggle', 'approximate', 'overlay', 'outline-halo', 'outline']) {
    controls['[data-zone-' + name + ']'] = node(name === 'select' ? 'select' : name === 'boundary-toggle' ? 'input' : 'div');
  }
  controls['[data-zone-panel]'].hidden = true;
  controls['[data-zone-card]'].hidden = true;
  controls['[data-zone-select]'].appendChild(node('option'));
  const data = node('script');
  data.textContent = initial.payloadText ?? JSON.stringify({ zones: initial.zones || [pilot, legacy] });
  const root = node('main');
  root.dataset = { mapHash: oldHash, viewerHash: initial.viewerHash || viewer, revision: 'old', buildTime: String(initial.buildTime ?? 1000) };
  root.querySelector = selector => controls[selector];
  document = {
    hidden: false, activeElement: null,
    getElementById: id => id === 'rv-simple-plan' ? root : id === 'rv-zone-data' ? data : null,
    createElement: node,
    addEventListener(event, callback) { addListener(listeners, event, callback); },
    importNode: element => ({ ...element })
  };
  class DOMParser {
    parseFromString(text, type) {
      if (type === 'text/html') {
        const hash = text.match(/data-viewer-hash="([a-f0-9]+)"/)?.[1];
        return { getElementById: id => id === 'rv-simple-plan' && hash ? { dataset: { viewerHash: hash } }
          : id === 'rv-plan-canvas' && text.includes('id="rv-plan-canvas"') ? {} : null };
      }
      return { querySelector: () => null, documentElement: {
        localName: 'svg', namespaceURI: 'http://www.w3.org/2000/svg',
        childNodes: [{ key: text.includes('data-object-id="k62-west-lawn"') ? 'k62-west-lawn' : 'new' }],
        querySelector: selector => selector === '[data-object-id]' ? {} : null, querySelectorAll: () => []
      } };
    }
  }
  const context = {
    document, window: { requestAnimationFrame: initial.requestAnimationFrame,
      addEventListener(event, callback) { addListener(actions, event, callback); } },
    sessionStorage: { getItem: key => storage.get(key) ?? null, setItem: (key, value) => storage.set(key, String(value)) },
    history: { replaceState(_state, _title, value) { const next = new URL(value, location.href); Object.assign(location, { href: next.href, pathname: next.pathname, hash: next.hash }); } },
    location: Object.assign(location, { replace: url => { navigations.push(url); navRelease.push(storage.get('ravylume-simple-plan-release')); } }),
    navigator: { onLine: true }, URL, URLSearchParams, Map, Number, Math, Date, JSON, Uint8Array, TextDecoder, AbortController, DOMParser,
    ResizeObserver: class { constructor(callback) { onResize = callback; } observe() {} },
    crypto: { subtle: { digest: async (_, bytes) => crypto.createHash('sha256').update(Buffer.from(bytes)).digest() } },
    setInterval: callback => { handler = callback; },
    setTimeout: (callback, delay) => { timers.set(++timerId, { callback, delay }); return timerId; },
    clearTimeout: id => timers.delete(id),
    fetch: async url => { calls.push(String(url)); const response = responses.shift(); if (response instanceof Error) throw response; if (!response) throw Error('Unexpected fetch'); return response; }
  };
  vm.runInNewContext(source, context);
  return {
    root, canvas, controls, calls, navigations, storage, navRelease, responses, location, actions, listeners, document,
    control: key => controls['[data-zone-' + key + ']'],
    select(code) { const select = controls['[data-zone-select]']; select.value = code; select.listeners.change(); },
    resize(nextWidth, nextHeight) { width = nextWidth; height = nextHeight; onResize(); },
    settleMotion() { for (const [id, timer] of [...timers]) if (timer.delay === 130) { timers.delete(id); timer.callback(); } },
    flushViewLink() { for (const [id, timer] of [...timers]) if (timer.delay === 180) { timers.delete(id); timer.callback(); } },
    get replaces() { return replaces; }, run: () => handler()
  };
}

const tests = [];
const test = (name, callback) => tests.push({ name, callback });
const close = (actual, expected, message) => assert.ok(Math.abs(actual - expected) < .00001, message || `${actual} != ${expected}`);

test('Full plan fits the western extension in landscape and portrait, including a shared phone view', async () => {
  const f = fixture([manifest(oldHash)], {west:true});
  await settle();
  f.controls['[data-map-action="full"]'].listeners.click();
  const check = (v, span) => {
    const [x,y,w,h] = v.root.dataset.viewBox.split(',').map(Number);
    close(x + w/2, 23.44);
    close(y + h/2, 215.54);
    close(h, span);
    assert.ok(x <= -109.99999 && y <= 109.00001 && x + w >= 156.87999 && y + h >= 322.07999);
  };
  check(f,213.08);
  f.resize(360,820);
  check(f,266.88*820/360);
  f.flushViewLink();
  const shared = fixture([manifest(oldHash)], {west:true,url:f.location.href});
  await settle();
  check(shared,213.08);
  f.controls['[data-map-action="in"]'].listeners.click();
  close(Number(f.root.dataset.viewSpan),266.88*820/360/1.5);
  f.resize(900,600);
  close(Number(f.root.dataset.viewSpan),266.88*820/360/1.5);
});

test('Live SVG replacement refits only full-plan cameras and restores the original disk on rollback', async () => {
  const expanded = svg.replace('"new"', '"k62-west-lawn"');
  const f = fixture([manifest(oldHash)], {url:'https://example.test/planas/#full=1'});
  await settle();
  const disk = f.root.dataset.viewBox;
  close(Number(f.root.dataset.viewSpan),208);
  f.responses.push(manifest(sha256(expanded),viewer,3000),asset(expanded));
  await f.run();
  close(Number(f.root.dataset.viewSpan),213.08);
  f.responses.push(manifest(svgHash,viewer,4000),asset());
  await f.run();
  assert.equal(f.root.dataset.viewBox,disk);
  f.controls['[data-map-action="in"]'].listeners.click();
  const manual = f.root.dataset.viewBox;
  f.responses.push(manifest(sha256(expanded),viewer,5000),asset(expanded));
  await f.run();
  assert.equal(f.root.dataset.viewBox,manual);
  f.root.listeners.keydown({key:'Home',preventDefault(){}});
  close(Number(f.root.dataset.viewSpan),213.08);
});

test('optional entrance notes survive a drawing refresh without moving the camera or changing the work boundary', async () => {
  const f = fixture([manifest(), asset()], { url: 'https://example.test/planas/#zone=KL-Z001&view=50,260,30,20' });
  const toggle = f.control('notes-toggle');
  const initial = f.canvas.getAttribute('viewBox');
  assert.equal(toggle.checked, false);
  assert.notEqual(f.root.dataset.showNotes, 'true');
  toggle.checked = true;
  toggle.listeners.change();
  await settle();
  assert.equal(f.replaces, 1);
  assert.equal(f.root.dataset.showNotes, 'true');
  assert.equal(f.root.dataset.mapHash, svgHash);
  toggle.checked = false;
  toggle.listeners.change();
  assert.equal(f.root.dataset.showNotes, 'false');
  assert.equal(f.control('overlay').getAttribute('visibility'), 'visible');
  assert.equal(f.canvas.getAttribute('viewBox'), initial);
  assert.equal(f.root.dataset.zoneCode, pilot.code);
});

test('manifest/network failures and SVG hash mismatch retain the current map', async () => {
  for (const response of [{ ok: false }, { ok: true, json: async () => { throw Error('bad json'); } }, new Error('offline')]) {
    const f = fixture([response]); await settle(); assert.deepEqual(f.canvas.children, ['old']); assert.equal(f.replaces, 0);
  }
  const f = fixture([manifest(), asset('wrong bytes')]); await settle(); assert.equal(f.replaces, 0); assert.equal(f.root.dataset.mapHash, oldHash);
});

test('verified map replacement preserves zoom and the selected boundary overlay', async () => {
  const f = fixture([manifest(), asset()], { url: 'https://example.test/planas/#zone=KL-Z001' });
  const before = f.canvas.getAttribute('viewBox');
  f.controls['[data-map-action="in"]'].listeners.click();
  const zoomed = f.canvas.getAttribute('viewBox'); assert.notEqual(before, zoomed);
  await settle(); assert.equal(f.replaces, 1); assert.equal(f.canvas.getAttribute('viewBox'), zoomed);
  assert.equal(f.root.dataset.mapHash, svgHash); assert.equal(f.control('overlay').getAttribute('viewBox'), zoomed);
  assert.equal(f.control('outline').getAttribute('d'), pilot.boundary.d); assert.equal(f.control('overlay').getAttribute('visibility'), 'visible');
});

test('same release performs no asset fetch or navigation', async () => {
  const f = fixture([manifest(oldHash)]); await settle(); assert.equal(f.calls.length, 1); assert.equal(f.replaces, 0); assert.equal(f.navigations.length, 0);
});

test('viewer navigation requires fetched HTML with matching release root and canvas', async () => {
  for (const html of [null, '<main id="rv-simple-plan" data-viewer-hash="' + viewer + '"><svg id="rv-plan-canvas"></svg></main>', '<main id="rv-simple-plan" data-viewer-hash="' + nextViewer + '"></main>']) {
    const f = fixture([manifest(svgHash, nextViewer), html === null ? { ok: false } : { ok: true, text: async () => html }]);
    await settle(); assert.equal(f.navigations.length, 0); assert.equal(f.replaces, 0);
  }
});

test('viewer update persists live camera, selected zone and release watermark before navigation', async () => {
  const f = fixture([manifest(svgHash, nextViewer), htmlAsset(nextViewer)], { url: 'https://example.test/planas/#zone=KL-Z001&view=50,260,30,20' });
  f.controls['[data-map-action="in"]'].listeners.click();
  const current = f.canvas.getAttribute('viewBox').split(' ').map(Number); await settle();
  assert.equal(f.navigations.length, 1); const nextUrl = new URL(f.navigations[0]);
  assert.equal(nextUrl.pathname, '/planas/index.' + nextViewer + '.html');
  const params = new URLSearchParams(nextUrl.hash.slice(1)); assert.equal(params.get('zone'), 'KL-Z001');
  params.get('view').split(',').map(Number).forEach((value, i) => close(value, current[i]));
  assert.equal(f.storage.get('ravylume-simple-plan-release'), '2000'); assert.deepEqual(f.navRelease, ['2000']);
  assert.equal(JSON.parse(f.storage.get('ravylume-simple-plan-camera')).zone, 'KL-Z001'); assert.equal(f.replaces, 0);
});

test('old releases cannot roll back the viewer and matching hashes advance the watermark', async () => {
  for (const initial of [{ buildTime: 2000 }, { storage: { 'ravylume-simple-plan-release': '2000' } }]) {
    const f = fixture([manifest(oldHash, nextViewer, 1500)], initial); await settle(); assert.equal(f.calls.length, 1); assert.equal(f.replaces, 0); assert.equal(f.navigations.length, 0);
  }
  const f = fixture([manifest(), asset()]); await settle(); f.responses.push(manifest(oldHash, viewer, 1500)); await f.run();
  assert.equal(f.calls.length, 3); assert.equal(f.replaces, 1); assert.equal(f.root.dataset.mapHash, svgHash);
  const same = fixture([manifest(oldHash, viewer, 2500)]); await settle(); assert.equal(same.storage.get('ravylume-simple-plan-release'), '2500');
});

test('shared view and immediate pagehide preserve the latest camera', async () => {
  const f = fixture([manifest(oldHash)], { url: 'https://example.test/planas/#view=50,260,30,20' }); await settle();
  assert.equal(f.canvas.getAttribute('viewBox'), '50 260 30 20');
  f.controls['[data-map-action="in"]'].listeners.click(); f.flushViewLink();
  close(Number(new URLSearchParams(new URL(f.location.href).hash.slice(1)).get('view').split(',')[3]), 20 / 1.5);
  f.actions.pagehide();
  const restored = fixture([manifest(oldHash)], { storage: Object.fromEntries(f.storage), url: f.location.href }); await settle();
  close(Number(restored.root.dataset.viewSpan), 20 / 1.5);
  restored.controls['[data-map-action="in"]'].listeners.click(); const latest = Number(restored.root.dataset.viewSpan); restored.actions.pagehide();
  const immediate = fixture([manifest(oldHash)], { storage: Object.fromEntries(restored.storage), url: restored.location.href }); await settle(); close(Number(immediate.root.dataset.viewSpan), latest);
  const invalid = fixture([manifest(oldHash)], { url: 'https://example.test/planas/#view=NaN,0,20,20' }); await settle();
  assert.ok(invalid.canvas.getAttribute('viewBox').split(' ').every(value => Number.isFinite(Number(value))));
});

test('old and new audit links open the same junction even with a saved camera', async () => {
  for (const box of ['-24.67,230.05,6,4','-24.67,229.55,6,5']) {
    const f = fixture([manifest(oldHash)], { url: 'https://example.test/planas/#view='+box,
      storage: {'ravylume-simple-plan-camera': JSON.stringify({x:0,y:0,span:208})} });
    await settle();
    const [x,y] = f.root.dataset.viewCenter.split(',').map(Number);
    close(x,-21.67); close(y,232.05); close(Number(f.root.dataset.viewSpan),5);
  }
});

test('zone-only links fit the pilot and expose clear Lithuanian labels', async () => {
  const f = fixture([manifest(oldHash)], { url: 'https://example.test/planas/#zone=KL-Z001' }); await settle();
  assert.equal(f.root.dataset.zoneCode, pilot.code); assert.equal(f.control('select').value, pilot.code); assert.equal(f.control('panel').hidden, false);
  assert.equal(f.control('name').textContent, pilot.name); assert.equal(f.control('purpose').textContent, pilot.purpose);
  assert.equal(f.control('kind').textContent, 'Darbo riba'); assert.equal(f.control('status').textContent, 'Projektinis pasiūlymas');
  assert.equal(f.control('address').textContent, 'Adresas tikslinamas'); assert.equal(f.control('approximate').hidden, true);
  close(Number(f.root.dataset.viewSpan), 41.8); assert.equal(f.root.dataset.viewCenter, '77,282');
  assert.deepEqual(f.control('select').children.slice(1).map(option => option.textContent), [pilot.name, legacy.name]);
});

test('an explicit view wins over zone fit and saved camera, including on resize', async () => {
  const saved = JSON.stringify({ x: 1, y: 1, span: 300, zone: legacy.code, isFull: false });
  const f = fixture([manifest(oldHash)], { url: 'https://example.test/planas/#zone=KL-Z001&view=50,260,30,20', storage: { 'ravylume-simple-plan-camera': saved } }); await settle();
  assert.equal(f.canvas.getAttribute('viewBox'), '50 260 30 20'); assert.equal(f.root.dataset.zoneCode, pilot.code);
  f.resize(600, 900); close(Number(f.root.dataset.viewSpan), 20); assert.equal(f.root.dataset.viewCenter, '65,270');
});

test('boundary preference persists and legacy windows never draw a guessed boundary', async () => {
  const f = fixture([manifest(oldHash)]); f.controls['[data-zone-action="toggle"]'].listeners.click(); f.select(pilot.code);
  const current = f.canvas.getAttribute('viewBox'); f.control('boundary-toggle').checked = false; f.control('boundary-toggle').listeners.change();
  assert.equal(f.control('overlay').getAttribute('visibility'), 'hidden'); assert.equal(f.canvas.getAttribute('viewBox'), current);
  f.controls['[data-zone-action="toggle"]'].listeners.click(); f.actions.pagehide();
  const restored = fixture([manifest(oldHash)], { url: f.location.href, storage: Object.fromEntries(f.storage) }); await settle();
  assert.equal(restored.control('boundary-toggle').checked, false); assert.equal(restored.control('overlay').getAttribute('visibility'), 'hidden'); assert.equal(restored.control('panel').hidden, true);
  restored.select(legacy.code); assert.equal(restored.control('kind').textContent, 'Peržiūros sritis'); assert.equal(restored.control('boundary-control').hidden, true);
  assert.equal(restored.control('approximate').hidden, false); assert.equal(restored.control('outline').getAttribute('d'), ''); assert.equal(restored.control('overlay').getAttribute('visibility'), 'hidden');
  restored.select(''); assert.equal(restored.control('card').hidden, true); assert.equal(new URLSearchParams(new URL(restored.location.href).hash.slice(1)).has('zone'), false);
});

test('selected zones refit on resize while a manually moved camera stays put', async () => {
  const f = fixture([manifest(oldHash)]); f.select(pilot.code); f.resize(400, 800); close(Number(f.root.dataset.viewSpan), 83.6);
  assert.equal(f.control('overlay').getAttribute('viewBox'), f.canvas.getAttribute('viewBox'));
  f.controls['[data-map-action="in"]'].listeners.click(); const span = Number(f.root.dataset.viewSpan); f.resize(900, 600); close(Number(f.root.dataset.viewSpan), span);
  f.canvas.listeners.pointerdown({ pointerType: 'mouse', button: 0, pointerId: 1, clientX: 450, clientY: 300 });
  f.canvas.listeners.pointermove({ pointerId: 1, clientX: 480, clientY: 315 }); f.canvas.listeners.pointerup({ pointerId: 1 });
  const center = f.root.dataset.viewCenter; f.resize(400, 800); assert.equal(f.root.dataset.viewCenter, center); close(Number(f.root.dataset.viewSpan), span);
  await settle();
});

test('native zone select keyboard navigation does not pan and Escape returns focus', async () => {
  const f = fixture([manifest(oldHash)]); f.controls['[data-zone-action="toggle"]'].listeners.click(); assert.equal(f.document.activeElement, f.control('select'));
  const before = f.canvas.getAttribute('viewBox'); let prevented = false;
  f.root.listeners.keydown({ key: 'ArrowDown', target: f.control('select'), preventDefault() { prevented = true; } });
  assert.equal(prevented, false); assert.equal(f.canvas.getAttribute('viewBox'), before);
  f.root.listeners.keydown({ key: 'Escape', target: f.control('select'), preventDefault() {} });
  assert.equal(f.control('panel').hidden, true); assert.equal(f.document.activeElement, f.controls['[data-zone-action="toggle"]']); await settle();
});

test('metadata stays text, invalid zones are excluded and legacy paths cannot become real boundaries', async () => {
  const name = '</script><img src=x onerror=alert(1)>', malicious = { ...pilot, name, purpose: name, status_label: name };
  const f = fixture([manifest(oldHash)], { zones: [malicious, { ...legacy, boundary: pilot.boundary }, { ...pilot, code: 'invalid', bbox: [1, 2, null, 3] }] });
  f.select(pilot.code); assert.equal(f.control('name').textContent, name); assert.equal(f.control('select').children[1].textContent, name);
  assert.equal(f.control('select').children.length, 3); f.select(legacy.code); assert.equal(f.control('outline').getAttribute('d'), '');
  for (const payloadText of ['{bad json', 'null', '[]']) {
    const invalid = fixture([manifest(oldHash)], { payloadText }); assert.equal(invalid.controls['[data-zone-action="toggle"]'].hidden, true);
  }
  await settle();
});

test('a fresh viewer restores only camera preferences and resolves zone data from the new release', async () => {
  const f = fixture([manifest(oldHash)], { url: 'https://example.test/planas/#zone=KL-Z001' }); f.select(pilot.code); f.controls['[data-map-action="in"]'].listeners.click(); f.actions.pagehide();
  const changed = { ...pilot, name: 'Atnaujinta zona', boundary: { d: 'M58 263L90 263L90 290Z', fill_rule: 'nonzero' } };
  const fresh = fixture([manifest(oldHash, nextViewer, 3000)], { viewerHash: nextViewer, zones: [changed], storage: Object.fromEntries(f.storage), url: f.location.href }); await settle();
  assert.equal(fresh.control('name').textContent, changed.name); assert.equal(fresh.control('outline').getAttribute('d'), changed.boundary.d);
  const previousCamera = f.canvas.getAttribute('viewBox').split(' ').map(Number);
  fresh.canvas.getAttribute('viewBox').split(' ').map(Number).forEach((value, i) => close(value, previousCamera[i]));
  const removed = fixture([manifest(oldHash)], { zones: [legacy], storage: Object.fromEntries(f.storage), url: f.location.href }); await settle();
  assert.equal(removed.root.dataset.zoneCode, ''); assert.equal(removed.control('overlay').getAttribute('visibility'), 'hidden');
});

test('Wheel bursts keep every delta and pointer anchor but render once per frame, then restore detail', () => {
  const frames = [];
  const f = fixture([manifest(oldHash)], { url:'https://example.test/planas/#view=0,0,20,20',
    requestAnimationFrame: callback => frames.push(callback) });
  assert.equal(f.root.dataset.materialDetail,'detail');
  f.resize(900,400);
  assert.equal(f.root.dataset.materialDetail,'street');
  f.resize(900,180);
  assert.equal(f.root.dataset.materialDetail,'district');
  f.resize(900,600);
  const old = f.canvas.getAttribute('viewBox');
  for (let i=0;i<4;i++) f.canvas.listeners.wheel({clientX:675,clientY:150,deltaY:-12,deltaMode:0,preventDefault(){}});
  assert.equal(frames.length,1);
  assert.equal(f.canvas.getAttribute('viewBox'),old);
  assert.equal(f.root.dataset.moving,'true');
  frames.shift()();
  const [x,y,w,h] = f.canvas.getAttribute('viewBox').split(' ').map(Number);
  close(h,20*Math.exp(-48*.0015));
  close(x+.75*w,17.5);
  close(y+.25*h,5);
  f.settleMotion();
  assert.equal(f.root.dataset.moving,'false');
  assert.equal(f.root.dataset.materialDetail,'detail');
});

test('real build embeds safely escaped metadata in its checksum and preserves authoritative SVG bytes', () => {
  const temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'ravylume-viewer-test-'));
  try {
    fs.mkdirSync(path.join(temporary, 'map_engine')); fs.mkdirSync(path.join(temporary, 'scripts')); fs.mkdirSync(path.join(temporary, 'planas'));
    for (const file of fs.readdirSync(path.join(repo, 'map_engine'))) {
      if (/\.(py|json|jsonl)$/.test(file) || file === 'DESIGN-DNA.md') fs.copyFileSync(path.join(repo, 'map_engine', file), path.join(temporary, 'map_engine', file));
    }
    fs.copyFileSync(path.join(repo, 'scripts/build_pages.py'), path.join(temporary, 'scripts/build_pages.py'));
    for (const file of ['index.html', 'map.svg']) fs.copyFileSync(path.join(repo, 'planas', file), path.join(temporary, 'planas', file));
    const registryPath = path.join(temporary, 'map_engine/registry.json');
    const registry = JSON.parse(fs.readFileSync(registryPath));
    registry.zones = [{ id: 'viewer-fixture', name: 'Peržiūros zona', bbox: [58, 263, 96, 301], aliases: [] }];
    fs.writeFileSync(registryPath, JSON.stringify(registry));
    const original = fs.readFileSync(path.join(temporary, 'planas/map.svg'));
    const build = () => {
      const result = spawnSync(process.env.PYTHON || 'python', ['scripts/build_pages.py'], { cwd: temporary, encoding: 'utf8' });
      assert.equal(result.status, 0, result.stdout + result.stderr);
      const release = JSON.parse(fs.readFileSync(path.join(temporary, 'public/planas/version.json')));
      const html = fs.readFileSync(path.join(temporary, 'public/planas/index.html'), 'utf8');
      const encoded = html.match(/<script type="application\/json" id="rv-zone-data">([\s\S]*?)<\/script>/)[1];
      assert.equal(release.viewer_hash, sha256(template.replace('__ZONE_DATA__', encoded)));
      assert.equal(release.map_hash, sha256(original));
      const audit = JSON.parse(fs.readFileSync(path.join(temporary, 'public/planas/quality.' + release.map_hash + '.json')));
      assert.equal(audit.map_hash, release.map_hash);
      assert.equal(audit.errors, 0);
      assert.ok(audit.coverage.edge.lines > 0 && audit.coverage.surface.polygons > 0);
      assert.equal(audit.openings.length, audit.coverage.mounted_openings);
      assert.ok(audit.openings.length > 0 && audit.openings.every(p => p.mounted && p.axis.length === 4));
      assert.equal(audit.coverage.entrances.connected, audit.openings.filter(p => p.status === 'ok').length);
      assert.ok(html.includes('data-audit-doors'));
      assert.ok(html.includes('id="rv-audit-routes"') && html.includes('id="rv-route-line"'));
      const pedestrians = audit.openings.filter(p => p.profile !== 'loading');
      assert.equal(audit.coverage.routes.linked, pedestrians.length);
      assert.equal(audit.coverage.routes.landings, Object.keys(audit.landings).length);
      assert.equal(audit.coverage.routes_no_steps.pedestrian_starts, pedestrians.length);
      for (const {route_no_steps: route} of pedestrians) {
        assert.ok(!route.via.includes('steps'));
        if (route.status === 'unresolved') assert.deepEqual(route.points, []);
      }
      const yard = pedestrians.find(p => p.id === 'service-yard-staff-door');
      assert.ok(yard.route.via.includes('ramp'));
      assert.equal(yard.route_no_steps.status, 'unresolved');
      assert.equal(yard.route_stairs.target, yard.route.target);
      assert.deepEqual(yard.route_stairs.via, ['steps']);
      // Intersect both polylines with a cut between the two landings.
      // The return has to be left of the central post, the other choice
      // inside the neighbouring flight. Neither can jump at the canopy.
      function switches(points) {
        const xs = [];
        for (let i=1; i<points.length; i++) {
          const [a,b] = points[i-1], [c,d] = points[i];
          if ((b>245.15) === (d>245.15)) continue;
          const x = a+(c-a)*(245.15-b)/(d-b);
          if (x>0 && x<23) xs.push(x);
        }
        return xs;
      }
      const turn = switches(yard.route.points), flight = switches(yard.route_stairs.points);
      assert.ok(turn.length === 1 && turn[0]>13 && turn[0]<14.68);
      assert.ok(flight.length === 1 && flight[0]>3.4 && flight[0]<5.9);
      assert.ok(!pedestrians.find(p => p.id === 'door-2').route.via.includes('ramp'));
      for (const {route} of pedestrians) {
        assert.ok(route.length > 0 && route.points.length > route.lead_points);
        if (route.status === 'crossing') assert.deepEqual(route.points.at(-1), audit.landings[route.target]);
        else assert.equal(route.status, 'local');
      }
      assert.ok(fs.readFileSync(path.join(temporary, 'public/planas/map.' + release.map_hash + '.svg')).equals(original));
      assert.ok(fs.readFileSync(path.join(temporary, 'planas/map.svg')).equals(original));
      assert.equal(fs.readFileSync(path.join(temporary, 'public/planas/index.' + release.viewer_hash + '.html'), 'utf8'), html);
      return { release, html, encoded, data: JSON.parse(encoded) };
    };
    const first = build(), unchanged = build(); assert.equal(first.release.viewer_hash, unchanged.release.viewer_hash);
    const name = '__MAP_HASH__ </script><img src=x onerror=alert(1)> & \u2028 zonos';
    registry.zones[0].name = name; fs.writeFileSync(registryPath, JSON.stringify(registry));
    const changed = build(); assert.notEqual(changed.release.viewer_hash, first.release.viewer_hash); assert.equal(changed.release.map_hash, first.release.map_hash);
    assert.equal(changed.data.zones[0].name, name); assert.ok(!/[<&\u2028\u2029]/.test(changed.encoded)); assert.ok(!changed.html.includes('<img src=x'));
    assert.equal(changed.data.zones[0].boundary, null); assert.equal(changed.data.zones[0].boundary_kind, 'view-window');
  } finally { fs.rmSync(temporary, { recursive: true, force: true }); }
});

test('A pending camera save cannot rewind a newer link before hashchange', async () => {
  const f = fixture([manifest(oldHash)]);
  await settle();
  f.location.hash = '#view=-4,161,18,18';
  f.flushViewLink();
  assert.equal(f.location.hash, '#view=-4,161,18,18');
  f.actions.hashchange();
  assert.equal(f.root.dataset.viewSpan, '18');
  assert.equal(f.root.dataset.viewCenter, '5,170');
});

test('A compound curb ends at the verge only on a retired crossing of the same drive', () => {
  const code = source.slice(source.indexOf('const supportedArc ='), source.indexOf('const finishMouths ='));
  const fit = vm.runInNewContext(code+'; supportedArc');
  const d='M1 1 Q2 3 4 4 Q6 3 7 1';
  const edges=[{drive:new Set(['1 1','4 4','7 1']),verge:new Set(['4 4'])}];
  assert.equal(fit(d,new Set(['1 1']),edges),'M4 4 Q6 3 7 1');
  assert.equal(fit(d,new Set(['7 1']),edges),'M1 1 Q2 3 4 4');
  assert.equal(fit(d,new Set(),edges),undefined);
  assert.equal(fit(d,new Set(['1 1','7 1']),edges),undefined);
  assert.equal(fit(d,new Set(['1 1']),[{drive:new Set(['4 4']),verge:new Set(['4 4'])}]),undefined);
  assert.equal(fit('M1 1 L4 4 L7 1',new Set(['1 1']),edges),undefined);
});

test('A stair bed fits a single continuous paver boundary in either direction', () => {
  const code = source.slice(source.indexOf('const fitStairBed ='), source.indexOf('const finishStairs ='));
  const fit = vm.runInNewContext(code+'; fitStairBed');
  const corners = [[0,0],[3,0],[3,2],[0,2]].map(([x,y])=>({x,y}));
  const walk = [{x:-4,y:0}, corners[0], corners[3], {x:0,y:4}, {x:3,y:4}, corners[2], corners[1], {x:7,y:0}];
  walk[1] = {x:-.05,y:0};
  assert.equal(fit(corners,[walk])[0].x,-.05);
  assert.equal(fit(corners,[[...walk].reverse()])[0].x,-.05);
  assert.equal(fit(corners,[walk,walk]),null);
  assert.equal(fit(corners,[walk.slice(0,3),walk.slice(3)]),null);
  assert.equal(fit(corners,[[walk[0],walk[1],walk[3],walk[2],...walk.slice(4)]]),null);
  walk[1] = {x:-.08,y:0};
  assert.equal(fit(corners,[walk]),null);
});

test('Parking bond follows both sides of 45 degrees and rejects ambiguous inlays', () => {
  const code = source.slice(source.indexOf('const parkingGrid ='), source.indexOf('const prepareBanks ='));
  const angle = vm.runInNewContext(code+'; parkingGrid');
  for (const degrees of [-51,-46,-44,0,3.625,44,46,52]) {
    const c = Math.cos(degrees*Math.PI/180), s = Math.sin(degrees*Math.PI/180);
    const p = [[0,0],[24,0],[24,5],[0,5]].map(([x,y])=>[x*c-y*s,x*s+y*c].join(' '));
    for (const pts of [p,[...p].reverse()]) {
      assert.ok(Math.abs(angle('M'+pts.join(' L')+' Z') - degrees) < .006);
    }
  }
  for (const bad of ['M0 0L1 0L1 1L0 1Z','M0 0L5 0L4 2L5 5Z',
    'M0 0L5 0L5 4L0 4','M0 0L5 0L5 4L0 4ZM0 0L2 2Z','M0 0L5 0Q1 2 5 4L0 4Z']) {
    assert.equal(angle(bad),null);
  }
});

test('Survey turf keeps local shadows clipped, preserves holes and falls back outside the source tile', () => {
  const code = source.slice(source.indexOf('const prepareTurf ='), source.indexOf('const prepareDrawing ='));
  const prepare = vm.runInNewContext(code+'; prepareTurf');
  const make = (localName, attrs={}) => ({
    localName, attrs, children: [],
    getAttribute(key) { return this.attrs[key]; }, hasAttribute(key) { return key in this.attrs; },
    setAttribute(key,value) { this.attrs[key]=value; },
    appendChild(n) { this.children.push(n); }, after(n) { this.layer=n; },
    cloneNode() { return make(localName,{...attrs}); }
  });
  const tile = make('pattern',{x:0,y:0,width:20,height:20,viewBox:'0 0 20 20',patternUnits:'userSpaceOnUse'});
  const bond='url(#site-finish-lawn-_23819a78)', sourceFill='url(#surveyed-turf-819a78)';
  tile.children=[make('rect',{fill:bond}),make('path',{d:'M0 0L3 3L1 4Z'}),make('path',{d:'M17 17L18 17L18 18Z'})];
  tile.parentNode=make('defs');
  const lawn=make('path',{fill:sourceFill,d:'M0 0L5 0L5 5ZM3 1L4 2L4 1Z','fill-rule':'evenodd'});
  const outside=make('path',{fill:sourceFill,d:'M-1 0L5 0L5 5Z'});
  const curve=make('path',{fill:sourceFill,d:'M3 3Q1 2 4 5Z'});
  const svg={querySelector:()=>tile,querySelectorAll:()=>[lawn,outside,curve].filter(p=>p.attrs.fill===sourceFill),
    ownerDocument:{createElementNS:(_,tag)=>make(tag)}};
  prepare(svg); prepare(svg);
  assert.equal(lawn.attrs.fill,bond);
  assert.equal(lawn.layer.children.length,1);
  assert.equal(tile.parentNode.children.length,1);
  const clip=tile.parentNode.children[0];
  assert.equal(lawn.layer.attrs['clip-path'],'url(#'+clip.attrs.id+')');
  assert.equal(clip.children[0].attrs.d,lawn.attrs.d);
  assert.equal(clip.children[0].attrs['clip-rule'],'evenodd');
  assert.equal(curve.attrs.fill,sourceFill);
  assert.equal(outside.attrs.fill,sourceFill);
});

test('Survey-cut kerbs require a unique pair of physical tips and no access or junction', () => {
  const code=source.slice(source.indexOf('const seamPoint ='),source.indexOf('const finishKerbs ='));
  const mate=vm.runInNewContext(code+'; seamPartner');
  const circle={x:0,y:0,r:10};
  const tip=(x,dir,access=false)=>({
    p:{x,y:0},at:d=>({x:x+d*dir,y:0}),length:2,
    group:{closest:query=>query==='[clip-path]' ? (dir<0 ? {getAttribute:()=>'url(#district)'} : null)
      : access && query.includes('[data-cycle-passage]')},
    face:{hasAttribute:()=>false,getAttribute:()=>'.134'},rim:{getAttribute:()=>'.15'}
  });
  const a=tip(10.03,1),b=tip(9.97,-1);
  const check=(tips,arms=()=>[])=>mate(tips[0],tips,circle,arms);
  assert.equal(check([a,b])[0].p.x,10);
  assert.ok(!check([a,tip(9.97,-1,true)]));
  assert.ok(!check([a,b,tip(9.85,-1)]));
  assert.ok(!check([a,b],()=>[{}]));
  assert.ok(!check([a,tip(9.96,-1)]));
  assert.ok(!check([a,tip(9.97,1)]));
  assert.ok(!check([tip(12,1),tip(11.96,-1)]));
  assert.ok(!check([a,{...b,length:.10}]));
  assert.ok(!check([a,{...b,rim:{getAttribute:()=>'.10'}}]));
});

test('Kerb T junctions preserve the crossbar and ignore gaps, forks and crossings', () => {
  const code = source.slice(source.indexOf('const finishKerbs ='), source.indexOf('const prepareDrawing ='));
  const element = () => ({
    attrs: {}, children: [], style: {}, localName: 'path',
    getAttribute(key) { return this.attrs[key]; },
    setAttribute(key,value) { this.attrs[key]=value; },
    hasAttribute(key) { return key in this.attrs; },
    appendChild(child) { this.children.push(child); }
  });
  const finish = vm.runInNewContext(code+'; finishKerbs', {document:{createElementNS:element}});
  // Two concrete pairs in a single garden group must keep the opening.
  const parent = {};
  function pair(x, end, d='M'+x+' 0 L'+end+' 0') {
    return ['#74736c','#bcb9ae'].map(stroke=>({
      ...element(), attrs:{d,fill:'none',stroke,'stroke-width':'0.134'},
      getTotalLength:()=>end-x,getPointAtLength:v=>({x:x+v,y:0})
    }));
  }
  const group = children=>({...element(),children,parentNode:parent,closest:()=>null,
    attrs:{'data-kind':'kerb'},after:()=>{},compareDocumentPosition:()=>0});
  const curve = group(pair(0,4,'M0 0 Q1 0 2 0 Q3 0 4 0'));
  const garden = group([...pair(4,8),...pair(10,14)]);
  const groups = [group(pair(-4,0)),curve,garden];
  finish({querySelectorAll:q=>q==='g[data-object-id]'?groups:[]});
  assert.equal(curve.getAttribute('data-kerb-return'),'0.00000');
  assert.match(curve.children[0].attrs.d,/ C/);
  assert.equal(curve.children[0].attrs.d,curve.children[1].attrs.d);
  // Adjacent cubics must agree in tangent and second derivative.
  const [origin,...segments] = curve.children[0].attrs.d.split(' C');
  const points = [origin.slice(1).split(' ').map(Number)];
  for (const segment of segments) {
    const v = segment.split(' ').map(Number);
    assert.equal(v.length,6);
    for (let i=0;i<6;i+=2) points.push(v.slice(i,i+2));
  }
  assert.ok(segments.length>1);
  for (let i=3;i<points.length-1;i+=3) for (const axis of [0,1]) {
    const at = n => points[i+n][axis];
    assert.ok(Math.abs(at(0)-at(-1)-(at(1)-at(0))) < 1e-7);
    assert.ok(Math.abs(at(-2)-2*at(-1)-at(2)+2*at(1)) < 1e-7);
  }
  assert.equal(garden.children[3].attrs.d,'M10 0 L14 0');
  assert.match(garden.children[1].attrs.d,/ L8 0$/);
  const mixed = group([element(),...pair(20,24),element(),...pair(26,30),element()]);
  mixed.attrs['data-kind']='lawn';
  const repair = group([element(),...pair(31,35)]);
  repair.attrs['data-kind']='surface-restoration';
  finish({querySelectorAll:q=>q==='g[data-object-id]'?[mixed,repair]:[]});
  assert.deepEqual(mixed.children.map(p=>p.hasAttribute('data-kerb-face')),
    [false,false,true,false,false,true,false]);
  assert.equal(repair.children[2].hasAttribute('data-kerb-face'),false);
  // A cut kerb and a single authored corner cover must not split at the mitre.
  const elbow = group(pair(0,.428,'M0 0 L.15 .15 L.30 0'));
  const overlay = group(pair(2,3.2,'M2 0 L2.4 .4 L2.8 0'));
  overlay.attrs['data-kind']='surface-restoration';
  const unit = group(pair(5,5.58));
  const bevel = group(pair(12,13,'M12 0 L12.4 .3 L12.8 0'));
  const run = group(pair(6,11));
  finish({querySelectorAll:q=>q==='g[data-object-id]'?[elbow,overlay,unit,bevel,run]:[]});
  for (const tile of [elbow,overlay,unit,bevel]) {
    assert.equal(tile.children[1].style.strokeDasharray,'none');
    assert.equal(tile.children[1].style.strokeDashoffset,'0');
    assert.ok(tile.children[1].hasAttribute('data-kerb-face'));
  }
  assert.equal(run.children[1].style.strokeDasharray,'0.982 .018');
  const short = group(pair(0,2,'M0 0 Q1 0 2 0'));
  const shortRun = [group(pair(-4,0)),short,group(pair(2,6))];
  finish({querySelectorAll:q=>q==='g[data-object-id]'?shortRun:[]});
  assert.equal(short.getAttribute('data-kerb-return'),'0.00000');
  const survey = group(pair(0,6,Array.from({length:31},(_,i)=>(i?'L':'M')+(i/5)+' 0').join(' ')));
  for (const part of survey.children)
    part.getPointAtLength=x=>({x,y:.018*Math.sin(x*Math.PI)});
  finish({querySelectorAll:q=>q==='g[data-object-id]'?[survey]:[]});
  assert.ok(Number(survey.getAttribute('data-kerb-profile'))>.003);
  assert.equal(survey.children[0].attrs.d,survey.children[1].attrs.d);
  assert.match(survey.children[0].attrs.d,/^M0 0 C/);
  function draw(lines,attribute='data-kerb-tee') {
    const parent={}, joins=[];
    const groups=lines.map(([x,y,X,Y]) => {
      const length=Math.hypot(X-x,Y-y);
      const children=['#74736c','#bcb9ae'].map(stroke=>({
        ...element(), attrs:{d:'M'+x+' '+y+' L'+X+' '+Y,fill:'none',stroke},
        getTotalLength:()=>length, getPointAtLength:s=>({x:x+(X-x)*s/length,y:y+(Y-y)*s/length})
      }));
      return {...element(),children,parentNode:parent,closest:()=>null,after:j=>joins.push(j)};
    });
    const svg={querySelector:()=>joins[0],querySelectorAll:q=>q==='g[data-object-id]'?groups:[]};
    finish(svg);
    finish(svg);
    return joins.filter(j=>j.hasAttribute(attribute));
  }
  const jointReach = (dx,dy) => {
    const [joint]=draw([[0,0,2,0],[0,0,dx,dy]],'data-kerb-joint');
    return parseFloat(joint.children[0].attrs.d.slice(1));
  };
  assert.equal(jointReach(0,2),.115);
  assert.ok(jointReach(2,2)>.18);
  const bar=[-2,0,2,0], side=[0,.001,0,2];
  const result=draw([bar,side]);
  assert.equal(result.length,1);
  assert.equal(result[0].children.length,2);
  assert.equal(draw([side,bar]).length,1);
  assert.equal(draw([bar,[0,.02,0,2]]).length,0);
  assert.equal(draw([bar,[0,0,2,.1]]).length,0);
  assert.equal(draw([bar,[0,-2,0,2]]).length,0);
  assert.equal(draw([[0,0,2,0],[0,0,-2,0],[0,0,0,1]]).length,1);
  assert.equal(draw([[0,0,2,0],[0,0,-1,2],[0,0,-1,-2]]).length,0);
  const bridge = (...lines) => draw([[-2,0,0,0],...lines],'data-kerb-bridge').length;
  assert.equal(bridge([.027,0,2,0]),1);
  assert.equal(bridge([.031,0,2,0]),0);
  assert.equal(bridge([.02,.01,2,.01]),0);
  assert.equal(bridge([.02,0,2,0],[.021,.001,2,.001]),0);
  assert.equal(bridge([.02,0,2,.5]),0);
});



test('Door profiles share a metric frame, respect the axis and render once per map load', () => {
  function element(tag, attrs = {}) {
    return {tag, attrs, children: [],
      setAttribute(k,v) { this.attrs[k]=String(v); },
      getAttribute(k) { return this.attrs[k] ?? null; },
      appendChild(n) { this.children.push(n); },
      replaceChildren(n) { this.children=[n]; },
      querySelector(q) { return q === '[data-door-symbol]' ? this.children.find(n => n.attrs[q.slice(1,-1)]) : null; }
    };
  }
  const code = source.slice(source.indexOf('function drawOpenings('), source.indexOf('const finishKerbs ='));
  const draw = vm.runInNewContext(code+'; drawOpenings', {document:{createElementNS:(_,tag)=>element(tag)}});
  for (const profile of ['plain','sliding','covered','loading']) {
    const owner=element('g', {'data-door-axis':'1 2 1 4','data-door-profile':profile,'data-door-arrow-side':'-1'});
    const svg={querySelectorAll:()=>[owner]};
    draw(svg);
    const symbol=owner.children[0];
    assert.equal(symbol.attrs.transform, 'translate(1 2) rotate(90)');
    assert.deepEqual(symbol.children.slice(0,4).map(n=>n.attrs.width), ['2','1.89','0.055','0.055']);
    assert.equal(symbol.children.filter(n=>n.tag==='path').length, {plain:0,sliding:2,covered:1,loading:1}[profile]);
    for (const {attrs} of symbol.children.filter(n=>n.tag==='rect')) {
      assert.ok(Number(attrs.x)>=0 && Number(attrs.width)>0 && +attrs.x + +attrs.width <= 2+1e-10);
    }
    if (profile==='covered') {
      const [ink,gap]=symbol.children.at(-1).attrs['stroke-dasharray'].split(' ').map(Number);
      const repeats=(1.89+gap)/(ink+gap);
      assert.ok(repeats>1 && Math.abs(repeats-Math.round(repeats))<1e-8);
    }
    draw(svg);
    assert.equal(owner.children[0],symbol);
  }
  for (const [profile, distance, stairs, expected] of [
    ['covered','1.5','flight',2.5], ['covered','1.5','',1],
    ['covered','NaN','flight',1], ['plain','1.5','flight',1]
  ]) {
    const owner=element('g', {'data-door-axis':'1 2 1 4','data-door-profile':profile,
      'data-door-projection':distance,'data-flight-ref':stairs});
    draw({querySelectorAll:()=>[owner]});
    assert.equal(owner.children[0].attrs.transform, `translate(${expected} 2) rotate(90)`);
    assert.equal(owner.getAttribute('data-door-axis'),'1 2 1 4');
  }
  const invalid=element('g', {'data-door-axis':'0 0 0 0','data-door-profile':'plain'});
  draw({querySelectorAll:()=>[invalid]});
  assert.equal(invalid.children.length,0);
});

(async () => {
  const controls = template.split('<div class="rv-controls"')[1].split('</div>')[0];
  assert.equal((controls.match(/<button /g) || []).length, 5, 'Zoom, overview, zones and quality');
  assert.ok(controls.includes('data-audit-toggle'));
  assert.match(template, /id="rv-audit"[^>]*hidden\b/);
  for (const { name, callback } of tests) { await callback(); console.log('PASS: ' + name); }
  console.log('PASS: ' + tests.length + ' map viewer acceptance groups.');
})().catch(error => { console.error(error); process.exitCode = 1; });
