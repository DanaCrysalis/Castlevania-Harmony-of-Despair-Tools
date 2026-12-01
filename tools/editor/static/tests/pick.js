// Palette layouts and the eyedropper. Run on a freshly loaded editor page:
//   await (await fetch('/static/tests/pick.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// Works on an unsaved throwaway level "pick_test" built from Chapter 1's tiles.
(async () => {
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const sleep = async (ms) => { await new Promise((r) => setTimeout(r, ms)); if (S.project) drawNow(); };
  const at = (cx, cy) => {
    const r = view.getBoundingClientRect(), d = window.devicePixelRatio || 1;
    return { clientX: r.left + ((cx + 0.5) * CELL - S.ox) * S.zoom / d, clientY: r.top + ((cy + 0.5) * CELL - S.oy) * S.zoom / d };
  };
  const mouse = (type, cx, cy, opts = {}, target) => (target || window).dispatchEvent(new MouseEvent(type,
    Object.assign({ bubbles: true, button: 0, buttons: type === 'mouseup' ? 0 : 1 }, at(cx, cy), opts)));
  const click = (cx, cy, opts) => { mouse('mousedown', cx, cy, opts, view); mouse('mouseup', cx, cy, opts); };
  const order = async (v) => { $('t-order').value = v; $('t-order').dispatchEvent(new Event('change')); for (let k = 0; k < 100 && T.mode !== v; k++) await sleep(30); };
  for (let k = 0; k < 200 && !S.ready; k++) await sleep(100);
  const realConfirm = window.confirm, keepOrder = $('t-order').value;
  window.confirm = () => true;
  const KEY = 'stage00_00';
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    S.dirty = false;
    $('btn-new').click();
    $('n-name').value = 'pick_test'; $('n-w').value = 270; $('n-h').value = 152;
    document.querySelector('#dlg-new button[value=ok]').click();
    await sleep(1200);
    const cells = await stageCells(KEY), W = cells.meta.width;

    // ---- "As in the stage" keeps every stage row: a tile sits on the same row and column as in the stage
    setLayer('bg'); await sleep(50);
    $('t-set').value = KEY + '|bg'; await order('stage'); await loadTileset(KEY + '|bg'); await sleep(50);
    let firstAt = -1;
    for (let i = 0; i < cells.bg.length && firstAt < 0; i++) if (cells.bg[i] === 13208) firstAt = i;
    const k13208 = T.slots.indexOf(13208);
    ok('stage layout keeps every row (bg tile 13208 on its own stage row)', T.mode === 'stage' && T.cols === W && k13208 === firstAt,
       { slot: k13208, stage: firstAt, row: Math.floor(k13208 / W), stageRow: Math.floor(firstAt / W) });

    // ---- "Every placement" is the stage cell for cell, collision included
    await order('all');
    let same = true;
    for (let i = 0; i < cells.bg.length && same; i++) same = T.slots[i] === (cells.bg[i] & 0x7FFFFF);
    ok('every placement shows the whole stage (repeats too)', T.mode === 'all' && same);
    let wr = -1, wc = -1;   // a cell with collision and a repeated tile
    for (let i = W * 20; i < cells.bg.length && wr < 0; i++) {
      if ((cells.hit[i] & 0xFF) === 3 && cells.bg[i] && T.slots.indexOf(cells.bg[i]) !== i) { wr = Math.floor(i / W); wc = i % W; }
    }
    T.sel = { c0: wc, r0: wr, c1: wc + 3, r1: wr + 2 }; brushFromTiles();
    const b = S.brush, want = cells.bg[wr * W + wc];
    ok('a copy carries repeated tiles and the stage collision', b && b.w === 4 && b.h === 3 && (b.bg[0] & 0x7FFFFF) === want && b.hit[0] === 3 && b.mask[0] === 1,
       { tile: b && b.bg[0] & 0x7FFFFF, want, hit: b && b.hit[0] });

    // ---- "Pieces": every tile still there (near-black strays once), pieces kept as on the stage, packed narrow
    await order('pieces');
    const inPal = new Set(T.slots), dark = darkTiles(T.img), missing = [];
    for (let t = 1; t < T.collision.length; t++) if (!inPal.has(t) && !dark[t]) missing.push(t);
    ok('pieces: every tile is in the palette (only near-black strays shown once)', T.mode === 'pieces' && !missing.length, missing.slice(0, 5));
    ok('pieces: as wide as the panel, not the stage', T.cols < W && T.cols >= 25, T.cols);
    // a piece keeps its shape: two tiles side by side in the stage layout are side by side in the palette
    let pairOk = false;
    for (let i = 0; i < cells.bg.length && !pairOk; i++) {
      const a = cells.bg[i] & 0x7FFFFF, b2 = cells.bg[i + 1] & 0x7FFFFF;
      if (!a || !b2 || (i + 1) % W === 0) continue;
      const ka = T.slots.indexOf(a), kb = T.slots.indexOf(b2);
      if (ka >= 0 && kb === ka + 1 && cells.bg.indexOf(cells.bg[i]) === i && cells.bg.indexOf(cells.bg[i + 1]) === i + 1) pairOk = true;
    }
    ok('pieces: neighbours on the stage stay neighbours', pairOk);
    {   // (round 9: pieces are no longer cut by a fixed grid) neighbours in the stage layout stay neighbours almost always
      const firstAt = new Map();
      for (let i = 0; i < cells.bg.length; i++) { const v = cells.bg[i] & 0x7FFFFF; if (v && !firstAt.has(v)) firstAt.set(v, i); }
      let pairs = 0, kept = 0;
      for (const [v, i] of firstAt) {
        if ((i + 1) % W === 0) continue;
        const v2 = cells.bg[i + 1] & 0x7FFFFF;
        if (!v2 || firstAt.get(v2) !== i + 1) continue;
        pairs++;
        const ka = T.slots.indexOf(v), kb = T.slots.indexOf(v2);
        if (ka >= 0 && kb === ka + 1) kept++;
      }
      ok('pieces: side-by-side tiles stay side by side (97% or more; the rest on the 24-tile block edges of large pictures)', pairs > 100 && kept / pairs >= 0.97, [kept, pairs]);
    }
    const kp = T.slots.findIndex((t) => t > 0);
    T.sel = { c0: kp % T.cols, r0: Math.floor(kp / T.cols), c1: kp % T.cols + 2, r1: Math.floor(kp / T.cols) + 2 }; brushFromTiles();
    ok('pieces: a drag over a piece makes a brush of it', S.brush && S.brush.w === 3 && S.brush.h === 3 && (S.brush.bg[0] & 0x7FFFFF) === T.slots[kp]);

    // ---- "Most used first"
    await order('used');
    const u = T.uses, s = T.slots;
    let sorted = true;
    for (let k = 1; k < 200 && sorted; k++) if (s[k] && s[k - 1]) sorted = u[s[k - 1]] >= u[s[k]];
    ok('most used first is sorted by use and narrow', T.mode === 'used' && sorted && T.cols <= 16 && u[s[0]] > 50,
       { top: s[0], uses: u[s[0]], cols: T.cols });
    T.sel = { c0: 0, r0: 0, c1: 0, r1: 0 }; brushFromTiles();
    ok('picking one shows how often it is used', /used \d+× in the stage/.test($('t-info').textContent), $('t-info').textContent);

    // ---- eyedropper: paint a tile, pick it back up, paint with it
    await order('stage');
    const tile = T.slots.find((t) => t > 0);
    const k0 = T.slots.indexOf(tile);
    T.sel = { c0: k0 % T.cols, r0: Math.floor(k0 / T.cols), c1: k0 % T.cols, r1: Math.floor(k0 / T.cols) }; brushFromTiles();
    // (zoomed in: synthetic mouse events carry whole pixels, so at the fitted zoom a click can land one cell off)
    setTool('stamp'); setZoom(2, false); S.ox = 0; S.oy = 0; await sleep(50);
    click(10, 10);
    const p = S.project, cellAt = (x, y) => p.bg[y * p.width + x];
    ok('painted a tile to pick up', (cellAt(10, 10) & 0x7FFFFF) === tile, cellAt(10, 10));
    S.brush = null; T.sel = null;
    setTool('pick'); click(10, 10);
    ok('Pick tool makes a 1×1 brush of that tile and returns to the brush', S.brush && S.brush.from === 'pick' && S.brush.w === 1 &&
       (S.brush.bg[0] & 0x7FFFFF) === tile && S.tool === 'stamp', { from: S.brush && S.brush.from, tool: S.tool });
    for (let k = 0; k < 50 && !T.sel; k++) await sleep(20);
    ok('the palette selects the picked tile', T.sel && slotTile(T.sel.r0, T.sel.c0) === tile, T.sel);
    click(12, 10);
    ok('painting with the picked tile', (cellAt(12, 10) & 0x7FFFFF) === tile);
    // Alt-click while painting picks without leaving the brush
    S.brush = null;
    click(10, 10, { altKey: true });
    ok('Alt-click picks and keeps the brush tool', S.brush && S.brush.from === 'pick' && S.tool === 'stamp');
    click(14, 10, { altKey: false });
    ok('…and the next click paints', (cellAt(14, 10) & 0x7FFFFF) === tile);
    const blank = S.brush;
    click(40, 40, { altKey: true });
    ok('picking an empty cell keeps the brush and says so', S.brush === blank && /No background tile/.test($('status').textContent), $('status').textContent);
    // the I key
    setTool('stamp');
    document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'i', code: 'KeyI', bubbles: true }));
    ok('I selects the Pick tool', S.tool === 'pick');
    setTool('stamp');

    // ---- Swap layers: an area's painted tiles go to the other layer (and back with undo)
    const at = (x, y) => y * p.width + x;
    p.fg[at(20, 20)] = 0; p.bg[at(20, 20)] = (1 << 24) | 0x800000 | tile;   // a background tile alone
    p.fg[at(21, 20)] = (1 << 24) | 7; p.bg[at(21, 20)] = (1 << 24) | 0x800000 | tile;   // both layers
    S.area = { x0: 20, y0: 20, x1: 21, y1: 20 };
    const before = [p.fg[at(20, 20)], p.bg[at(20, 20)], p.fg[at(21, 20)], p.bg[at(21, 20)]];
    areaSwapLayers();
    ok('swap layers: a background tile moves to the foreground, both change places where both have one',
       p.fg[at(20, 20)] === before[1] && p.bg[at(20, 20)] === 0 && p.fg[at(21, 20)] === before[3] && p.bg[at(21, 20)] === before[2]);
    restore(S.undo, S.redo);
    ok('swap layers: undo puts them back', p.fg[at(20, 20)] === before[0] && p.bg[at(20, 20)] === before[1] && p.fg[at(21, 20)] === before[2]);
    S.area = { x0: 20, y0: 20, x1: 21, y1: 20 };   // (undo clears the selection)
    S.locked.add('fg'); const was = p.bg[at(20, 20)];
    areaSwapLayers();
    ok('swap layers: refused while a tile layer is locked', S.locked.has('fg') && p.bg[at(20, 20)] === was && /Unlock/.test($('status').textContent));
    S.locked.delete('fg'); S.area = null;
  } finally {
    window.confirm = realConfirm;
    if ($('t-order').value !== keepOrder) { $('t-order').value = keepOrder; $('t-order').dispatchEvent(new Event('change')); }
    S.dirty = false;
  }
  return out;
})();
