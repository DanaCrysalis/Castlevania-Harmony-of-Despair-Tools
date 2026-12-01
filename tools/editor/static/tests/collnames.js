// Collision type names: every slope named by its shape (as read off the shipped stages), and renaming a type in the
// collision list (double-click; kept in this browser), and the folded slope groups. Run on a freshly loaded editor page:
//   await (await fetch('/static/tests/collnames.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// It puts back any names the player had given, and which groups were open.
(() => {
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const saved = localStorage.getItem('hod-coll-names'), savedOpen = localStorage.getItem('hod-coll-open'), openWas = new Set(collOpen);
  try {
    // shapes: what the stages show (wall beside the high end, 0x8_ the top half, 0xC_ the top quarter)
    const sh = (c) => { const s = slopeShape(c); return s && [s.n, s.col, s.rise, s.ceil, s.water, s.yl, s.yr].join(','); };
    ok('0x41 falls to the right over 1 cell (◣)', sh(0x41) === '1,0,false,false,false,0,16' && slopeName(0x41) === 'Floor ◣ 45°', sh(0x41));
    ok('0x45 rises to the right (◢)', sh(0x45) === '1,0,true,false,false,16,0' && /◢/.test(slopeName(0x45)));
    ok('0x43 / 0x47 are ceilings ◥ / ◤', /^Ceiling ◥/.test(slopeName(0x43)) && /^Ceiling ◤/.test(slopeName(0x47)));
    ok('0x81 then 0xA1: falling, left then right cell', sh(0x81) === '2,0,false,false,false,0,8' && sh(0xA1) === '2,1,false,false,false,8,16');
    ok('0xA5 then 0x85: rising, left then right cell', sh(0xA5) === '2,0,true,false,false,16,8' && sh(0x85) === '2,1,true,false,false,8,0');
    ok('0xC1 0xD1 0xE1 0xF1: a 4-cell slope, left to right', [0xC1, 0xD1, 0xE1, 0xF1].map((c) => slopeShape(c).col).join() === '0,1,2,3' && sh(0xD1) === '4,1,false,false,false,4,8');
    ok('0x49: a water slope', slopeShape(0x49).water && /water/.test(slopeName(0x49)));
    ok('not slopes: solid, water, platforms, codes no stage uses', [0x00, 0x03, 0x08, 0x21, 0x25, 0x31, 0x35, 0x51, 0x61, 0x71, 0x91, 0xB1].every((c) => !slopeShape(c)));
    ok('every slope in the list has a name with its shape and no hex number', COLLISION.filter((e) => SLOPE[e[0]]).every((e) => /[◣◢◥◤]/.test(e[1]) && !/0x/.test(e[1])));
    ok('the help says the order left to right', /0xA5, 0x85/.test(slopeHelp(0x85)) && /0xC1, 0xD1, 0xE1, 0xF1/.test(slopeHelp(0xE1)));
    ok('Shift+1–9 types are unchanged', COLLISION.slice(0, 9).map((e) => e[0]).join() === [0, 3, 4, 8, 1, 0x21, 0x25, 0x31, 0x35].join());
    ok('floor slopes are floor (also over 4 cells and in water), ceiling slopes are not',
       [0x41, 0x45, 0x81, 0xA5, 0xC1, 0xF5, 0x49, 0xA9].every((c) => STANDABLE(c) && reachFloor(c)) &&
       [0x43, 0x47, 0x83, 0xA7, 0xC3, 0xF7, 0x4B].every((c) => !STANDABLE(c) && !reachFloor(c)) && STANDABLE(0x03) && !STANDABLE(0x08) && [0x01, 0x21, 0x25, 0x31, 0x35].every(STANDABLE) && isFloorColl(0x01));
    ok('tile physics name the slopes the same way', TILE_PHYSICS.find((e) => e[0] === 0x41)[1] === slopeName(0x41) && TILE_PHYSICS.some((e) => e[0] === 0xA3));

    // rename in the list
    localStorage.removeItem('hod-coll-names'); collNames = {}; renderCollisionList(); renderPhysicsPalette();
    const li = () => document.querySelector('#coll-list li[data-v="161"]');   // 0xA1
    const row0 = li(), rows0 = document.querySelectorAll('#coll-list li').length;
    li().dispatchEvent(new MouseEvent('dblclick', { bubbles: true }));
    let inp = document.querySelector('#coll-list .coll-rename');
    ok('double-click opens a name box with the current name', inp && inp.value === slopeName(0xA1), inp && inp.value);
    inp.value = 'ramp bottom';
    inp.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
    ok('Enter renames it in the list', li().querySelector('.nm').textContent === 'ramp bottom');
    ok('… without rebuilding the list (a click on another row still lands)', li() === row0 && document.querySelectorAll('#coll-list li').length === rows0);
    ok('... keeps it in this browser', JSON.parse(localStorage.getItem('hod-coll-names'))[0xA1] === 'ramp bottom');
    ok('... and tile physics use it', [...$('t-physics').children].some((b) => b.textContent === 'ramp bottom') &&
       [...$('t-default').options].some((o) => o.value === '161' && o.textContent === 'ramp bottom'));
    ok('the tooltip still gives the built-in name', /Built-in name: Floor ◣ 2 cells · right/.test(li().title));
    li().dispatchEvent(new MouseEvent('dblclick', { bubbles: true }));
    inp = document.querySelector('#coll-list .coll-rename'); inp.value = 'nope';
    inp.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    ok('Esc cancels', li().querySelector('.nm').textContent === 'ramp bottom');
    // unchanged: nothing stored or said; another tab's names are kept
    status('marker');
    li().dispatchEvent(new MouseEvent('dblclick', { bubbles: true }));
    document.querySelector('#coll-list .coll-rename').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
    ok('Enter on an unchanged name does nothing', $('status').textContent === 'marker' && li().querySelector('.nm').textContent === 'ramp bottom');
    localStorage.setItem('hod-coll-names', JSON.stringify(Object.assign(JSON.parse(localStorage.getItem('hod-coll-names')), { 4: 'spikes (other tab)' })));
    li().dispatchEvent(new MouseEvent('dblclick', { bubbles: true }));
    const ai = document.querySelector('#coll-list .coll-rename'); ai.value = 'ramp low';
    ai.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
    const st = JSON.parse(localStorage.getItem('hod-coll-names'));
    ok('renames merge with what is stored (another tab)', st[4] === 'spikes (other tab)' && st[0xA1] === 'ramp low' &&
       document.querySelector('#coll-list li[data-v="4"] .nm').textContent === 'spikes (other tab)', st);
    delete st[4]; st[0xA1] = 'ramp bottom'; localStorage.setItem('hod-coll-names', JSON.stringify(st)); collNames = st; renderCollisionNames();
    li().dispatchEvent(new MouseEvent('dblclick', { bubbles: true }));
    inp = document.querySelector('#coll-list .coll-rename'); inp.value = '  ';
    inp.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
    ok('an empty name brings back the built-in one', li().querySelector('.nm').textContent === slopeName(0xA1) && !(0xA1 in JSON.parse(localStorage.getItem('hod-coll-names'))));
    li().querySelector('.nm').click();
    ok('a click picks the type', S.collValue === 0xA1 && document.querySelector('#coll-list li.active').dataset.v === '161');
    {   // (five built-in groups, and since K6 one "Shapes: <mod>" heading per installed shape mod; Extended collision's blocks are in those)
      const grps = [...document.querySelectorAll('#coll-list li.grp')], builtin = new Set(COLLISION.map((e) => e[3]).filter((g) => g && g !== EXT_GROUP));
      ok('group headings are not types', builtin.size === 5 && grps.length === builtin.size + shapesSync().length && grps.every((g) => !g.dataset.v && !g.dataset.shape),
         [grps.length, builtin.size, shapesSync().length]);
    }

    // folded groups: the 4-cell and water slopes start folded; a click on the heading shows them
    localStorage.removeItem('hod-coll-open'); collOpen = new Set(); S.collValue = 0x03; renderCollisionList();
    const ul = $('coll-list'), heads = () => [...ul.querySelectorAll('li.grp.fold')];
    const shown = (v) => { const r = ul.querySelector(`li[data-v="${v}"]`); return !!r && getComputedStyle(r).display !== 'none'; };
    ok('three groups fold: over 4 cells, with water, not used by the stages', heads().length === 3 && /4 cells/.test(heads()[0].textContent) && /water/.test(heads()[1].textContent) && /tried in game/.test(heads()[2].textContent));
    ok('… and start folded (their 45 types hidden, the others shown)', !shown(0xC1) && !shown(0x49) && !shown(0x8F) && !shown(0x23) && !shown(0xC9) && shown(0x03) && shown(0x41) && shown(0xA1) &&
       ul.querySelectorAll('li.folded').length === 45 && heads().every((h) => h.getAttribute('aria-expanded') === 'false'));
    ok('the heading says how many it holds', heads()[0].querySelector('.cnt').textContent === '16' && heads()[1].querySelector('.cnt').textContent === '20' && heads()[2].querySelector('.cnt').textContent === '9');
    ok('the first nine types (Shift+1-9) keep their order', COLLISION.slice(0, 9).map((e) => e[0]).join() === [0x00, 0x03, 0x04, 0x08, 0x01, 0x21, 0x25, 0x31, 0x35].join());
    ok('platforms and ledges are named by what they do', /jump through, top half/.test(collName(0x21)) && /jump through, bottom half/.test(collName(0x31)) && /Ledge 0x25/.test(collName(0x25)) && /Ledge 0x35/.test(collName(0x35)));
    const bx = (v) => JSON.stringify(collBox(v));
    ok('half cells: 0x21/0x23 top half, 0x31/0x33 bottom half; water ones over water; a water ledge a strip on top',
       bx(0x21) === '{"x0":0,"x1":16,"y0":0,"y1":8,"water":false,"part":true}' && bx(0x33) === '{"x0":0,"x1":16,"y0":8,"y1":16,"water":false,"part":true}' &&
       bx(0x29) === '{"x0":0,"x1":16,"y0":0,"y1":8,"water":true,"part":true}' && bx(0x3B) === '{"x0":0,"x1":16,"y0":8,"y1":16,"water":true,"part":true}' &&
       bx(0x09) === '{"x0":0,"x1":16,"y0":0,"y1":4,"water":true,"part":true}', [0x21, 0x33, 0x29, 0x3B, 0x09].map(bx).join(' '));
    ok('… full cells and slopes are drawn as before', [0x00, 0x03, 0x04, 0x08, 0x01, 0x25, 0x35, 0x05, 0x07, 0x41, 0xC9, 0x0B, 0x20, 0x30].every((v) => collBox(v) === null));
    ok('… water with no floor or ceiling bit is plain water (0x0C, 0x28)', [0x0C, 0x28].every((v) => collBox(v) && !collBox(v).part && collBox(v).water));
    {   // the reach preview: a start standing on a bottom-half floor (feet snapped 8 px down) stands on it
      const was = S.project;
      const W = 6, Hh = 12, hit = new Uint16Array(W * Hh);
      const at = (v) => {
        hit.fill(0); hit[8 * W + 2] = v;
        S.project = { width: W, height: Hh, hit, normal: { players: [] }, hard: { players: [] } };
        S.project[S.mode].players = [[(2 * CELL + 4) << 1, floorTopAt(2 * CELL + 4, 0) + 1]];
        return [...computeReach().air].filter(Boolean).length;
      };
      try {
        const n = [0x33, 0x31, 0x3B, 0x39, 0x23, 0x03].map(at);
        ok('Reach: a start on a bottom half block or bottom-half platform is not dropped', n.every((k) => k > 0) && n[0] === n[5] && n[1] === n[5], n.join());
      } finally { S.project = was; }
    }
    {   // the reach preview: players walk through a wall of top half blocks (as in game), not one of bottom halves,
        // and a top half block overhead stops a jump's head
      const was = S.project;
      const W = 10, Hh = 12, hit = new Uint16Array(W * Hh);
      const reachWas = Object.assign({}, REACH);   // (the steps assume the Reach panel's defaults)
      Object.assign(REACH, { height: 3, jump: 4, gap: 5, double: false });
      const run = (fill, sx = 1, feet = 10 * CELL) => {   // (the start: cell x sx, feet at y feet)
        hit.fill(0); for (let x = 0; x < W; x++) hit[10 * W + x] = 0x03;
        fill();
        S.project = { width: W, height: Hh, hit, normal: { players: [] }, hard: { players: [] } };
        S.project[S.mode].players = [[(sx * CELL + 4) << 1, feet]];
        return computeReach();
      };
      try {
        const wall = (v) => run(() => { for (let y = 3; y <= 9; y++) hit[y * W + 5] = v; }).seen[9 * W + 8];
        ok('Reach: you walk through a wall of top half blocks (0x23, 0x2B), not one of bottom halves (0x33) or solid',
           wall(0x23) && wall(0x2B) && !wall(0x33) && !wall(0x03), [0x23, 0x2B, 0x33, 0x03].map(wall).join());
        // (a whole row: from the side you'd go into one, as in game)
        const head = (v) => run(() => { if (v) for (let x = 0; x < W; x++) hit[4 * W + x] = v; }).air[4 * W + 1];
        ok('… and a row of top half blocks overhead stops a jump like a ceiling', !head(0x23) && !head(0x2B) && head(0), [0x23, 0x2B, 0].map(head).join());
        const lowRow = run(() => { for (let x = 0; x < W; x++) hit[7 * W + x] = 0x23; }).seen[6 * W + 3];
        ok('… also a row already at head height (no jumping up through it)', !lowRow, lowRow);
        // (no jumping in these. A slope line: 0x45 at x 3 on the ground, then its next piece at x 4 one row up, on a solid
        // cell; a row at the stepped-up head height stops the step up, as it stops a jump)
        REACH.jump = 0;
        const line45 = () => { hit[9 * W + 3] = 0x45; hit[9 * W + 4] = 0x03; hit[8 * W + 4] = 0x45; };
        const step = (v) => !!run(() => { line45(); if (v) for (let x = 0; x < W; x++) hit[6 * W + x] = v; }).seen[8 * W + 4];
        ok('… and stepping up a slope under one', !step(0x23) && !step(0x03) && step(0), [0x23, 0x03, 0].map(step).join());
        const stepLow = !!run(() => { line45(); for (let x = 0; x < W; x++) hit[7 * W + x] = 0x23; }).seen[8 * W + 4];
        ok('… also with the row already at head height', !stepLow, stepLow);
        // (… also with jumping on: the jump can't rise there, and its drift at your own row doesn't climb it either)
        REACH.jump = 4;
        const stepLowJ = !!run(() => { line45(); for (let x = 0; x < W; x++) hit[7 * W + x] = 0x23; }).seen[8 * W + 4];
        // (… and the same line drawn without fill, where no solid under the next piece stops the drift)
        const stepLowJ2 = !!run(() => { hit[9 * W + 3] = 0x45; hit[8 * W + 4] = 0x45; for (let x = 0; x < W; x++) hit[7 * W + x] = 0x23; }).seen[7 * W + 4];
        REACH.jump = 0;
        ok('… also with jumping on (jump 4)', !stepLowJ, stepLowJ);
        ok('… also with jumping on, for a line drawn without fill', !stepLowJ2, stepLowJ2);
        // (a walk goes one cell up only where the floor goes on: up a slope line over 1 or 2 cells, off the top of a slope
        // onto a block level with it; a block one cell up from flat floor is a wall, whatever is on top of it)
        const line2 = !!run(() => { hit[9 * W + 2] = 0xA5; hit[9 * W + 3] = 0x85; hit[9 * W + 4] = 0x03; hit[8 * W + 4] = 0xA5; }).seen[8 * W + 4];
        const onto = (v) => !!run(() => { hit[9 * W + 4] = 0x03; hit[8 * W + 4] = v; }).seen[8 * W + 4];
        const got = [0x45, 0xA5, 0xF5, 0, 0x23, 0x21, 0x41].map(onto);
        ok('Reach: walking goes up a 2-cell slope line too, but not from flat floor onto a block, whatever its top (slope, top half, platform)',
           line2 && got.every((g) => !g), [line2].concat(got).join());
        const off = (v) => !!run(() => { hit[9 * W + 3] = v; hit[9 * W + 4] = 0x03; }).seen[8 * W + 4];
        ok('… and off the top of a slope (0x45) onto a block level with it, not off a slope ending halfway (0xA5)', off(0x45) && !off(0xA5), [off(0x45), off(0xA5)].join());
        // (… a slope ending halfway (0xA5) goes on level onto a bottom half block (its top is 8 px down); off the top of
        // 0x45, a slope piece one row up on a solid cell that starts higher than its top (0x41, 0x85) is a wall)
        const half = !!run(() => { hit[9 * W + 3] = 0xA5; hit[9 * W + 4] = 0x33; }).seen[8 * W + 4];
        const higher = (v) => !!run(() => { hit[9 * W + 3] = 0x45; hit[9 * W + 4] = 0x03; hit[8 * W + 4] = v; }).seen[8 * W + 4];
        ok('… off a slope ending halfway onto a bottom half block level with it, not up onto a piece starting higher (0x41, 0x85)',
           half && !higher(0x41) && !higher(0x85), [half, higher(0x41), higher(0x85)].join());
        // (a ramp with nothing under it, starting at the edge of the ground: you stand on top of its pieces and walk up;
        // a block one cell above its top is still a wall, full or half)
        const ramp = run(() => { for (let x = 4; x < W; x++) hit[10 * W + x] = 0; hit[9 * W + 4] = 0x45; hit[8 * W + 5] = 0x45; hit[7 * W + 6] = 0x45; });
        ok('… and up a ramp with nothing under it, from the edge of the ground', !!(ramp.seen[8 * W + 4] && ramp.seen[7 * W + 5] && ramp.seen[6 * W + 6]),
           [ramp.seen[8 * W + 4], ramp.seen[7 * W + 5], ramp.seen[6 * W + 6]].join());
        const wallTop = (v) => !!run(() => { for (let x = 4; x < W; x++) hit[10 * W + x] = 0; hit[9 * W + 4] = 0x45; hit[8 * W + 5] = 0x45;
          for (let y = 7; y <= 10; y++) hit[y * W + 6] = 0x03; hit[7 * W + 6] = v; }).seen[6 * W + 6];
        ok('… but not from its top onto a block one cell higher (0x03, 0x33)', !wallTop(0x03) && !wallTop(0x33), [wallTop(0x03), wallTop(0x33)].join());
        // (a start on a bottom half block (0x33, 0x31) in a floor of full blocks: the blocks beside are 8 px higher, walls;
        // from a platform level with them (0x21) you walk on)
        const sunk = (v) => { const r = run(() => { hit[10 * W + 1] = v; }); return !!(r.seen[9 * W + 0] || r.seen[9 * W + 2]); };   // (jump distance 5: with height 0 no jump drifts over)
        // (from flat floor into a slope on the ground: up its low side (0x45) you walk on, into its high side (0x41, a
        // 16 px face) not, the same rule as off a slope's top)
        const side = (v) => !!run(() => { hit[9 * W + 3] = v; }).seen[9 * W + 3];
        ok('… and into a slope on the ground from its low side, not its high side', side(0x45) && !side(0x41), [side(0x45), side(0x41)].join());
        // (… but from a bottom-half platform onto a platform or ledge beside it, no wall bit there, you walk on)
        const ontoLedge = (v) => { const r = run(() => { hit[10 * W + 1] = 0x31; hit[10 * W + 2] = v; }); return !!r.seen[9 * W + 2]; };
        ok('… and not from a bottom half block onto the full blocks beside it (8 px higher), but from a platform level with them, or onto a platform or ledge',
           !sunk(0x33) && !sunk(0x31) && sunk(0x21) && ontoLedge(0x21) && ontoLedge(0x01), [sunk(0x33), sunk(0x31), sunk(0x21), ontoLedge(0x21), ontoLedge(0x01)].join());
        // (a hill drawn without fill on the ground: its top pieces have nothing under them; you walk up onto them and over,
        // not under them into the far side's high side)
        const hill = run(() => { hit[9 * W + 3] = 0x45; hit[8 * W + 4] = 0x45; hit[8 * W + 5] = 0x41; hit[9 * W + 6] = 0x41; });
        ok('… and over a hill drawn without fill (on top of its pieces, and down the far side)', !!(hill.seen[7 * W + 4] && hill.seen[9 * W + 7]),
           [hill.seen[7 * W + 4], hill.seen[9 * W + 7]].join());
        // (… a block over the first piece, above the head of a player walking up, doesn't stop them: no fill under the line)
        const lowRoof = run(() => { hit[9 * W + 3] = 0x45; hit[8 * W + 4] = 0x45; hit[7 * W + 5] = 0x45; hit[5 * W + 3] = 0x03; });
        ok('… and up a line without fill under a block over its first piece, above the head', !!lowRoof.seen[6 * W + 5], lowRoof.seen[6 * W + 5]);
        // (… but not onto a second floor slope right on top of that piece, whose high side faces you)
        const stacked = run(() => { hit[9 * W + 3] = 0x45; hit[8 * W + 4] = 0x45; hit[9 * W + 4] = 0x03; hit[7 * W + 5] = 0x45; hit[6 * W + 5] = 0x41; });
        ok('… and not onto a floor slope stacked on the next piece (its high side faces you)', !stacked.seen[6 * W + 5], stacked.seen[6 * W + 5]);
        // (… also with such a block over a later piece: standing on top of a piece, the head doesn't rise in the column left)
        const lowRoof2 = run(() => { hit[9 * W + 3] = 0x45; hit[8 * W + 4] = 0x45; hit[7 * W + 5] = 0x45; hit[4 * W + 4] = 0x03; });
        ok('… and under a block over a later piece, at the head\'s height', !!lowRoof2.seen[6 * W + 5], lowRoof2.seen[6 * W + 5]);
        // (… and the same with a top half block there instead of a solid one)
        const lowRoof3 = run(() => { hit[9 * W + 3] = 0x45; hit[8 * W + 4] = 0x45; hit[7 * W + 5] = 0x45; hit[4 * W + 4] = 0x23; });
        ok('… and under a top half block over a later piece, at the head\'s height', !!lowRoof3.seen[6 * W + 5], lowRoof3.seen[6 * W + 5]);
        // (… and back down such a line under a block at the head's height: from a floor level with its top at x 6-9)
        const downRoof = run(() => { hit[9 * W + 3] = 0x45; hit[8 * W + 4] = 0x45; hit[7 * W + 5] = 0x45; hit[4 * W + 4] = 0x03;
          for (let x = 6; x < W; x++) hit[7 * W + x] = 0x03; }, 8, 7 * CELL);
        ok('… and back down it under a block over a later piece, at the head\'s height', !!downRoof.seen[9 * W + 1], downRoof.seen[9 * W + 1]);
        // (… but not down through a wall: a filled line falling to the right under a block lower than a player at the edge
        // between its pieces; walking up the same way is refused too)
        const downWall = run(() => { for (let x = 0; x <= 2; x++) hit[8 * W + x] = 0x03; hit[8 * W + 3] = 0x41; hit[9 * W + 3] = 0x03;
          hit[9 * W + 4] = 0x41; hit[6 * W + 4] = 0x03; }, 1, 8 * CELL);
        ok('… and not down a line through a block lower than the player at the edge between its pieces', !downWall.seen[9 * W + 6], downWall.seen[9 * W + 6]);
        // (… nor through a block at head height where the floor is partway down a cell: a filled 4-cell line, a block over
        // its second piece, which a 3-cell body at that edge overlaps)
        const partWall = run(() => { for (let x = 0; x <= 3; x++) hit[9 * W + x] = 0x03; [0xC1, 0xD1, 0xE1, 0xF1].forEach((c, k) => { hit[9 * W + 4 + k] = c; });
          hit[6 * W + 5] = 0x03; }, 1, 9 * CELL);
        ok('… and not through a block at head height where the floor is partway down a cell (a 4-cell line)', !partWall.seen[9 * W + 8], partWall.seen[9 * W + 8]);
        // (… nor down through a floor slope stacked on the next piece: its high side is a wall)
        const stackDown = run(() => { for (let x = 0; x <= 3; x++) hit[9 * W + x] = 0x03; hit[9 * W + 4] = 0x41; hit[8 * W + 4] = 0x41; }, 1, 9 * CELL);
        ok('… and not down under a floor slope stacked on the next piece', !stackDown.seen[9 * W + 4], stackDown.seen[9 * W + 4]);
        // (… and off the low end of a line without fill into a pit, under a ceiling at the head's height there)
        const offEnd = (roof) => !!run(() => { for (let x = 0; x < W; x++) hit[10 * W + x] = 0; for (let x = 0; x <= 3; x++) hit[6 * W + x] = 0x03;
          hit[6 * W + 4] = 0x41; hit[7 * W + 5] = 0x41; for (let x = 6; x < W; x++) hit[11 * W + x] = 0x03; if (roof) for (let x = 6; x < W; x++) hit[4 * W + x] = 0x03; }, 1, 6 * CELL).seen[10 * W + 8];
        ok('… and off the low end of a line without fill, under a ceiling at the head\'s height there', offEnd(false) && offEnd(true), [offEnd(false), offEnd(true)].join());
        // (… and not off a ledge through an unfilled slope piece beside you whose high side is above your feet: a wall)
        const faceL = run(() => { hit[9 * W + 6] = 0xA5; for (let x = 0; x <= 6; x++) { hit[10 * W + x] = 0; hit[11 * W + x] = 0x03; } }, 8, 10 * CELL);
        ok('… and not off a ledge through an unfilled slope piece whose high side faces you above your feet (to the ground below it)',
           !faceL.seen[10 * W + 6], faceL.seen[10 * W + 6]);
        // (… nor down through an unfilled ramp whose step up a block at head height refuses: you stop at its foot)
        const rampRoof = (v) => !!run(() => { for (let x = 5; x < W; x++) hit[10 * W + x] = 0; hit[9 * W + 5] = 0x45;
          for (let x = 6; x < W; x++) for (let y = 9; y < Hh; y++) hit[y * W + x] = 0x03; hit[11 * W + 5] = 0x03; if (v) hit[6 * W + 5] = v; }).seen[10 * W + 5];
        ok('… and not through an unfilled ramp whose step up a block at head height refuses', !rampRoof(0) && !rampRoof(0x03) && !rampRoof(0x23),
           [rampRoof(0), rampRoof(0x03), rampRoof(0x23)].join());
        // (… and a jump's sideways drift into an unfilled ramp lands on it, not through it into the space under it)
        REACH.jump = 1;
        const rampJump = !!run(() => { for (let x = 5; x < W; x++) hit[10 * W + x] = 0; hit[9 * W + 5] = 0x45;
          for (let x = 6; x < W; x++) for (let y = 9; y < Hh; y++) hit[y * W + x] = 0x03; hit[11 * W + 5] = 0x03; for (let x = 0; x < W; x++) hit[5 * W + x] = 0x03; }).seen[10 * W + 5];
        // (… nor on top of it with a top half block at the head's height there, as for the step up)
        const rampJumpHalf = run(() => { for (let x = 5; x < W; x++) hit[10 * W + x] = 0; hit[9 * W + 5] = 0x45;
          for (let x = 6; x < W; x++) for (let y = 9; y < Hh; y++) hit[y * W + x] = 0x03; hit[11 * W + 5] = 0x03; hit[6 * W + 5] = 0x23; });
        // (… nor onto floor slopes stacked on a column, above the jump: 0x41 on 0x45 on solid, jump 4)
        REACH.jump = 4;
        const stackJump = run(() => { for (let y = 6; y <= 9; y++) hit[y * W + 3] = 0x03; hit[5 * W + 3] = 0x45; hit[4 * W + 3] = 0x41;
          for (let y = 2; y <= 9; y++) hit[y * W + 4] = 0x03; });
        REACH.jump = 1;
        // (… and a jump from inside a 4-cell slope can't slip past a block at head height that stops the walk: the body
        // is measured from the real floor, 8 px up at the piece's edge, under a ceiling so no jump goes over it)
        const slip = (j) => { const j0 = REACH.jump; REACH.jump = j; try { return !!run(() => { hit[9 * W + 4] = 0xF5; hit[9 * W + 5] = 0xE5;
          hit[6 * W + 6] = 0x03; for (let x = 0; x < W; x++) hit[5 * W + x] = 0x03; }).seen[9 * W + 7]; } finally { REACH.jump = j0; } };
        // (… nor drift from a slope's high edge through the next piece one row up with nothing under it, into the pocket
        // under it: ground x 0-3 with 0x45 at (3,9), 0x45 at (4,8) unfilled, pocket floor (4,11), column 5 solid)
        const pocket = (j) => { const j0 = REACH.jump; REACH.jump = j; try { return !!run(() => { hit[9 * W + 3] = 0x45; hit[8 * W + 4] = 0x45; hit[10 * W + 4] = 0;
          hit[11 * W + 4] = 0x03; for (let y = 8; y < Hh; y++) hit[y * W + 5] = 0x03; }).seen[10 * W + 4]; } finally { REACH.jump = j0; } };
        // (… nor by a floating piece's high side, onto a top above what the jump reaches: 0x41 at row 8, jump 1)
        // (a wall right of it, so its low side can't be reached from there)
        const highSide = !!run(() => { hit[8 * W + 3] = 0x41; for (let y = 3; y <= 9; y++) hit[y * W + 4] = 0x03; }).seen[7 * W + 3];
        REACH.jump = 0;
        ok('… and a jump drifting into an unfilled ramp lands on it, not under it', !rampJump, rampJump);
        ok('… and not onto a floating piece by its high side, above the jump', !highSide, highSide);
        ok('… and a jump can\'t slip past a block at head height over a 4-cell slope that stops the walk', !slip(0) && !slip(1) && !slip(4), [slip(0), slip(1), slip(4)].join());
        ok('… and a jump from a slope\'s high edge doesn\'t drift through the next piece into the pocket under it', !pocket(0) && !pocket(1) && !pocket(4), [pocket(0), pocket(1), pocket(4)].join());
        // (… nor a walk, when a block over the next piece refuses the step onto it)
        const pocketRoof = (v) => !!run(() => { hit[9 * W + 3] = 0x45; hit[8 * W + 4] = 0x45; hit[10 * W + 4] = 0;
          hit[11 * W + 4] = 0x03; for (let y = 8; y < Hh; y++) hit[y * W + 5] = 0x03; hit[5 * W + 4] = v; }).seen[10 * W + 4];
        ok('… nor a walk into that pocket when a block over the next piece refuses the step onto it', !pocketRoof(0x03) && !pocketRoof(0x23),
           [pocketRoof(0x03), pocketRoof(0x23)].join());
        // (a floating piece at head height over a pit's edge, its solid part above your head where you pass: you walk off
        // into the pit under it, jump 0 and 4)
        const pitUnder = (j) => { const j0 = REACH.jump; REACH.jump = j; try { return !!run(() => { for (let x = 5; x < W; x++) hit[10 * W + x] = 0;
          for (let x = 5; x < W; x++) hit[11 * W + x] = 0x03; hit[7 * W + 5] = 0x45; }).seen[10 * W + 7]; } finally { REACH.jump = j0; } };
        ok('… and off a pit\'s edge under a floating piece at head height', pitUnder(0) && pitUnder(4), [pitUnder(0), pitUnder(4)].join());
        // (a floating unfilled ramp at body height is a wall both ways: from its low side and from its high side)
        const underRamp = (from) => !!run(() => { hit[8 * W + 4] = 0x45; hit[7 * W + 5] = 0x45; hit[6 * W + 6] = 0x45; hit[5 * W + 7] = 0x45; }, from, 10 * CELL)
          .seen[9 * W + (from === 1 ? 9 : 1)];
        ok('… and a floating ramp at body height is a wall both ways', !underRamp(1) && !underRamp(9), [underRamp(1), underRamp(9)].join());
        // (a jump from a slope's high point doesn't rise through a top half block ceiling: 0x45 filled at (3,9), 0x23 at
        // (3,4), a floating 0x45 at (4,6) whose top it can't reach then)
        const halfCeil = (() => { const j0 = REACH.jump; REACH.jump = 4; try { return !!run(() => { for (let y = 0; y < 10; y++) hit[y * W] = 0x03; hit[9 * W + 3] = 0x45;
          hit[4 * W + 3] = 0x23; hit[6 * W + 4] = 0x45; for (let y = 0; y < 10; y++) hit[y * W + 5] = 0x03;
          hit[5 * W + 2] = 0x03; }, 2, 10 * CELL).seen[5 * W + 4]; } finally { REACH.jump = j0; } })();   // (x 2 capped: the slope is the only high jump)
        ok('… and a jump from a slope\'s high point doesn\'t rise through a top half block ceiling', !halfCeil, halfCeil);
        // (a step up a filled ramp doesn't put the head into a floating floor slope at head height (its solid part there))
        const stepIntoSlope = !!run(() => { hit[9 * W + 5] = 0x45; hit[9 * W + 6] = 0x03; hit[8 * W + 6] = 0x45; hit[6 * W + 6] = 0x41; }).seen[8 * W + 6];
        ok('… and no step up puts the head into a floating floor slope\'s solid part', !stepIntoSlope, stepIntoSlope);
        // (… nor a jump landing on a slope piece: a filled 0x45 at (3,9) under a floating 0x41 at head height, jump 4)
        const jumpIntoSlope = (() => { const j0 = REACH.jump; REACH.jump = 4; try { return !!run(() => { hit[9 * W + 3] = 0x45; hit[7 * W + 3] = 0x41;
          for (let y = 0; y < 10; y++) hit[y * W + 4] = 0x03; }, 2, 10 * CELL).seen[8 * W + 3]; }   // (a wall right of it: from the left only)
          finally { REACH.jump = j0; } })();
        ok('… nor a jump landing on a slope piece under a floating one at head height', !jumpIntoSlope, jumpIntoSlope);
        // (a ski jump: from the high end of an unfilled ramp's top piece, a jump of 2 drifts back over the ramp onto a platform
        // 32 px above that end; you can jump from the piece's highest point, not only from the edge you drift out by)
        const ski = (() => { const j0 = REACH.jump; REACH.jump = 2; try { return !!run(() => { for (let x = 2; x < W; x++) hit[10 * W + x] = 0;
          hit[9 * W + 2] = 0x45; hit[8 * W + 3] = 0x45; hit[7 * W + 4] = 0x45; hit[5 * W + 3] = 0x21; }).seen[4 * W + 3]; } finally { REACH.jump = j0; } })();
        ok('… and a jump from the high end of a ramp\'s top piece reaches a platform 32 px above it, drifting back over the ramp', ski, ski);
        // (a jump from a floor of bottom half blocks (8 px down) doesn't land on a platform whose top is above the jump)
        // (jump 1 from 8 px down: the top of the jump is 8 px below a cell's top: a platform or top half block there still
        // catches you (its top 8 px), a solid block is a wall; one a row higher (24 px) is out of reach)
        const halfJump = (v, row) => { const j0 = REACH.jump; REACH.jump = 1; try { return !!run(() => { for (let x = 0; x <= 2; x++) hit[10 * W + x] = 0x33;
          hit[row * W + 3] = v; for (let y = 3; y <= 9; y++) hit[y * W + 4] = 0x03; }).seen[(row - 1) * W + 3]; }   // (a wall right of it: no other way up)
          finally { REACH.jump = j0; } };
        const hj = [halfJump(0x03, 9), halfJump(0x21, 9), halfJump(0x23, 9), halfJump(0x21, 8), halfJump(0x23, 8)];
        ok('… and a jump from bottom half blocks is caught by a platform 8 px above its top, not by a block or a higher one', hj.join() === 'false,true,true,false,false', hj.join());
        ok('… and not onto floor slopes stacked on a column, above the jump', !stackJump.seen[4 * W + 3] && !stackJump.seen[5 * W + 3],
           [stackJump.seen[4 * W + 3], stackJump.seen[5 * W + 3]].join());
        ok('… nor under it with a top half block at the head\'s height over it', !rampJumpHalf.seen[10 * W + 5], rampJumpHalf.seen[10 * W + 5]);
        // (at a slope's foot, a top half block or platform beside you 16 px above your floor: you pass under or through
        // it at your own height, you don't walk onto it)
        const foot = (v) => { const r = run(() => { for (let x = 0; x <= 4; x++) hit[9 * W + x] = 0x03; hit[9 * W + 5] = 0x41; hit[9 * W + 6] = v; }, 1, 9 * CELL);
          return [!!r.seen[8 * W + 6], !!r.seen[9 * W + 6]]; };
        ok('… and at a slope\'s foot, under a top half block or platform 16 px higher, not onto it',
           foot(0x23).join() === 'false,true' && foot(0x21).join() === 'false,true', [foot(0x23), foot(0x21)].join(' '));
        // (a line drawn in two clicks with fill, rising twice: the second part's first piece has nothing under it)
        const chain = run(() => { hit[9 * W + 3] = 0x45; hit[8 * W + 4] = 0x45; hit[9 * W + 4] = 0x03; hit[7 * W + 5] = 0x45;
          hit[6 * W + 6] = 0x45; hit[7 * W + 6] = 0x03; for (let x = 7; x < W; x++) hit[6 * W + x] = 0x03; });
        ok('… and up a line drawn in two clicks with fill, to the floor at its top', !!chain.seen[5 * W + 8], chain.seen[5 * W + 8]);
        // (a slope rising to the left: the player starts inside 0x41 at x 1 and walks left, up onto a block level with its top)
        const left = !!run(() => { hit[9 * W + 1] = 0x41; hit[9 * W + 0] = 0x03; }).seen[8 * W + 0];
        ok('… and leftwards off the top of a slope rising to the left (0x41)', left, left);
        REACH.jump = 4;
        // (the level check: a player start inside a 3-tall stack of top halves is stuck in game; on the open level, put back after)
        S.project = was;
        const pp = was && was[S.mode].players[0];
        if (pp) {
          const x = pp[0] >> 1, y = pp[1] & 0x3FFF, cx = Math.floor(x / CELL), saved = was.hit.slice();
          const warns = (v, n) => {
            was.hit.set(saved);
            for (let k = 0; k < n; k++) { const i = (Math.floor((y - 1) / CELL) - k) * was.width + cx; was.hit[i] = (was.hit[i] & 0xFF00) | v; }
            return checkLevel().some((m) => /top half blocks/.test(m.msg) && /start 1\b/.test(m.msg) && m.mode === S.mode);
          };
          let got;
          try { got = [warns(0x23, 3), warns(0x2B, 3), warns(0x23, 2), warns(0x33, 3)]; } finally { was.hit.set(saved); }
          ok('Level check: a start inside a 3-tall stack of top half blocks is flagged (not 2 tall, not bottom halves)', got.join() === 'true,true,false,false', got.join());
        } else ok('(no level open: the start check is not tried)', true);
        if (was && was.hit) {   // (open edges: top half blocks on the left border are open, as in game you walk through them)
          const saved2 = was.hit.slice(), left = (v) => {
            was.hit.set(saved2);
            for (let y = 1; y <= 3; y++) was.hit[y * was.width] = (1 << 8) | v;
            const m = checkLevel().find((q) => /open cells on the left edge/.test(q.msg));
            return m ? +m.msg.split(' ')[0] : 0;
          };
          let d;
          try { d = left(0x23) - left(0x03); } finally { was.hit.set(saved2); }
          ok('Level check: top half blocks on the left border count as open cells', d === 3, d);
          // (… only where a player fits through: one under a solid cell with two empty cells above it counts, one between
          // solid cells doesn't)
          const col = (vals) => {
            was.hit.set(saved2);
            vals.forEach((v, k) => { was.hit[(1 + k) * was.width] = (1 << 8) | v; });
            const m = checkLevel().find((q) => /open cells on the left edge/.test(q.msg));
            return m ? +m.msg.split(' ')[0] : 0;
          };
          let fit;
          try {
            fit = [col([0x03, 0, 0, 0x23, 0x03]) - col([0x03, 0, 0, 0x03, 0x03]), col([0x03, 0x03, 0x23, 0x03, 0x03]) - col([0x03, 0x03, 0x03, 0x03, 0x03])];
          } finally { was.hit.set(saved2); }
          ok('… only where a player fits (under two empty cells: yes; between solid cells: no)', fit.join() === '1,0', fit.join());
          // (the level check: top half blocks stacked into a wall, with open space beside them, are flagged)
          const X = Math.min(20, was.width - 3), Y = Math.min(20, was.height - 5);
          const stack = (v, n, sideV, capped) => {   // (capped: solid right above and below a stack of 2: a gap too low)
            was.hit.set(saved2);
            for (let k = -1; k < 4; k++) for (let dx = -1; dx <= 1; dx++) {
              const i = (Y + k) * was.width + X + dx;
              const mid = k < 0 ? (capped ? 0x03 : 0) : k < n ? v : (capped && k === n ? 0x03 : 0);
              was.hit[i] = (was.hit[i] & 0xFF00) | (dx ? sideV : mid);
            }
            return checkLevel().some((q) => new RegExp(`stacked at cell ${X},${Y}\\b`).test(q.msg));
          };
          let st;
          try { st = [stack(0x23, 3, 0), stack(0x2B, 2, 0), stack(0x23, 1, 0), stack(0x33, 3, 0), stack(0x23, 3, 0x03), stack(0x23, 2, 0, true)]; } finally { was.hit.set(saved2); }
          ok('Level check: top half blocks stacked 2+ tall with open space beside are flagged as no wall (not one, not bottom halves, not boxed in, not in a gap too low for a player)',
             st.join() === 'true,true,false,false,false,false', st.join());
        }
      } finally { S.project = was; Object.assign(REACH, reachWas); }
    }
    const fy = (v) => { const was = S.project; S.project = { width: 8, height: 10, hit: new Uint16Array(80) }; S.project.hit[5 * 8 + 3] = v; try { return [floorBelow(3 * CELL + 4, 0), floorTopAt(3 * CELL + 4, 0)].join(); } finally { S.project = was; } };   // (a small level of its own)
    ok('feet go 8 px lower on bottom-half floors (0x31, 0x33, 0x39, 0x3B), on top of the others', fy(0x31) === '87,87' && fy(0x3B) === '87,87' && fy(0x21) === '79,79' && fy(0x23) === '79,79' && fy(0x03) === '79,79', [0x31, 0x3B, 0x21, 0x23, 0x03].map(fy).join(' '));
    ok('the floor checks know the new floors; 0x07 and the bottom half blocks block, the top halves don\'t (in game you walk through them)', [0x23, 0x33, 0x2B, 0x3B, 0x29, 0x39, 0x09, 0x05, 0x07].every(STANDABLE) &&
       !STANDABLE(0x08) && !STANDABLE(0x04) && SOLID.has(0x07) && !reachSolid(0x23) && !reachSolid(0x2B) && reachSolid(0x33) && reachSolid(0x3B) && !reachSolid(0x29) && !reachSolid(0x21));
    ok('their swatches show the half cell', /<svg[^>]*><rect width="16" height="16" fill="[^"]+"\/><rect x="0" y="8" width="16" height="8"/.test(collSwatch(0x3B)) && /^<svg/.test(collSwatch(0x21)) && /^<span/.test(collSwatch(0x03)));
    const head4 = heads()[0];
    head4.click();
    ok('a click on the heading shows the group', shown(0xC1) && shown(0xF7) && !shown(0x49) && head4.getAttribute('aria-expanded') === 'true' && head4.querySelector('.tw').textContent === '▾');
    ok('… without rebuilding the list', heads()[0] === head4);
    ok('… kept in this browser', JSON.parse(localStorage.getItem('hod-coll-open')).join() === 'Slopes over 4 cells (left cell first)');
    renderCollisionList();
    ok('it stays open when the list is drawn again', shown(0xD1) && !shown(0x4D));
    ul.querySelector('li[data-v="209"] .nm').click();   // 0xD1
    ok('a type in it can be picked', S.collValue === 0xD1);
    heads()[0].click();
    ok('folding it keeps the type in use shown', shown(0xD1) && !shown(0xC1) && !shown(0xE1));
    ul.querySelector('li[data-v="209"] .nm').click();
    ok('… also when it is clicked again', shown(0xD1) && S.collValue === 0xD1);
    ul.querySelector('li[data-v="209"]').dispatchEvent(new MouseEvent('dblclick', { bubbles: true }));
    const rn = ul.querySelector('li[data-v="209"] .coll-rename');
    ok('… and a double-click there renames it', !!rn);
    if (rn) rn.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    const md = new MouseEvent('mousedown', { bubbles: true, cancelable: true });
    heads()[0].dispatchEvent(md);
    ok('a click on a heading does not take the focus', md.defaultPrevented);
    spaceDown = false;
    heads()[0].dispatchEvent(new KeyboardEvent('keydown', { key: ' ', code: 'Space', bubbles: true, cancelable: true }));
    ok('Space on a heading toggles it and is not the map\'s pan', heads()[0].getAttribute('aria-expanded') === 'true' && !spaceDown);
    heads()[0].dispatchEvent(new KeyboardEvent('keydown', { key: ' ', code: 'Space', repeat: true, bubbles: true, cancelable: true }));
    ok('… held down, it does not flip again', heads()[0].getAttribute('aria-expanded') === 'true');
    heads()[0].click();
    ul.querySelector('li[data-v="3"] .nm').click();
    ok('… until another type is picked', S.collValue === 0x03 && !shown(0xD1));
    S.collValue = 0x49; renderCollisionList();
    ok('a type in use from a folded group shows when the list is drawn (alone)', shown(0x49) && !shown(0x4D) && heads()[1].getAttribute('aria-expanded') === 'false');
    heads()[1].dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
    ok('Enter on a heading opens it too', shown(0x4D) && shown(0x8F));
    heads()[1].click();
    ok('every type still has its row (Extended collision: under Shapes since K6)', COLLISION.every((e) => e[3] === EXT_GROUP || ul.querySelector(`li[data-v="${e[0]}"]`)) &&
       COLLISION.some((e) => e[3] === EXT_GROUP) && !COLLISION.some((e) => e[3] === EXT_GROUP && ul.querySelector(`li[data-v="${e[0]}"]`)));
  } catch (err) {
    ok('exception', false, err.stack);
  } finally {
    if (savedOpen === null) localStorage.removeItem('hod-coll-open'); else localStorage.setItem('hod-coll-open', savedOpen);
    collOpen = openWas;
    if (saved === null) localStorage.removeItem('hod-coll-names'); else localStorage.setItem('hod-coll-names', saved);
    try { collNames = JSON.parse(saved || '{}') || {}; } catch (e) { collNames = {}; }
    renderCollisionList(); renderPhysicsPalette(); S.collValue = 0x03; renderCollisionList();
  }
  return out;
})();
