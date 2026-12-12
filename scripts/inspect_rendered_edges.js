// Executed only in a disposable copy of the built viewer. Use the browser's
// real path lengths, not a second implementation of the viewer's selectors.
(() => {
  const groups = [...canvas.querySelectorAll('g[data-object-id]')];
  const lines = [], ribbons = [], errors = [], openings = [];
  // The decorative paths can change only within the surveyed lawn. A
  // replaced shadow without a corresponding clipped layer is a lost tree.
  const canopies = new Map();
  for (const flight of canvas.querySelectorAll('g[data-court-stairs] > rect[fill="url(#walkway-bond)"]')) {
    if (!flight.hasAttribute('data-rv-bedded') ||
        !flight.parentElement.previousElementSibling?.hasAttribute('data-rv-stair-bed'))
      errors.push([flight.closest('[data-object-id]')?.dataset.objectId, 'open-stair-bed']);
  }
  const verge = canvas.querySelector('[data-object-id="k58-centre-west-lawn"] path');
  if (canvas.querySelector('[data-object-id="k62-west-lawn"]')) {
    // At K62 the old triangular tip is a two-ended flush cycle gate.
    // The survey verge now comprises several patches further north. Check
    // both actual kerb pairs at the gate and the entire clear crossing.
    const faces = key => [...canvas.querySelectorAll(
      `[data-object-id="${key}"] > path[stroke="#bcb9ae"]`)];
    const inner = faces('k62-west-inner-edges');
    const lip = faces('9a4323fa-6c5d-4d1a-9335-e5352f3bc4c9');
    const street = faces('k62-west-edges');
    const ends = lines => lines.flatMap(p => [p.getPointAtLength(0),p.getPointAtLength(p.getTotalLength())]);
    const dist = (a,b) => Math.hypot(a.x-b.x,a.y-b.y);
    // These are two different joins at the old survey cut. Test the
    // displayed concrete, independently of the original path endpoints.
    const seam = [...canvas.querySelectorAll('[data-kerb-seam-join]')];
    for (const [x,y,band] of [[-46.96913,224.03556,false],[-40.54832,253.72980,true]]) {
      const match = seam.filter(g => {
        const [px,py]=g.getAttribute('data-kerb-joint').split(',').map(Number);
        return Math.hypot(px-x,py-y)<.003;
      });
      const g = match[0], issue = code=>errors.push(['k62-west-edges',code,x,y]);
      if (match.length!==1 || g.children.length!==2 || g.parentNode!==canvas ||
          g.hasAttribute('data-kerb-seam-band')!==band) {
        issue('missing-or-duplicate-seam');
        continue;
      }
      const [rim,face]=g.children;
      if ([rim,face].some((p,i)=>getComputedStyle(p)[band?'fill':'stroke']!==
          (i?'rgb(188, 185, 174)':'rgb(116, 115, 108)'))) issue('missing-seam-material');
      if (!band) {
        if (rim.getAttribute('d')!==face.getAttribute('d') ||
            Math.abs(parseFloat(getComputedStyle(rim).strokeWidth)-.15)>.0001 ||
            Math.abs(parseFloat(getComputedStyle(face).strokeWidth)-.134)>.0001 ||
            !face.isPointInStroke(new DOMPoint(x,y)) ||
            !face.isPointInStroke(new DOMPoint(-46.94592,223.98553))) issue('broken-seam-corner');
      } else {
        // Probe every 5 cm along the straight, measuring width at 1 mm.
        // The narrow end matches the top painted 85 mm border. A jump on
        // either side exposes the old hidden stroke as a tooth.
        let previous;
        for (let i=-1;i<=16;i++) {
          const s=.05*i, section=[];
          for (let j=-110;j<=110;j++) {
            const t=j/1000;
            if (face.isPointInFill(new DOMPoint(x+.654*s+.757*t,y-.757*s+.654*t)))
              section.push(j);
          }
          if (section.length<80 || section.length>138 ||
              (i<1 && section.length<130) || (i===16 && section.length>91) ||
              section.length!==section.at(-1)-section[0]+1 ||
              (previous && [0,-1].some(k=>Math.abs(section.at(k)-previous.at(k))>9))) {
            issue('uneven-seam-band');
            break;
          }
          previous=section;
        }
      }
    }
    const joins = [];
    for (const [edge,x,y] of [[street,-46.96,224.02],[lip,-44.85,225.45]]) {
      const terminal = ends(edge).find(p => dist(p,{x,y}) < .10);
      // A butt joint seats inside the 150 mm return.
      if (!terminal || !ends(inner).some(p => dist(p,terminal) < .075))
        errors.push(['k62-west-inner-edges','detached-cycle-return',x,y]);
      else joins.push(terminal);
    }
    const land = [...canvas.querySelectorAll('[data-object-id="k58-centre-west-lawn"] path')];
    const gate = [...canvas.querySelectorAll('[data-object-id="k62-west-flush-gates"] path')];
    if (!land.length || joins.length !== 2 || Math.abs(dist(...joins)-2.5) > .10)
      errors.push(['k62-west-flush-gates','missing-or-tapered-entrance']);
    for (let i=-10;i<=10;i++) {
      const t=i*.1;
      const pt=new DOMPoint(-45.55+.86*t,224+.49*t);
      if (!gate.some(p=>p.isPointInFill(pt)) || land.some(p=>p.isPointInFill(pt)))
        errors.push(['k62-west-flush-gates','missing-landing',i]);
    }
    for (const p of [...inner,...lip,...street]) {
      for (let i=0;i<=20;i++) {
        const t=i/20;
        for (const s of [-.9,0,.9])
          if (p.isPointInStroke(new DOMPoint(-45.93-3.47*t+.748*s,224.82+3.91*t+.664*s)))
            errors.push(['k62-west-edges','kerb-across-cycle-gate',i]);
      }
    }
  } else if (verge) {
    const tip = verge.getPointAtLength(0);
    const found = [...canvas.querySelectorAll('path[data-rv-verge-end]')].some(path =>
      [0,path.getTotalLength()].some(distance => {
        const p = path.getPointAtLength(distance);
        return Math.hypot(p.x-tip.x,p.y-tip.y) < .002;
      }));
    if (!found) errors.push(['k58-centre-west-lawn','kerb-past-verge']);
  }
  // Identical markings may be repeated above a road restoration. A clip
  // restricts visibility, but must never introduce a second paint outline.
  const sourceById = new Map(groups.map(g=>[g.dataset.objectId,g]));
  for (const layer of canvas.querySelectorAll('path[data-paint-id][data-source-object-id]')) {
    const key = layer.dataset.sourceObjectId;
    const source = sourceById.get(key)?.querySelectorAll('path[data-paint-id]');
    if (source?.length !== 1 || source[0].dataset.paintId !== layer.dataset.paintId ||
        source[0].getAttribute('d') !== layer.getAttribute('d') || !layer.hasAttribute('clip-path'))
      errors.push([key, 'paint-projection-mismatch']);
  }
  for (const patch of canvas.querySelectorAll('path[data-restoration-part="opaque-asphalt-base"]')) {
    const join = patch.parentElement.querySelector('[data-restoration-part="original-main-road-pattern"]');
    const material = node => getComputedStyle(node).fill.split(') ')[0].replace(/\)$/, '');
    if (join && material(patch) !== material(join))
      errors.push([patch.parentElement.dataset.objectId, 'asphalt-overlay-colour']);
  }
  for (const layer of canvas.querySelectorAll('g[data-rv-canopy]')) {
    const lawn = layer.previousElementSibling;
    const owner = lawn?.closest('[data-object-id]')?.dataset.objectId;
    const clipId = layer.getAttribute('clip-path')?.match(/^url\(#([^)]+)\)$/)?.[1];
    const border = clipId && document.getElementById(clipId)?.firstElementChild;
    if (!lawn?.hasAttribute('data-rv-turf') || !border ||
        border.getAttribute('d') !== lawn.getAttribute('d') ||
        border.getAttribute('clip-rule') !== (lawn.getAttribute('fill-rule') || 'nonzero')) {
      errors.push([owner, 'canopy-clip']);
    }
    const crowns = layer.querySelectorAll('[data-rv-crown]');
    for (const crown of crowns) {
      // A detached infill is replaceable only when separate lawn cuts
      // actually render the same full survey silhouette, each with its own clip.
      const key = crown.dataset.rvCrown;
      if (!canopies.has(key)) canopies.set(key,new Map());
      const shape = crown.getAttribute('d');
      const layers = canopies.get(key);
      if (layers.has(owner) || [...layers.values()].some(d => d !== shape))
        errors.push([owner,'canopy-source-conflict']);
      if (owner && border && getComputedStyle(crown).display !== 'none') layers.set(owner,shape);
    }
    if (crowns.length !== layer.querySelectorAll('[data-rv-shadow]').length ||
        [...crowns].some(path => !path.getAttribute('d').includes('Q') || !path.getTotalLength())) {
      errors.push([owner, 'canopy-shape']);
    }
  }
  // Every registered crown needs a real draw call and two live clips:
  // the lawn above and the same smoothed canopy silhouette as its base.
  const projected = new Set();
  for (const stand of canvas.querySelectorAll('#rv-registered-canopies > g[data-stand]')) {
    const key = stand.dataset.stand;
    const uses = [...canvas.querySelectorAll('use[data-rv-stand]')].filter(u => u.dataset.rvStand === key);
    const layers = new Set();
    if (!uses.length || !canopies.has(key)) errors.push([stand.id,'stand-missing']);
    for (const use of uses) {
      const layer = use.parentElement;
      const crown = [...layer.children].find(n => n.dataset.rvCrown === key);
      const clipId = use.getAttribute('clip-path')?.match(/^url\(#([^)]+)\)$/)?.[1];
      const cut = clipId && document.getElementById(clipId)?.firstElementChild;
      const bounds = use.getBBox();
      if (!layer.hasAttribute('data-rv-canopy') || layers.has(layer) ||
          use.getAttribute('href') !== '#'+stand.id || !crown || !cut ||
          cut.getAttribute('d') !== crown.getAttribute('d') ||
          cut.getAttribute('clip-rule') !== (crown.getAttribute('fill-rule') || 'nonzero') ||
          getComputedStyle(use).display === 'none' || !bounds.width || !bounds.height)
        errors.push([stand.id,'stand-projection']);
      layers.add(layer);
    }
    for (const tree of stand.querySelectorAll('g')) {
      const id = tree.dataset.treeKey;
      if (!id || projected.has(id) || !tree.dataset.treeProfile)
        errors.push([stand.id,'stand-duplicate-or-unknown-tree']);
      projected.add(id);
    }
  }
  for (const group of groups.filter(g => g.querySelector('[data-rv-replaced-shade]'))) {
    const owner = group.dataset.sourceReceiver;
    const replaced = [...group.querySelectorAll('[data-rv-replaced-shade]')];
    const keys = new Set(replaced.map(n=>n.dataset.sourceCanopyPath));
    for (const key of keys) {
      const layers = canopies.get(key);
      const joined = !owner && group.dataset.newPlantings === '0' && keys.size === 1
        && group.dataset.physicalFootprintChange === 'none' && layers?.size >= 2;
      if (!joined && !layers?.has(owner)) errors.push([group.dataset.objectId,'canopy-missing']);
      if (joined) {
        // Each split crown needs exactly one matching texture in the same
        // clipped layer. Painting a copy over a later walk leaks leaves.
        const outline = layers.get(layers.keys().next().value);
        const leaves = [...canvas.querySelectorAll('[data-rv-leaves]')]
          .filter(node => node.getAttribute('d') === outline);
        const parents = new Set(leaves.map(node => node.parentElement));
        if (leaves.length !== layers.size || parents.size !== layers.size ||
            [...parents].some(layer => !layer.hasAttribute('data-rv-canopy') ||
              ![...layer.children].some(node => node.dataset.rvCrown === key)))
          errors.push([group.dataset.objectId,'canopy-leaves-outside-layer']);
      }
    }
  }
  // Measure the frame that Chrome actually placed, including nested SVG
  // transforms. Convert back to the same metre grid used by the source audit.
  const world = canvas.getCTM().inverse();
  for (const symbol of canvas.querySelectorAll('[data-door-symbol]')) {
    const owner = symbol.closest('[data-object-id]');
    const id = owner?.dataset.objectId;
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
      threshold_level:owner.dataset.thresholdLevel,
      axis:[...project(x,mid),...project(x+width,mid)]});
  }
  for (const g of groups) {
    const id = g.dataset.objectId;
    const drift = g.dataset.kerbReturn ?? g.dataset.kerbProfile ?? g.dataset.kerbLead ?? g.dataset.kerbSplice;
    if (drift !== undefined && !(+drift >= 0 && +drift <= .055))
      errors.push([id,'drift']);
    for (const p of g.children) {
      if (p.hasAttribute('data-kerb-face')) {
        if ((p.getTotalLength() < .75 || g.dataset.kind === 'surface-restoration') &&
            getComputedStyle(p).strokeDasharray !== 'none') errors.push([id,'notched-kerb-joint']);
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
