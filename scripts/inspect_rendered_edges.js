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
  document.body.replaceChildren();
  const output = document.createElement('pre');
  output.id = 'edge-observations';
  output.textContent = JSON.stringify({lines,ribbons,errors,openings,groups:groups.length});
  document.body.append(output);
})();
