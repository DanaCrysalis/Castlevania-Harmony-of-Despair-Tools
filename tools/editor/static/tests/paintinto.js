// "Paint into this layer": brushes paint all their tiles into the active tile layer, whichever layer they were taken
// from. Run on a freshly loaded editor page (needs the level suite_ch1, which tests/testlevel.js copies from Chapter 1):
//   await (await fetch('/static/tests/paintinto.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// It changes the level only in memory and reloads it from disk at the end, unsaved.
(async () => {
  const LEVEL = await (await fetch('/static/tests/testlevel.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t));   // (Chapter 1, copied from this PC's game files)
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const sleep = async (ms) => { await new Promise((r) => setTimeout(r, ms)); if (S.project) drawNow(); };
  const open = async (name) => {
    S.dirty = false; S.edits = 0;
    const sel = $('sel-project'); sel.value = name; await openNamed(name);   // (awaited: the page may have opened it already)
    for (let k = 0; k < 100 && !(S.project && S.project.name === name && S.savedAs === name); k++) await sleep(100);
    await sleep(300);
  };
  const setInto = (on) => { $('t-into').checked = on; $('t-into').dispatchEvent(new Event('change')); };
  for (let k = 0; k < 200 && !S.ready; k++) await sleep(100);
  const wasInto = $('t-into').checked, keepBrush = S.brush;
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    await open(LEVEL);
    const p = S.project, key = p.tilesets[0], ts = tilesetIndex(key) + 1, W = p.width;
    const at = (x, y) => y * W + x, X = 5, Y = 5;
    const bgTile = ((ts << 24) | 0x800000 | 7) >>> 0, fgTile = ((ts << 24) | 9) >>> 0;
    // a brush taken from the background (as Pick tile on the Background layer makes it)
    const bgBrush = () => ({ w: 1, h: 1, fg: new Uint32Array(1), bg: Uint32Array.of(bgTile), hit: new Uint16Array(1), useFg: false, useBg: true, useHit: false, useRooms: false, ents: null, source: key, from: 'pick' });
    ok('the checkbox is above the tiles', !!$('t-into') && $('t-into').type === 'checkbox');

    setInto(false); setLayer('fg');
    const fg0 = p.fg[at(X, Y)], bg0 = p.bg[at(X, Y)];
    S.brush = bgBrush(); snapshot(); applyBrushAt(X, Y);
    ok('off: a background brush paints the background, whatever layer is active', p.bg[at(X, Y)] === bgTile && p.fg[at(X, Y)] === fg0, [p.fg[at(X, Y)], p.bg[at(X, Y)]]);
    $('btn-undo').click(); await sleep(30);
    ok('undo puts it back', S.project.bg[at(X, Y)] === bg0);

    setInto(true); setLayer('fg');
    const q = S.project;
    S.brush = bgBrush(); snapshot(); applyBrushAt(X, Y);
    ok('on, Foreground active: the background tile goes into the foreground (its sheet kept)', q.fg[at(X, Y)] === bgTile && q.bg[at(X, Y)] === bg0, [q.fg[at(X, Y)], q.bg[at(X, Y)]]);
    $('btn-undo').click(); await sleep(30);

    // a two-layer brush (as Copy from stage or a saved area makes it): its foreground tile wins where it has one
    const r = S.project;
    const two = { w: 2, h: 1, fg: Uint32Array.of(fgTile, 0), bg: Uint32Array.of(bgTile, bgTile), hit: new Uint16Array(2), useFg: true, useBg: true, useHit: false, useRooms: false, ents: null, source: key, from: 'area' };
    setLayer('bg');
    const fgBefore = [r.fg[at(X, Y)], r.fg[at(X + 1, Y)]];
    S.brush = two; snapshot(); applyBrushAt(X, Y);
    ok('on, Background active: a two-layer brush goes into the background, foreground tiles first', r.bg[at(X, Y)] === fgTile && r.bg[at(X + 1, Y)] === bgTile &&
       r.fg[at(X, Y)] === fgBefore[0] && r.fg[at(X + 1, Y)] === fgBefore[1], [r.bg[at(X, Y)], r.bg[at(X + 1, Y)]]);
    $('btn-undo').click(); await sleep(30);

    // a locked target layer stays as it is
    const s = S.project;
    S.locked.add('bg'); setLayer('bg');
    const bgL = s.bg[at(X, Y)];
    S.brush = bgBrush(); snapshot(); applyBrushAt(X, Y);
    ok('a locked layer is left alone', s.bg[at(X, Y)] === bgL);
    S.locked.delete('bg'); $('btn-undo').click(); await sleep(30);

    // on the Collision layer the override does not apply (tiles go to their own layers)
    const u = S.project;
    setLayer('hit');
    const fgH = u.fg[at(X, Y)];
    S.brush = bgBrush(); snapshot(); applyBrushAt(X, Y);
    ok('on the Collision layer tiles go to their own layer', u.bg[at(X, Y)] === bgTile && u.fg[at(X, Y)] === fgH);
    $('btn-undo').click(); await sleep(30);

    // a tileset prefab painted onto the other layer is plain tiles (a piece belongs to its own layer)
    const v = S.project;
    setLayer('bg');
    const pf = { key, id: 'testpf', version: 1, layer: 'fg', w: 1, h: 1, tiles: [9] };
    const n0 = (v.prefabs || []).length;
    S.brush = { w: 1, h: 1, fg: Uint32Array.of(fgTile), bg: new Uint32Array(1), hit: new Uint16Array(1), useFg: true, useBg: false, useHit: false, useRooms: false, ents: null, source: key, from: 'tileprefab', prefab: pf };
    snapshot(); applyBrushAt(X, Y);
    ok('a foreground prefab painted into the background: tiles, no piece', v.bg[at(X, Y)] === fgTile && (v.prefabs || []).length === n0, (v.prefabs || []).length);
    $('btn-undo').click(); await sleep(30);
    const w2 = S.project;
    setLayer('fg');
    S.brush = Object.assign(S.brush, {}); snapshot(); applyBrushAt(X, Y);
    ok('…and on its own layer it is a piece as before', (w2.prefabs || []).length === n0 + 1);
    $('btn-undo').click(); await sleep(30);

    ok('the choice is remembered', localStorageGet('hod-paint-into') === '1');

    // a layer switch rebuilds only the palette's own brush: a brush chosen from the recent row moves with it instead
    setLayer('fg');
    const recent = { w: 1, h: 1, fg: Uint32Array.of(fgTile), bg: new Uint32Array(1), hit: new Uint16Array(1), useFg: true, useBg: false, useHit: false, useRooms: false, ents: null, source: key, from: 'tiles' };
    T.sel = { c0: 0, r0: 0, c1: 0, r1: 0 };   // (a palette selection is still there)
    S.brush = recent;
    setLayer('bg');
    ok('a recent brush survives a layer switch (moved to the new layer)', S.brush === recent && recent.useBg && recent.bg[0] === fgTile);
  } catch (err) {
    ok('exception', false, err.stack);
  } finally {
    $('t-into').checked = wasInto; localStorageSet('hod-paint-into', wasInto ? '1' : '0');
    S.brush = keepBrush; T.sel = null; T.selBrush = null; setLayer('fg');   // (as a fresh page has them)
    S.dirty = false;
    await open(LEVEL);   // (throws the in-memory changes away)
    S.dirty = false;
  }
  return out;
})();
