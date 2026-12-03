// "Only this layer" in the area bar: copy, cut, move, delete, Save area and paste take only the layer being edited
// instead of the ticked kinds. Run on a freshly loaded editor page (needs the level suite_ch1, which
// tests/testlevel.js copies from Chapter 1):
//   await (await fetch('/static/tests/areaone.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// It changes the level only in memory and reloads it from disk at the end, unsaved; it puts the area bar's ticks back.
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
  const tick = (id, on) => { $(id).checked = on; $(id).dispatchEvent(new Event('change')); };
  let storedOne = null;
  try { storedOne = localStorage.getItem('hod-area-one'); } catch (e) { /* blocked */ }
  const was = { one: $('area-one').checked, tiles: $('area-tiles').checked, phys: $('area-phys').checked, objs: $('area-objs').checked };
  const keepClip = S.clipboard, keepBrush = S.brush, keepLast = S.lastCopy;
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    await open(LEVEL);
    tick('area-tiles', true); tick('area-phys', true); tick('area-objs', true); tick('area-one', false);
    // a 3×2 area at cells 4,4 with known contents in every part (in memory only)
    const p = S.project, W = p.width, key = p.tilesets[0], ts = tilesetIndex(key) + 1;
    const X = 4, Yc = 4, at = (x, y) => y * W + x;
    const FG = ((ts << 24) | 11) >>> 0, BG = ((ts << 24) | 0x800000 | 12) >>> 0, HIT = (7 << 8) | 0x03;
    for (let y = Yc; y < Yc + 2; y++) for (let x = X; x < X + 3; x++) { p.fg[at(x, y)] = FG; p.bg[at(x, y)] = BG; p.hit[at(x, y)] = HIT; }
    const pl = place();
    const en = pl.enemies.length ? clone(pl.enemies[0]) : { name: 'zombie', x: 0, y: 0, params: '' };
    en.x = ((X * CELL) + 8) << 1; en.y = YC(en.y) | (Yc * CELL + 8);
    pl.enemies.push(en);
    const gsrc = pl.gimmicks.find((g) => (g.x || g.y) && depthOf(g.name) === 0);
    const gm = clone(gsrc); gm.x = X * CELL + 20; gm.y = Yc * CELL + 10;
    pl.gimmicks.push(gm);
    const inArea = (o, x, y) => x >= X * CELL && x < (X + 3) * CELL && y >= Yc * CELL && y < (Yc + 2) * CELL;
    const nEn = () => place().enemies.filter((e) => inArea(e, e.x >> 1, Y(e.y))).length;
    const nGm = () => place().gimmicks.filter((g) => inArea(g, g.x, GY(g.y))).length;
    S.area = { x0: X, y0: Yc, x1: X + 2, y1: Yc + 1 }; setTool('area'); renderAreaBar();
    const flags = (b) => [b.useFg, b.useBg, b.useHit, b.useRooms].map(Number).join('') + ' e' + (b.ents ? b.ents.enemies.length : '-') + ' g' + (b.ents ? b.ents.gimmicks.length : '-');

    ok('the box is in the area bar, off on a fresh page', !!$('area-one') && $('area-one').type === 'checkbox' && !$('area-one').defaultChecked &&
       (storedOne !== null || !was.one) && !$('area-bar').classList.contains('hidden'));
    const tr = $('tray').getBoundingClientRect(), br = $('area-bar').getBoundingClientRect();
    ok('the bar does not cover the Stage-wide tray', $('tray').classList.contains('hidden') || br.left >= tr.right || br.right <= tr.left || br.top >= tr.bottom, [tr.bottom, br.top]);
    setLayer('bg');
    ok('it names the layer being edited', $('area-one-name').textContent === 'Background tiles');
    setLayer('far');
    ok('… or says "this layer" on one with no cells', $('area-one-name').textContent === 'this layer');
    setLayer('fg');
    ok('off: a copy takes everything ticked (unchanged)', areaCopy(false) && flags(S.clipboard) === '1111 e1 g1', flags(S.clipboard));
    const full = S.clipboard;

    tick('area-one', true);
    ok('on: the other ticks are greyed out', ['area-tiles', 'area-phys', 'area-objs'].every((id) => $(id).disabled && $(id).closest('label').classList.contains('off')));
    ok('… and it is remembered in this browser', localStorage.getItem('hod-area-one') === '1');
    setLayer('bg');
    ok('Background: a copy takes the background tiles only', areaCopy(false) && flags(S.clipboard) === '0100 e- g-' && S.clipboard.bg[0] === BG, flags(S.clipboard));
    ok('… and says so', /Background tiles only/.test($('status').textContent), $('status').textContent);
    setLayer('rooms');
    ok('Rooms: only the room numbers', areaCopy(false) && flags(S.clipboard) === '0001 e- g-' && (S.clipboard.hit[0] >> 8) === 7, flags(S.clipboard));
    setLayer('enemies');
    ok('Enemies: only the enemies (and spawner areas)', areaCopy(false) && flags(S.clipboard) === '0000 e1 g0', flags(S.clipboard));
    setLayer('gimmicks');
    ok('Gimmicks: only the gimmicks', areaCopy(false) && flags(S.clipboard) === '0000 e0 g1', flags(S.clipboard));
    const before = S.clipboard;
    setLayer('far');
    ok('a layer with no cells copies nothing and says why', areaCopy(false) === false && S.clipboard === before && $('status').classList.contains('err') && /no cells/.test($('status').textContent), $('status').textContent);
    $('area-move').click(); await sleep(30);
    ok('… and Move then leaves the area and the brush alone', !!S.area && S.clipboard === before);

    // refusals that keep everything as it is
    const undoN = () => S.undo.length;
    setLayer('fg'); S.locked.add('fg');
    let u0 = undoN();
    ok('a locked layer: Cut refuses (no undo step, no clipboard change)', areaCopy(true) === false && undoN() === u0 && S.clipboard === before && /locked/.test($('status').textContent));
    areaDelete();
    ok('… Delete refuses too', undoN() === u0 && p.fg[at(X, Yc)] === FG && /locked/.test($('status').textContent));
    ok('… Copy still works (it changes nothing)', areaCopy(false) && flags(S.clipboard) === '1000 e- g-');
    S.locked.delete('fg');
    const clipNow = S.clipboard;
    S.area = { x0: X + 20, y0: Yc + 20, x1: X + 21, y1: Yc + 20 }; renderAreaBar();
    setLayer('enemies'); u0 = undoN();
    $('area-move').click(); await sleep(30);
    ok('Move on Enemies over an area with none: refused, the area and the undo list kept', !!S.area && undoN() === u0 && S.clipboard === clipNow && /no enemies/.test($('status').textContent), $('status').textContent);
    setLayer('far');
    $('area-prefab').click(); await sleep(50);
    ok('Save area on a layer with no cells refuses before asking for a name', !$('dlg-name').open && /no cells/.test($('status').textContent));
    S.area = { x0: X, y0: Yc, x1: X + 2, y1: Yc + 1 }; renderAreaBar();
    // delete / cut only the one layer
    setLayer('hit');
    areaDelete();
    ok('Delete on Collision clears the collision only', (p.hit[at(X, Yc)] & 0xFF) === 0 && (p.hit[at(X, Yc)] >> 8) === 7 && p.fg[at(X, Yc)] === FG && p.bg[at(X, Yc)] === BG && nEn() === 1 && nGm() === 1,
       [p.hit[at(X, Yc)], nEn(), nGm()]);
    $('btn-undo').click(); await sleep(30);
    const q = S.project;
    ok('undo brings it back', q.hit[at(X, Yc)] === HIT);
    S.area = { x0: X, y0: Yc, x1: X + 2, y1: Yc + 1 }; setTool('area'); renderAreaBar();
    setLayer('gimmicks');
    areaCopy(true);
    ok('Cut on Gimmicks takes the gimmick and leaves the enemy and the cells', nGm() === 0 && nEn() === 1 && q.fg[at(X, Yc)] === FG && q.hit[at(X, Yc)] === HIT && flags(S.clipboard) === '0000 e0 g1', [nGm(), nEn()]);
    $('btn-undo').click(); await sleep(30);

    // paste: the layer's part of a full copy
    S.clipboard = full; S.lastCopy = 'area';
    setLayer('hit');
    areaPaste();
    ok('paste on Collision with a full copy: a brush of the collision only', flags(S.brush) === '0010 e- g-' && S.clipboard === full && flags(full) === '1111 e1 g1' && S.layer === 'hit', flags(S.brush));
    const r = S.project, PX = X + 10;
    const fgB = r.fg[at(PX, Yc)], bgB = r.bg[at(PX, Yc)], roomB = r.hit[at(PX, Yc)] >> 8, enB = place().enemies.length;
    snapshot(); applyBrushAt(PX, Yc); stampEntities(PX, Yc);
    ok('… it puts down the collision alone', (r.hit[at(PX, Yc)] & 0xFF) === 0x03 && (r.hit[at(PX, Yc)] >> 8) === roomB && r.fg[at(PX, Yc)] === fgB && r.bg[at(PX, Yc)] === bgB && place().enemies.length === enB);
    $('btn-undo').click(); await sleep(30);
    setLayer('gimmicks');
    areaPaste();
    const brushBtn = () => document.querySelector('#toolbar [data-tool="stamp"]');
    ok('paste on Gimmicks: the gimmicks alone, staying on the Gimmicks layer with the Brush shown', flags(S.brush) === '0000 e0 g1' && S.layer === 'gimmicks' && S.tool === 'stamp' && !brushBtn().classList.contains('hidden'), flags(S.brush) + ' ' + S.layer);
    const gmB = place().gimmicks.length;
    snapshot(); applyBrushAt(PX, Yc); stampEntities(PX, Yc);
    ok('… a click there puts the gimmick down', place().gimmicks.length === gmB + 1);
    $('btn-undo').click(); await sleep(30);
    areaPaste();
    ok('… and the next paste is the gimmicks again', flags(S.brush) === '0000 e0 g1' && S.layer === 'gimmicks', flags(S.brush) + ' ' + S.layer);
    setLayer('enemies');
    ok('another layer hides the Brush there again', brushBtn().classList.contains('hidden'));
    // a copy of one part goes down as it is, whatever the layer
    setLayer('bg'); S.area = { x0: X, y0: Yc, x1: X + 2, y1: Yc + 1 }; setTool('area'); areaCopy(false);
    const bgOnly = S.clipboard;
    setLayer('hit');
    areaPaste();
    ok('a Background-only copy pasted on Collision: its background tiles', flags(S.brush) === '0100 e- g-' && /its Background tiles/.test($('status').textContent) && S.layer === 'hit', flags(S.brush));
    setLayer('enemies');
    areaPaste();
    ok('… and on Enemies it goes to the Background layer to paint', flags(S.brush) === '0100 e- g-' && S.layer === 'bg', S.layer);
    // a copy of several parts without this layer's part: nothing, and why
    tick('area-one', false); tick('area-phys', false); tick('area-objs', false);
    S.area = { x0: X, y0: Yc, x1: X + 2, y1: Yc + 1 }; setTool('area'); areaCopy(false);
    tick('area-one', true);
    const brushWas = S.brush;
    setLayer('hit');
    areaPaste();
    ok('a tiles copy pasted on Collision: refused with the parts it has', S.brush === brushWas && $('status').classList.contains('err') && /no Collision part/.test($('status').textContent) && /Background tiles/.test($('status').textContent), $('status').textContent);
    ok('the ticks off and on: a copy follows them again', (() => { tick('area-one', false); return areaCopy(false) && flags(S.clipboard) === '1100 e- g-'; })(), flags(S.clipboard));
    tick('area-tiles', false); tick('area-phys', true);
    S.area = { x0: X, y0: Yc, x1: X + 2, y1: Yc + 1 }; setTool('area'); areaCopy(false);
    setLayer('enemies'); areaPaste();
    ok('collision + rooms pasted from the Enemies layer: to the Collision layer, where they show', flags(S.brush) === '0011 e- g-' && S.layer === 'hit', flags(S.brush) + ' ' + S.layer);
    void bgOnly;
  } catch (err) {
    ok('exception', false, err.stack);
  } finally {
    tick('area-tiles', was.tiles); tick('area-phys', was.phys); tick('area-objs', was.objs); tick('area-one', was.one);
    try { if (storedOne === null) localStorage.removeItem('hod-area-one'); else localStorage.setItem('hod-area-one', storedOne); } catch (e) { /* blocked */ }
    S.locked.delete('fg');   // (a check that threw midway leaves nothing locked)
    S.clipboard = keepClip; S.brush = keepBrush; S.lastCopy = keepLast; S.area = null; renderAreaBar();
    setLayer('fg'); setTool('stamp');
    S.dirty = false;
    await open(LEVEL);   // (throws the in-memory changes away)
    S.dirty = false;
  }
  return out;
})();
