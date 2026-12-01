// Round-1 release fixes and the quality-of-life features: route handles, floor snap, placement preview, several objects,
// drafts, recent brushes, the stage-wide tray, panel widths, Shift+F; level files checked on open; prefab follow and lift
// rules. Run on a freshly loaded editor page:
//   await (await fetch('/static/tests/qol.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// Works on an unsaved throwaway level "qol_test"; browser storage it touches (draft, panel widths) is put back.
(async () => {
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const sleep = async (ms) => { await new Promise((r) => setTimeout(r, ms)); if (S.project) drawNow(); };
  const until = async (fn, ms = 8000) => { for (let t = 0; t < ms; t += 50) { if (fn()) return true; await sleep(50); } return !!fn(); };
  const toClient = (x, y) => {
    const r = view.getBoundingClientRect(), d = window.devicePixelRatio || 1;
    return { clientX: r.left + (x - S.ox) * S.zoom / d, clientY: r.top + (y - S.oy) * S.zoom / d };
  };
  const look = (x, y, z = 1) => { setZoom(z, false); S.ox = Math.round(x - view.width / z / 2); S.oy = Math.round(y - view.height / z / 2); drawNow(); };
  const mouseAt = (type, x, y, opts = {}, target) => (target || window).dispatchEvent(new MouseEvent(type,
    Object.assign({ bubbles: true, button: 0, buttons: type === 'mouseup' ? 0 : 1 }, toClient(x, y), opts)));
  const clickAt = (x, y, opts) => { mouseAt('mousedown', x, y, opts, view); mouseAt('mouseup', x, y, opts); };
  const key = (k, opts = {}) => document.body.dispatchEvent(new KeyboardEvent('keydown',
    Object.assign({ key: k, code: k.length === 1 ? 'Key' + k.toUpperCase() : k, bubbles: true }, opts)));
  const E = (name, x, y) => ({ name, x: x << 1, y, flags: 0, params: '0000000000000000' });
  for (let k = 0; k < 200 && !S.ready; k++) await sleep(100);
  const realConfirm = window.confirm, realDefs = tpDefs, realPhys = tpPhysics;
  const keepPanels = localStorageGet('hod-panels'), keepDrafts = draftKeys().map((k) => [k, localStorageGet(k)]);
  window.confirm = () => true;
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    ok('the index says whether an official DLC header is installed (Play/Install need one)', typeof S.index.dlc_header === 'boolean');
    S.dirty = false;
    $('btn-new').click();
    $('n-name').value = 'qol_test'; $('n-w').value = 128; $('n-h').value = 80;
    document.querySelector('#dlg-new button[value=ok]').click();
    await sleep(1200);
    const p = S.project, W = p.width, cell = (x, y) => y * W + x;
    for (let x = 0; x < 60; x++) p.hit[cell(x, 40)] = (p.hit[cell(x, 40)] & 0xFF00) | 0x03;   // a floor
    for (let x = 70; x < 90; x++) p.hit[cell(x, 30)] = (p.hit[cell(x, 30)] & 0xFF00) | 0x21;   // a platform

    // ---- level files are checked on open
    const evil = JSON.parse(JSON.stringify(serializeProject()));
    evil.normal.gimmicks.push({ name: 'switch', x: '<img src=x onerror="window.__qolxss=1">', y: 10, flags: 0, params: '' });
    evil.normal.enemies.push({ name: 'zombi<b>x</b>', x: 10, y: 10, flags: 0, params: '' });
    window.__qolxss = 0;
    await openProject(evil, null); await sleep(150);
    setLayer('gimmicks'); renderScript(); await sleep(50);
    const lastG = place().gimmicks[place().gimmicks.length - 1];
    ok('a level with markup in its data opens safely (numbers coerced, bad names left out)', !window.__qolxss && typeof lastG.x === 'number' &&
       !place().enemies.some((e) => /</.test(e.name)) && !document.querySelector('#script-tree img') && /left out/.test($('status').textContent),
       $('status').textContent);
    place().gimmicks.pop();
    const keepCustom = S.customTilesets, keepSet = $('t-set').value;
    window.__qolxss2 = 0;
    S.customTilesets = [{ name: 'evil_ts', tiles: '<img src=x onerror="window.__qolxss2=1">' }];
    tilesetChoices(); await sleep(80);
    ok('a shared tileset with markup in its info is listed safely', !window.__qolxss2 && !$('t-set').querySelector('img') &&
       /evil_ts \(0 tiles\)/.test($('t-set').innerHTML), $('t-set').innerHTML.slice(-200));
    S.customTilesets = keepCustom; tilesetChoices(); $('t-set').value = keepSet;
    const q0 = S.project;
    for (let x = 0; x < 60; x++) q0.hit[cell(x, 40)] = (q0.hit[cell(x, 40)] & 0xFF00) | 0x03;
    for (let x = 70; x < 90; x++) q0.hit[cell(x, 30)] = (q0.hit[cell(x, 30)] & 0xFF00) | 0x21;

    // ---- floor snap
    ok('floor: feet 1 px above the floor or platform under a point (as the game places its own)', floorTopAt(20 * CELL, 10 * CELL) === 40 * CELL - 1 && floorTopAt(80 * CELL, 5 * CELL) === 30 * CELL - 1);
    ok('floor: inside a floor stands on its top; nothing below gives nothing', floorTopAt(20 * CELL + 4, 40 * CELL + 8) === 40 * CELL - 1 && floorTopAt(100 * CELL, 5 * CELL) === null);
    ok('Test here puts players at the same height', floorBelow(20 * CELL, 10 * CELL) === 40 * CELL - 1);
    for (let y = 0; y < 3; y++) q0.hit[cell(100, y)] = (q0.hit[cell(100, y)] & 0xFF00) | 0x03;
    ok('a solid run up to the top edge is no floor (nothing stands on top of the level)', floorTopAt(100 * CELL + 4, 8) === null, floorTopAt(100 * CELL + 4, 8));
    for (let y = 0; y < 3; y++) q0.hit[cell(100, y)] = q0.hit[cell(100, y)] & 0xFF00;
    const tpl = S.index.enemies.find((e) => e.name === 'axe_am').template;
    S.pick = { kind: 'enemy', name: 'axe_am', template: tpl };
    setLayer('enemies'); setTool('enemy');
    await until(() => enemySprite('axe_am'));
    look(20 * CELL, 20 * CELL);
    let n0 = place().enemies.length;
    clickAt(20 * CELL, 10 * CELL); await sleep(30);
    const placed = place().enemies[n0];
    ok('a walking enemy lands with its feet on the floor below the click', placed && (placed.y & 0x3FFF) === 40 * CELL - 1, placed && (placed.y & 0x3FFF));
    clickAt(22 * CELL, 10 * CELL, { altKey: true }); await sleep(30);
    const free = place().enemies[n0 + 1];
    ok('Alt places it where clicked', free && Math.abs((free.y & 0x3FFF) - 10 * CELL) <= 1, free && (free.y & 0x3FFF));
    ok('flyers and hanging bats are not snapped; chests are', !snapsToFloor('enemy', 'armc02') && snapsToFloor('gimmick', 'treasureBox'));
    setTool('select'); S.sel = { kind: 'enemy', i: n0 }; showProps();
    $('p-name').value = 'axe_am!'; $('p-name').dispatchEvent(new Event('change')); await sleep(20);
    ok('the inspector refuses a name a level file can\'t hold', place().enemies[n0].name === 'axe_am' && /letters, digits/.test($('status').textContent),
       [place().enemies[n0].name, $('status').textContent]);
    S.sel = null; showProps(); setTool('enemy');

    // ---- placement preview
    const realDraw = vctx.drawImage;
    let ghosts = 0;
    vctx.drawImage = function (...a) { if (Math.abs(this.globalAlpha - 0.55) < 0.01) ghosts++; return realDraw.apply(this, a); };
    try { hover = { x: 30 * CELL, y: 10 * CELL }; drag = null; drawNow(); } finally { vctx.drawImage = realDraw; }
    ok('the picked enemy is drawn faintly under the cursor before clicking', ghosts >= 1, ghosts);

    // ---- several objects
    setTool('select');
    n0 = place().enemies.length;
    place().enemies.push(E('axe_am', 1200, 640), E('axe_am', 1300, 640), E('axe_am', 1400, 640));   // (clear of the ones placed above)
    S.sel = null; S.multi = [];
    for (const k of [0, 1, 2]) toggleMulti({ kind: 'enemy', i: n0 + k });
    ok('Shift-click selection: three objects, one inspector panel for all', S.multi.length === 3 && $('props').classList.contains('multi') &&
       /3 objects/.test($('props-kind').textContent), $('props-kind').textContent);
    const xs = () => [0, 1, 2].map((k) => place().enemies[n0 + k].x >> 1);
    key('ArrowRight', { code: 'ArrowRight' }); await sleep(20);
    ok('arrows nudge all of them', xs().join() === '1201,1301,1401', xs());
    await sleep(650);
    key('z', { ctrlKey: true }); await sleep(20);
    ok('one undo puts them all back', xs().join() === '1200,1300,1400', xs());
    for (const k of [0, 1, 2]) toggleMulti({ kind: 'enemy', i: n0 + k });
    $('p-multi').querySelector('[data-mcond="1"]').click(); await sleep(20);
    ok('the panel sets co-op for all', [0, 1, 2].every((k) => (place().enemies[n0 + k].y & 0xC000) === 0x4000));
    const before = place().enemies.length;
    key('d', { ctrlKey: true }); await sleep(20);
    ok('Ctrl+D duplicates all; the copies are selected', place().enemies.length === before + 3 && S.multi.length === 3 && S.multi.every((s) => s.i >= before));
    key('Delete', { code: 'Delete' }); await sleep(20);
    ok('Del deletes all of them', place().enemies.length === before && !S.multi.length);
    S.sel = null; S.multi = [];
    finishBox({ x0: 1150, y0: 560, x1: 1450, y1: 660 });
    ok('Shift-drag box selects what it touches', S.multi.length === 3 && S.multi.every((s) => s.kind === 'enemy' && s.i >= n0), S.multi);
    const e0 = place().enemies[n0], b0 = iconBox(entities().find((e) => e.kind === 'enemy' && e.i === n0));
    look(1300, 600);
    const cx0 = b0.x + b0.w / 2, cy0 = b0.y + b0.h / 2;
    mouseAt('mousedown', cx0, cy0, {}, view); mouseAt('mousemove', cx0 + 32, cy0, { altKey: true }); mouseAt('mouseup', cx0 + 32, cy0); await sleep(20);
    ok('dragging one of them moves them all', Math.abs((e0.x >> 1) - 1232) <= 1 && Math.abs((place().enemies[n0 + 2].x >> 1) - 1432) <= 1, xs());
    key('Escape', { code: 'Escape' });
    ok('Esc lets the selection go', !S.multi.length && !S.sel);

    // ---- Shift+F
    S.sel = { kind: 'enemy', i: n0 + 1 }; showProps(); setZoom(0.2, false); drawNow();
    key('F', { code: 'KeyF', shiftKey: true }); await sleep(20);
    const cxv = S.ox + view.width / S.zoom / 2;
    ok('Shift+F zooms to the selection', S.zoom > 0.2 && Math.abs(cxv - ((place().enemies[n0 + 1].x >> 1))) < 80, [S.zoom, cxv]);

    // ---- moving-floor stops on the map
    place().gimmicks.push({ name: 'moveFloor', x: 0, y: 0, flags: 0, params: wordsHex([3, 0, 1, 50, 0, 1000, 500, 1200, 500]) });
    const mi = place().gimmicks.length - 1, mfo = place().gimmicks[mi];
    setLayer('gimmicks'); setTool('select'); S.sel = { kind: 'gimmick', i: mi }; showProps();
    ok('a selected moving floor shows its stops and a "+" between them', routeHandles().length === 3 && routeHandles().filter((h) => h.add).length === 1);
    look(1100, 480);
    mouseAt('mousedown', 1100, 500, {}, view); mouseAt('mousemove', 1100, 400); mouseAt('mouseup', 1100, 400); await sleep(20);
    let pts = moveFloorPath(mfo).pts;
    ok('dragging the "+" adds a stop where it is dropped', pts.length === 3 && Math.abs(pts[1][0] - 1100) <= 1 && Math.abs(pts[1][1] - 400) <= 1, pts);
    clickAt(1200, 500, { altKey: true }); await sleep(20);
    pts = moveFloorPath(mfo).pts;
    ok('Alt-click removes a stop', pts.length === 2 && pts[1][0] === 1100, pts);
    clickAt(1100, 400, { altKey: true }); await sleep(20);
    ok('the last two stops stay', moveFloorPath(mfo).pts.length === 2);
    mouseAt('mousedown', 1000, 500, {}, view); mouseAt('mousemove', 960, 520, { shiftKey: true }); mouseAt('mouseup', 960, 520); await sleep(20);
    pts = moveFloorPath(mfo).pts;
    ok('dragging a stop moves it (Shift: 8 px steps)', pts[0][0] % 8 === 0 && pts[0][1] % 8 === 0 && Math.abs(pts[0][0] - 960) <= 4, pts);
    key('z', { ctrlKey: true }); await sleep(20);
    ok('undo puts the stop back', moveFloorPath(place().gimmicks[mi]).pts[0][0] === 1000, moveFloorPath(place().gimmicks[mi]).pts);

    // ---- stage-wide tray
    place().gimmicks.push({ name: 'cloud', x: 0, y: 0, flags: 0, params: '' });
    const ci = place().gimmicks.length - 1;
    S.sel = null; showProps(); drawNow(); await sleep(20);
    const trayBtn = $('tray-items').querySelector(`button[data-i="${ci}"]`);
    ok('a stage-wide gimmick is listed in the tray, not piled in the corner', !$('tray').classList.contains('hidden') && trayBtn &&
       !(hitTest({ x: 2, y: 2 }) || {}).tray);
    trayBtn.click(); await sleep(20);
    ok('clicking it in the tray selects it', S.sel && S.sel.kind === 'gimmick' && S.sel.i === ci);
    ok('the moving floor at 0,0 is drawn on its route, not in the tray', !inTray(place().gimmicks[mi]));

    // ---- recent brushes
    const mk = (w) => ({ w, h: 1, fg: new Uint32Array(w), bg: new Uint32Array(w), hit: new Uint16Array(w), useFg: true, useBg: false, useHit: false, from: 'tiles', source: 'stage00_00' });
    const b1 = mk(2), b2 = mk(3);
    S.recent = []; noteRecentBrush(b1); noteRecentBrush(b2);
    let thumbs = $('recent-brushes').querySelectorAll('canvas');
    ok('painted brushes are kept, newest first', thumbs.length === 2 && S.recent[0].brush === b2 && !$('recent-brushes').classList.contains('hidden'));
    thumbs[1].click(); await sleep(20);
    ok('clicking one makes it the brush again', S.brush === b1 && S.tool === 'stamp');
    setLayer('fg'); setTool('stamp'); look(50 * CELL, 20 * CELL);
    clickAt(50 * CELL + 4, 20 * CELL + 4); await sleep(20);
    ok('painting puts the brush first', S.recent[0].brush === b1);

    // ---- drafts (one per level; an offered one moves aside until it is answered, and later edits are kept meanwhile)
    for (const k of draftKeys()) localStorageRemove(k);
    const dk = draftKey(S.project);
    S.dirty = true; draftTick();
    const d = draftRead(dk);
    ok('an unsaved level is kept in the browser, under its own key', d && d.project && d.name === 'qol_test' && dk.startsWith('hod-draft:'));
    draftOffer();
    ok('the draft this session is writing is not offered back to it', !S.draftOffer && $('draft-bar').classList.contains('hidden'));
    S.draftOf = null;   // (as at the next start)
    draftOffer();
    const ak = S.draftOffer && S.draftOffer.key;
    ok('a kept draft is offered (non-blocking bar), moved to a key of its own', !$('draft-bar').classList.contains('hidden') &&
       /qol_test/.test($('draft-text').textContent) && ak && ak.startsWith(dk + '@') && !draftRead(dk) && !!draftRead(ak), ak);
    const keptEnemies = draftRead(ak).project.normal.enemies.length;
    place().enemies.push(E('axe_am', 600, 640)); draftTick();
    ok('while it is offered, later edits are kept too and the offered one stays as it was',
       draftRead(ak).project.normal.enemies.length === keptEnemies && draftRead(dk) && draftRead(dk).project.normal.enemies.length === keptEnemies + 1);
    $('draft-discard').click();
    ok('Discard forgets the offered one and keeps this session\'s', !draftRead(ak) && !!draftRead(dk) && $('draft-bar').classList.contains('hidden'));
    S.dirty = true; draftTick();
    const keptEnemies2 = draftRead(dk).project.normal.enemies.length;
    place().enemies.push(E('axe_am', 700, 640));
    localStorageSet('hod-draft:other_level', JSON.stringify({ v: 1, name: 'other_level', id: 'other_level', time: Date.now() - 1000, project: draftRead(dk).project }));
    S.draftOf = null;
    draftOffer();
    ok('the newest draft is offered first; the others wait', S.draftOffer && S.draftOffer.key.startsWith(dk + '@') && /1 more after/.test($('draft-text').textContent), $('draft-text').textContent);
    $('draft-restore').click(); await sleep(400);
    ok('Restore opens the kept level, marked unsaved, kept under the level\'s key again', place().enemies.length === keptEnemies2 && S.dirty &&
       !!draftRead(draftKey(S.project)) && !draftKeys().some((k) => /@\d+$/.test(k)), [place().enemies.length, keptEnemies2, draftKeys()]);
    localStorageRemove('hod-draft:other_level');
    S.dirty = false; draftTick();
    ok('a saved (clean) level drops the draft it wrote', !draftRead(draftKey(S.project)));
    S.dirty = true; draftTick();
    const hadDraft = !!draftRead(draftKey(S.project));
    confirmDiscard();   // (confirm answers yes in this test)
    ok('changes you agree to discard are not offered back at the next start', hadDraft && !draftRead(draftKey(S.project)));
    S.dirty = false;
    // round 3: a save under a new id drops the draft kept under the old one; Discard asks; an older draft says so
    localStorageSet('hod-draft:old_id_x', JSON.stringify({ v: 1, name: 'qol_test', id: 'old_id_x', time: Date.now(), project: serializeProject() }));
    S.draftOf = 'hod-draft:old_id_x'; draftClear();
    ok('a save that gave the level a new id drops the draft kept under the old one', !draftRead('hod-draft:old_id_x'));
    localStorageSet('hod-draft:older_lvl', JSON.stringify({ v: 1, name: 'older_lvl', id: 'older_lvl', time: Date.now() - 5000, project: serializeProject() }));
    S.draftOf = null; draftOffer();
    const ok3 = S.draftOffer && S.draftOffer.name === 'older_lvl';
    window.confirm = () => false;
    $('draft-discard').click();
    ok('Discard asks first (and No keeps the kept changes)', ok3 && S.draftOffer && !!draftRead(S.draftOffer.key) && !$('draft-bar').classList.contains('hidden'));
    S.projectSaved = Object.assign({}, S.projectSaved, { older_lvl: Date.now() }); draftText();
    ok('a draft older than its saved level says so', /saved after that/.test($('draft-text').textContent), $('draft-text').textContent);
    const projBefore = S.project;
    $('draft-restore').click(); await sleep(100);
    ok('Restore of an older draft asks first (No leaves everything as it was)', S.project === projBefore && !!S.draftOffer);
    window.confirm = () => true;
    $('draft-discard').click();
    delete S.projectSaved.older_lvl;
    ok('Discard with Yes forgets it', !draftKeys().some((k) => k.startsWith('hod-draft:older_lvl')) && $('draft-bar').classList.contains('hidden'));

    // ---- enemy flags keep all 32 bits through a reopen (Install packs them unsigned)
    const fl = JSON.parse(JSON.stringify(serializeProject()));
    fl.normal.enemies.push({ name: 'axe_am', x: 400, y: 640, flags: 3355443204, params: '0000000000000000' });
    await openProject(fl, null); await sleep(100);
    ok('enemy flags of 0x80000000 and more stay unsigned when a level opens', place().enemies[place().enemies.length - 1].flags === 3355443204,
       place().enemies[place().enemies.length - 1].flags);
    const nomode = JSON.parse(JSON.stringify(serializeProject())); delete nomode.normal; delete nomode.hard;
    await openProject(nomode, null); await sleep(100);
    ok('a level file without difficulties opens as an empty one', place() && Array.isArray(place().enemies) && !place().enemies.length);

    // ---- panel widths
    const mainEl = document.querySelector('main'), g = $('gutter-l'), gr = g.getBoundingClientRect();
    g.dispatchEvent(new MouseEvent('mousedown', { bubbles: true, button: 0, buttons: 1, clientX: gr.left + 3, clientY: gr.top + 50 }));
    window.dispatchEvent(new MouseEvent('mousemove', { bubbles: true, buttons: 1, clientX: gr.left + 103, clientY: gr.top + 50 }));
    window.dispatchEvent(new MouseEvent('mouseup', { bubbles: true, clientX: gr.left + 103, clientY: gr.top + 50 }));
    ok('dragging the panel edge widens it and remembers the width', mainEl.style.getPropertyValue('--lw') === '364px' &&
       JSON.parse(localStorageGet('hod-panels')).l === 364, mainEl.style.getPropertyValue('--lw'));
    g.dispatchEvent(new MouseEvent('dblclick', { bubbles: true }));
    ok('double-click puts the default width back', mainEl.style.getPropertyValue('--lw') === '264px');

    // ---- prefabs: following an edited definition, and lifting a background piece
    const q = S.project;   // (Restore above opened the kept copy: a new level object)
    const slot = tilesetIndex('stage00_00') + 1;
    const phys = new Array(64).fill(0); phys[5] = 3; phys[6] = 3; phys[7] = 3; phys[8] = 0x21; phys[9] = 3;
    tpPhysics = async () => phys;
    const pf = q.fg, ph = q.hit;
    const setPiece = () => {
      pf[cell(10, 50)] = tpCell(slot, 'fg', 5); pf[cell(11, 50)] = tpCell(slot, 'fg', 6); pf[cell(12, 50)] = tpCell(slot, 'fg', 42);
      ph[cell(10, 50)] = 0x04; ph[cell(11, 50)] = 3;   // a hand-painted hazard under the first tile; the second tile's own physics
      q.prefabs = [{ id: 'i1', key: 'stage00_00', prefab: 'pf1', version: 1, layer: 'fg', x: 10, y: 50, w: 2, h: 1, tiles: [5, 6] }];
    };
    setPiece();
    tpDefs = async () => [{ id: 'pf1', version: 2, layer: 'fg', w: 3, h: 1, tiles: [7, 8, 9], name: 'T' }];
    let snaps = 0;
    const r1 = await tpFollowDefs(['stage00_00'], () => snaps++);
    ok('prefab follow: a bigger definition that would cover other tiles lets the piece go, nothing painted over',
       r1.freed === 1 && !r1.updated && snaps === 1 && pf[cell(12, 50)] === tpCell(slot, 'fg', 42) && pf[cell(10, 50)] === tpCell(slot, 'fg', 5) &&
       !(q.prefabs || []).length, r1);
    setPiece();
    tpDefs = async () => [{ id: 'pf1', version: 2, layer: 'fg', w: 2, h: 1, tiles: [7, 8], name: 'T' }];
    snaps = 0;
    const r2 = await tpFollowDefs(['stage00_00'], () => snaps++);
    ok('prefab follow: same footprint takes the new tiles; hand-painted collision stays, tile physics follow',
       r2.updated === 1 && snaps === 1 && pf[cell(10, 50)] === tpCell(slot, 'fg', 7) && pf[cell(11, 50)] === tpCell(slot, 'fg', 8) &&
       (ph[cell(10, 50)] & 0xFF) === 0x04 && (ph[cell(11, 50)] & 0xFF) === 0x21 && q.prefabs[0].version === 2, [r2, ph[cell(10, 50)] & 0xFF, ph[cell(11, 50)] & 0xFF]);
    q.bg[cell(20, 50)] = tpCell(slot, 'bg', 5); q.bg[cell(21, 50)] = tpCell(slot, 'bg', 6);
    pf[cell(20, 50)] = tpCell(slot, 'fg', 42);   // a foreground floor over the background window's first cell
    ph[cell(20, 50)] = 3; ph[cell(21, 50)] = 3;
    TP.physNow.set('stage00_00|bg', phys);
    const held = tpLift({ id: 'b1', key: 'stage00_00', prefab: 'pfb', version: 1, layer: 'bg', x: 20, y: 50, w: 2, h: 1, tiles: [5, 6] });
    ok('background piece: lifting it leaves the foreground tile’s collision and takes its own', (ph[cell(20, 50)] & 0xFF) === 3 &&
       (ph[cell(21, 50)] & 0xFF) === 0 && held[0].coll === null && held[1].coll === 3);
    TP.physNow.delete('stage00_00|bg');
    pf[cell(30, 50)] = tpCell(slot, 'fg', 5);
    q.prefabs = [{ id: 'f1', key: 'stage00_00', prefab: 'x', version: 1, layer: 'fg', x: 30, y: 50, w: 1, h: 1, tiles: [5] }];
    setLayer('fg'); S.tpSel = 'f1'; setLayer('bg');
    ok('a prefab selected on one tile layer is let go on the other', S.tpSel === null);
    S.tpSel = 'f1';
    ok('Delete never removes a piece of the layer not shown', tpDelete() === false && q.prefabs.length === 1);
    S.tpSel = null;
    snapshot(); const nu = S.undo.length;
    drag = { move: true };
    key('z', { ctrlKey: true });
    ok('Ctrl+Z waits while something is being dragged', S.undo.length === nu);
    drag = null;
  } catch (e) { ok('exception', false, e.stack); }
  finally {
    tpDefs = realDefs; tpPhysics = realPhys;
    window.confirm = realConfirm;
    if (keepPanels === null) localStorageRemove('hod-panels'); else localStorageSet('hod-panels', keepPanels);
    for (const k of draftKeys()) localStorageRemove(k);
    for (const [k, v] of keepDrafts) if (v !== null) localStorageSet(k, v);
    S.multi = []; S.pick = null; drag = null;
    S.dirty = false;
  }
  return out;
})();
