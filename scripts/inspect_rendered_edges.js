// Executed only in a disposable copy of the built viewer. Use the browser's
// real path lengths, not a second implementation of the viewer's selectors.
(() => {
  const groups = [...canvas.querySelectorAll('g[data-object-id]')];
  const lines = [], ribbons = [], errors = [], openings = [];
  // Measure the frame that Chrome actually placed, including nested SVG
  // transforms. Convert back to the same metre grid used by the source audit.
  const world = canvas.getCTM().inverse();
  for (const symbol of canvas.querySelectorAll('[data-door-symbol]')) {
    const id = symbol.closest('[data-object-id]')?.dataset.objectId;
    const frame = symbol.firstElementChild;
    if (!id || frame?.localName !== 'rect' || !frame.checkVisibility({opacityProperty:true, visibilityProperty:true})) {
      errors.push([id || 'viewer','missing-door-frame']);
      continue;
    }
    const m = world.multiply(frame.getCTM());
    const project = (x,y) => {
      const p = new DOMPoint(x,y).matrixTransform(m);
      return [p.x,p.y];
    };
    const {x,y,width,height} = frame.getBBox();
    const mid = y+height/2;
    openings.push({id,profile:symbol.dataset.doorSymbol,depth:height,
      axis:[...project(x,mid),...project(x+width,mid)]});
  }
  for (const g of groups) {
    const id = g.dataset.objectId;
    const drift = g.dataset.kerbReturn ?? g.dataset.kerbProfile ?? g.dataset.kerbLead ?? g.dataset.kerbSplice;
    if (drift !== undefined && !(+drift >= 0 && +drift <= .055))
      errors.push([id,'drift']);
    for (const p of g.children) {
      if (p.hasAttribute('data-kerb-face')) {
        const size = p.getTotalLength();
        if (!(size > 0) || p.getAttribute('d') !== p.previousElementSibling?.getAttribute('d'))
          errors.push([id,'mismatched-pair']);
        const ends = [0,size].map(s => {
          const at = d => p.getPointAtLength(s ? size-d : d);
          // A 45 mm chord reads as a kink on small tangent returns.
          const a = at(0), b = at(Math.min(.008,size/3));
          return [a.x,a.y,b.x-a.x,b.y-a.y];
        });
        const original = originalEnds.get(p);
        if (!original || !ends.flat().every(Number.isFinite) ||
            ends.some(([, ,dx,dy])=>Math.hypot(dx,dy)<1e-6)) errors.push([id,'invalid-station']);
        lines.push({id,ends,original,fit:g.hasAttribute('data-kerb-splice')?'splice':
          g.hasAttribute('data-kerb-lead')?'lead':
          g.hasAttribute('data-kerb-return')?'return':
          g.hasAttribute('data-kerb-profile')?'profile':null});
      }
      // Material hints are only candidates. A filled strip is not proof
      // of a vertical barrier. Do not infer a kerb across an entrance.
      const fill = (p.getAttribute('fill')||'').replace(/\s/g,'').toLowerCase();
      if (p.localName === 'path' && !id.startsWith('facade-edge-') &&
          ['#bcb9ae','#b4b1a8','rgb(180,177,168)','rgb(169,168,159)'].includes(fill)) {
        const b = p.getBBox();
        if (Math.max(b.width,b.height) >= .4)
          ribbons.push({id,box:[b.x,b.y,b.width,b.height]});
      }
    }
  }
  // The source may have a perfectly valid strip hidden by a later paving layer.
  // Use Chromium hit testing at detail scale, retaining the real clips and stacking.
  const tactile = [];
  for (const g of groups.filter(g => g.hasAttribute('data-cycle-passage'))) {
    const id = g.dataset.objectId;
    const strips = [...g.querySelectorAll('path[fill*="warning-tile"]')];
    if (strips.length !== 2) errors.push([id, 'missing-paired-warning']);
    const style = document.createElement('style');
    style.textContent = '#rv-plan-canvas * { pointer-events: visiblePainted !important }';
    document.head.append(style);
    for (const p of strips) {
      const b = p.getBBox();
      canvas.setAttribute('viewBox', [b.x-.2,b.y-.2,b.width+.4,b.height+.4].join(' '));
      const matrix = p.getScreenCTM();
      let total = 0, visible = 0;
      for (let x = 0; x < 12; x++) for (let y = 0; y < 10; y++) {
        const q = new DOMPoint(b.x+b.width*(x+.5)/12, b.y+b.height*(y+.5)/10);
        if (!p.isPointInFill(q)) continue;
        const pt = q.matrixTransform(matrix);
        const stack = document.elementsFromPoint(pt.x, pt.y);
        const top = stack.find(el =>
          el instanceof SVGGeometryElement && canvas.contains(el) &&
          el.closest('[data-object-id]') !== g);
        if (stack.includes(p) && (!top || stack.indexOf(p) < stack.indexOf(top))) visible++;
        total++;
      }
      tactile.push({id,total,visible});
      if (total < 12 || visible < total*.95) errors.push([id, 'obscured-warning', visible, total]);
    }
    style.remove();
  }
  document.body.replaceChildren();
  const output = document.createElement('pre');
  output.id = 'edge-observations';
  output.textContent = JSON.stringify({lines,ribbons,errors,openings,tactile,groups:groups.length});
  document.body.append(output);
})();
