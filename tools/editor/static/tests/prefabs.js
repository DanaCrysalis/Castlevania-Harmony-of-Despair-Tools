// Tileset prefabs test (Prefabs tab, placed pieces). Run on a freshly loaded editor page:
//   await (await fetch('/static/tests/prefabs.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// Works on an unsaved throwaway level "pf_test"; the prefabs it saves to stage00_00 are deleted again at the end.
(async () => {
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const sleep = async (ms) => { await new Promise((r) => setTimeout(r, ms)); if (S.project) drawNow(); };
  const keyDown = (key, opts = {}) => document.body.dispatchEvent(new KeyboardEvent('keydown', Object.assign({ key, code: 'Key' + key.toUpperCase(), bubbles: true }, opts)));
  // Mouse events at the middle of level cell (cx, cy).
  const at = (cx, cy) => {
    const r = view.getBoundingClientRect(), d = window.devicePixelRatio || 1;
    return { clientX: r.left + ((cx + 0.5) * CELL - S.ox) * S.zoom / d, clientY: r.top + ((cy + 0.5) * CELL - S.oy) * S.zoom / d };
  };
  const mouse = (type, cx, cy, target) => (target || window).dispatchEvent(new MouseEvent(type, Object.assign({ bubbles: true, button: 0, buttons: type === 'mouseup' ? 0 : 1 }, at(cx, cy))));
  const answerName = async (name) => {   // the askName dialog
    for (let k = 0; k < 50 && !$('dlg-name').open; k++) await sleep(20);
    $('dlg-name-input').value = name; $('dlg-name-ok').click(); await sleep(50);
  };
  for (let k = 0; k < 200 && !S.ready; k++) await sleep(100);
  const realConfirm = window.confirm;
  window.confirm = () => true;
  const KEY = 'stage00_00', made = [];
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    S.dirty = false;
    $('btn-new').click();
    $('n-name').value = 'pf_test'; $('n-w').value = 120; $('n-h').value = 68;
    document.querySelector('#dlg-new button[value=ok]').click();
    await sleep(1200);
    setLayer('fg'); await sleep(50);

    // ---- grouped by level
    const groups = [...$('t-set').querySelectorAll('optgroup')].map((g) => g.label);
    ok('tilesets grouped by level', groups.length >= S.index.stages.length && groups[0] === 'Chapter 1' &&
       [...$('t-set').querySelectorAll('optgroup')][0].querySelectorAll('option').length === 2, groups.slice(0, 4));

    // ---- a 3-piece platform from the Tiles tab
    $('t-set').value = KEY + '|fg'; await loadTileset(KEY + '|fg'); await sleep(50);
    let row = -1, col = -1;
    for (let r = 0; r < tileRows() && row < 0; r++) for (let c = 0; c + 2 < T.cols && row < 0; c++) {
      if (slotTile(r, c) > 0 && slotTile(r, c + 1) > 0 && slotTile(r, c + 2) > 0) { row = r; col = c; }
    }
    T.sel = { c0: col, r0: row, c1: col + 2, r1: row }; brushFromTiles();
    const three = [slotTile(row, col), slotTile(row, col + 1), slotTile(row, col + 2)];
    ok('selection enables Save as prefab', !$('tp-from-tiles').disabled);
    $('tp-from-tiles').click(); await answerName('Test Platform'); await sleep(300);
    let defs = await tpDefs(KEY, true);
    const pf = defs.find((d) => d.name === 'Test Platform');
    if (pf) made.push(pf.id);
    ok('prefab saved with its tiles', pf && pf.w === 3 && pf.h === 1 && pf.layer === 'fg' && pf.tiles.join() === three.join(), pf);
    ok('Prefabs tab is open and shows it whole', TP.tab === 'prefabs' && !!$('tp-list').querySelector(`li[data-id="${pf.id}"] img`) &&
       [...$('tp-list').querySelectorAll('li.grp')].some((g) => g.textContent.startsWith('Chapter 1')), $('tp-list').textContent.slice(0, 120));

    // ---- place it in one click
    $('tp-list').querySelector(`li[data-id="${pf.id}"] img`).click();
    for (let k = 0; k < 100 && !(S.brush && S.brush.prefab); k++) await sleep(30);   // (the first pick may fetch the tile physics)
    ok('picking it makes a prefab brush', S.brush && S.brush.prefab && S.brush.prefab.id === pf.id && S.tool === 'stamp',
       { from: S.brush && S.brush.from, id: S.brush && S.brush.prefab && S.brush.prefab.id, want: pf.id, tool: S.tool });
    fit(); await sleep(50);
    const p = S.project, slot = () => p.tilesets.indexOf(KEY) + 1, cellAt = (x, y) => S.project.fg[y * S.project.width + x];
    const coll = await tpPhysics(KEY, 'fg');
    mouse('mousedown', 10, 30, view); mouse('mouseup', 10, 30); await sleep(50);
    ok('placed whole: three tiles and one piece', S.project.prefabs.length === 1 && [0, 1, 2].every((k) => (cellAt(10 + k, 30) & 0x7FFFFF) === three[k] && (cellAt(10 + k, 30) >>> 24) === slot()),
       [S.project.prefabs.length, cellAt(10, 30), cellAt(11, 30), cellAt(12, 30)]);
    ok('with the tileset\'s own physics', [0, 1, 2].every((k) => (S.project.hit[30 * 120 + 10 + k] & 0xFF) === (coll[three[k]] || 0)));
    keyDown('z', { ctrlKey: true }); await sleep(30);
    ok('one undo step takes it away', S.project.prefabs.length === 0 && !cellAt(10, 30) && !cellAt(12, 30));
    keyDown('y', { ctrlKey: true }); await sleep(30);
    ok('redo puts it back', S.project.prefabs.length === 1 && cellAt(11, 30));

    // ---- select and move as one
    setTool('select'); await sleep(20);
    mouse('mousedown', 11, 30, view); await sleep(10);
    ok('Select picks the piece', S.tpSel === S.project.prefabs[0].id);
    mouse('mousemove', 13, 30); mouse('mousemove', 16, 34); mouse('mouseup', 16, 34); await sleep(50);
    const inst = S.project.prefabs[0];
    ok('moved as a unit', inst && inst.x === 15 && inst.y === 34 && !cellAt(10, 30) && !cellAt(12, 30) && (cellAt(15, 34) & 0x7FFFFF) === three[0] && (cellAt(17, 34) & 0x7FFFFF) === three[2], inst);
    keyDown('z', { ctrlKey: true }); await sleep(30);
    ok('the move is one undo step', S.project.prefabs[0].x === 10 && cellAt(10, 30) && !cellAt(15, 34));
    keyDown('y', { ctrlKey: true }); await sleep(30);

    // ---- copy and paste
    mouse('mousedown', 16, 34, view); mouse('mouseup', 16, 34); await sleep(20);
    keyDown('c', { ctrlKey: true }); await sleep(100);
    keyDown('v', { ctrlKey: true }); await sleep(300);
    ok('Ctrl+C, Ctrl+V arm the same prefab', S.brush && S.brush.prefab && S.brush.prefab.id === pf.id && S.tool === 'stamp');
    mouse('mousedown', 40, 20, view); mouse('mouseup', 40, 20); await sleep(50);
    ok('the copy is a second piece', S.project.prefabs.length === 2 && (cellAt(41, 20) & 0x7FFFFF) === three[1]);

    // ---- delete as one
    setTool('select'); mouse('mousedown', 41, 20, view); mouse('mouseup', 41, 20); await sleep(20);
    keyDown('Delete', { code: 'Delete' }); await sleep(30);
    ok('Delete removes the whole piece, cells empty', S.project.prefabs.length === 1 && !cellAt(40, 20) && !cellAt(42, 20) && !(S.project.hit[20 * 120 + 41] & 0xFF));

    // ---- painting over part of it makes it loose tiles
    snapshot(); S.project.fg[34 * 120 + 16] = 0; touch(); await sleep(30);
    ok('painted over: let go, the other tiles stay', S.project.prefabs.length === 0 && cellAt(15, 34) && cellAt(17, 34));
    keyDown('z', { ctrlKey: true }); await sleep(30);
    ok('undo brings the piece back', S.project.prefabs.length === 1);

    // ---- save and reload (the level file keeps the pieces)
    const saved = JSON.parse(JSON.stringify(serializeProject()));
    ok('saved level lists the piece', saved.prefabs && saved.prefabs.length === 1 && saved.prefabs[0].prefab === pf.id);
    await openProject(saved); await sleep(300);
    ok('reloaded: still one piece', S.project.prefabs.length === 1 && (cellAt(16, 34) & 0x7FFFFF) === three[1]);

    // ---- editing the definition updates the placed piece
    const four = three.concat([three[2]]);
    await tpSave(KEY, Object.assign({}, pf, { w: 4, tiles: four }));
    snapshot(); const r = await tpFollowDefs([KEY]); await sleep(30);
    ok('definition edit follows into the level', r.updated === 1 && S.project.prefabs[0].w === 4 && (cellAt(18, 34) & 0x7FFFFF) === three[2], r);

    // ---- area of the map -> prefab
    setTool('area'); S.area = { x0: 15, y0: 34, x1: 18, y1: 34 }; renderAreaBar();
    $('area-tprefab').click(); await answerName('Test From Area'); await sleep(300);
    defs = await tpDefs(KEY, true);
    const pf2 = defs.find((d) => d.name === 'Test From Area');
    if (pf2) made.push(pf2.id);
    ok('area of the map saved as a prefab', pf2 && pf2.w === 4 && pf2.tiles.join() === four.join(), pf2);
    areaClear();

    // ---- rename, then the suggestions
    await tpSave(KEY, Object.assign({}, pf2, { name: 'Test Renamed' }));
    ok('rename keeps the tiles and version', (await tpDefs(KEY, true)).some((d) => d.id === pf2.id && d.name === 'Test Renamed' && d.version === pf2.version));
    tpSetTab('prefabs'); $('tp-suggest').click();
    for (let k = 0; k < 50 && !$('tp-sugg').querySelector('li[data-k]'); k++) await sleep(100);
    ok('Suggest lists repeated pieces with counts', $('tp-sugg').querySelectorAll('li[data-k] .cnt').length > 3, $('tp-sugg').textContent.slice(0, 80));
    $('tp-scope').value = 'all'; $('tp-scope').dispatchEvent(new Event('change')); await sleep(400);
    ok('All levels: grouped by level', [...$('tp-list').querySelectorAll('li.grp')].some((g) => g.textContent.startsWith('Chapter 1')));
    $('tp-scope').value = 'set'; $('tp-scope').dispatchEvent(new Event('change')); await sleep(100);
  } catch (e) {
    ok('no exception', false, e.stack || String(e));
  } finally {
    for (const id of made) await api('/api/tileprefab/remove', { method: 'POST', body: JSON.stringify({ key: KEY, id }) }).catch(() => {});
    TP.defs.delete(KEY);
    window.confirm = realConfirm;
    S.dirty = false;
  }
  return out;
})();
