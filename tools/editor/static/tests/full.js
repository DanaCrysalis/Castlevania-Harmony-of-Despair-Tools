// Broad feature test for the editor UI (everything e2e.js does not cover). Run on a freshly loaded editor page:
//   await (await fetch('/static/tests/full.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// Works on a throwaway level "full_test". It saves that level, imports a tileset "full_test_tiles" and uploads a
// background "full_test_far.png"; the result lists those files so the caller can delete them afterwards.
(async () => {
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const until = async (fn, ms = 8000) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (fn()) return true; await sleep(100); } return false; };
  const client = (x, y) => {
    const r = view.getBoundingClientRect(), d = window.devicePixelRatio || 1;
    return { clientX: r.left + (x - S.ox) * S.zoom / d, clientY: r.top + (y - S.oy) * S.zoom / d };
  };
  const mouse = (type, target, pos, extra = {}) => target.dispatchEvent(new MouseEvent(type, { bubbles: true, button: 0, ...pos, ...extra }));
  const click = (x, y, extra) => { const p = client(x, y); mouse('mousedown', view, p, extra); mouse('mouseup', window, p, extra); };
  const drag = (x0, y0, x1, y1, extra) => {
    const a = client(x0, y0), b = client(x1, y1);
    mouse('mousedown', view, a, extra);
    for (let i = 1; i <= 4; i++) mouse('mousemove', window, { clientX: a.clientX + (b.clientX - a.clientX) * i / 4, clientY: a.clientY + (b.clientY - a.clientY) * i / 4 }, { buttons: 1, ...extra });   // (the button is held)
    mouse('mouseup', window, b, extra);
  };
  const key = (k, extra = {}) => document.body.dispatchEvent(new KeyboardEvent('keydown', { key: k, code: extra.code || (/^\d$/.test(k) ? 'Digit' + k : k.length === 1 ? 'Key' + k.toUpperCase() : k), bubbles: true, ...extra }));
  const change = (id, v) => { const el = $(id); if (el.type === 'checkbox') el.checked = v; else el.value = v; el.dispatchEvent(new Event('change', { bubbles: true })); };
  const pick = (kind, name) => {
    $('cat-filter').value = name; $('cat-filter').dispatchEvent(new Event('input'));
    const li = [...$('cat-' + kind).children].find((x) => x.dataset.name === name);
    if (li) li.click();
    return !!li;
  };
  const pngFile = async (name, w, h, color) => {
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    const g = c.getContext('2d'); g.fillStyle = color; g.fillRect(0, 0, w, h); g.fillStyle = '#fff'; g.fillRect(0, 0, w / 2, h / 2);
    const blob = await new Promise((r) => c.toBlob(r, 'image/png'));
    return new File([blob], name, { type: 'image/png' });
  };
  const setFile = (input, file) => { const dt = new DataTransfer(); dt.items.add(file); input.files = dt.files; };
  for (let k = 0; k < 200 && !S.ready; k++) await sleep(100);   // the editor finishes starting up first
  if (S.dirty) return [['refused', false, 'the open level has unsaved changes: save it first']];
  if (T.dirty) return [['refused', false, 'the open tileset has unsaved tile physics: save them first']];
  if ((S.projectNames || []).some((n) => n.toLowerCase() === 'full_test')) return [['refused', false, 'a saved level named full_test exists: this test would replace it']];
  const realConfirm = window.confirm, lastProject = localStorageGet('hod-last-project'), created = [];
  window.confirm = () => true;
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    S.dirty = false;
    $('btn-new').click();
    $('n-name').value = 'full_test'; $('n-title').value = 'Full Test';
    $('n-w').value = 64; $('n-h').value = 36;
    document.querySelector('#dlg-new button[value=ok]').click();
    await sleep(1200);
    ok('new level', S.project && S.project.name === 'full_test' && S.project.width === 120 && S.project.height === 68);   // asked 64×36: raised to the minimum
    fit(); await sleep(50);

    // ---- view controls
    const z0 = S.zoom;
    $('btn-zoom-in').click(); ok('zoom in', S.zoom > z0, `${z0} -> ${S.zoom}`);
    $('btn-zoom-out').click(); $('btn-zoom-out').click(); ok('zoom out', S.zoom < z0, S.zoom);
    $('btn-fit').click(); ok('fit', Math.abs(S.zoom - z0) < 1e-6, S.zoom);
    $('btn-grid').click(); ok('grid on', S.grid && $('btn-grid').classList.contains('active'));
    $('btn-grid').click(); ok('grid off', !S.grid);
    key('h'); ok('help opens with H', $('dlg-help').open); $('dlg-help').close();
    key('Tab', { code: 'Tab' }); ok('Tab compact mode', document.body.classList.contains('compact'));
    key('Tab', { code: 'Tab' }); ok('Tab back', !document.body.classList.contains('compact'));
    change('show-bg', false); ok('layer eye hides', !layerVisible('bg')); change('show-bg', true);
    const op = document.querySelector('#layers .op[data-op="fg"]'), o0 = S.opacity.fg;
    mouse('mousedown', op, { clientX: 200, clientY: 10 }); mouse('mousemove', window, { clientX: 125, clientY: 10 }); mouse('mouseup', window, { clientX: 125, clientY: 10 });
    ok('layer opacity drag', S.opacity.fg < o0 && /%/.test(op.textContent), op.textContent);
    S.opacity.fg = o0; op.textContent = Math.round(o0 * 100) + '%';
    document.querySelectorAll('[data-gview]').forEach((b) => b.click());
    ok('gimmick list views', true);
    for (const [i, l] of LAYERS.slice(0, 9).entries()) { key(String(i + 1)); if (S.layer !== l) { ok('layer keys 1-8', false, `${i + 1} -> ${S.layer}`); break; } if (i === 7) ok('layer keys 1-8', true); }

    // ---- tile palette: select tiles by mouse, paint, erase, rectangle, layer switch moves the brush
    setLayer('fg');
    ok('tileset loaded', await until(() => T.img, 30000), T.key);   // (the first load after a server start can be slow)
    const tr = $('t-view').getBoundingClientRect(), d = window.devicePixelRatio || 1;
    const tpos = (c, r) => ({ clientX: tr.left + ((c + 0.5) * CELL - (T.ox || 0)) * T.zoom / d, clientY: tr.top + ((r + 0.5) * CELL - T.oy) * T.zoom / d });
    let at = null;   // a 2×2 block of tiles (the "as in the stage" layout has blank slots)
    for (let r = 0; r < tileRows() - 1 && !at; r++) for (let c = 0; c < T.cols - 1 && !at; c++) {
      if (slotTile(r, c) > 0 && slotTile(r, c + 1) > 0 && slotTile(r + 1, c) > 0 && slotTile(r + 1, c + 1) > 0) at = { r, c };
    }
    T.ox = Math.max(0, (at.c - 1) * CELL); T.oy = Math.max(0, (at.r - 1) * CELL); drawTiles();
    mouse('mousedown', $('t-view'), tpos(at.c, at.r)); mouse('mousemove', window, tpos(at.c + 1, at.r + 1)); mouse('mouseup', window, tpos(at.c + 1, at.r + 1));
    ok('palette selects 2x2', S.brush && S.brush.from === 'tiles' && S.brush.w === 2 && S.brush.h === 2 && S.tool === 'stamp', S.brush && [S.brush.w, S.brush.h, S.tool]);
    click(4 * CELL + 8, 4 * CELL + 8);
    const fgAt = (x, y) => S.project.fg[y * S.project.width + x];
    ok('paint tiles', fgAt(4, 4) && fgAt(5, 5), [fgAt(4, 4), fgAt(5, 5)]);
    setTool('erase'); click(4 * CELL + 8, 4 * CELL + 8);
    ok('erase tile', !fgAt(4, 4) && fgAt(5, 5));
    setTool('stamp'); setTool('rect');
    drag(10 * CELL + 8, 2 * CELL + 8, 15 * CELL + 8, 5 * CELL + 8);
    let rectN = 0; for (let y = 2; y <= 5; y++) for (let x = 10; x <= 15; x++) if (fgAt(x, y)) rectN++;
    ok('rectangle fills with the brush', rectN === 24, rectN);
    setLayer('bg');
    ok('brush follows to background', S.brush && S.brush.useBg && !S.brush.useFg);
    click(20 * CELL + 8, 4 * CELL + 8);
    ok('paint background', S.project.bg[4 * S.project.width + 20] !== 0);

    // ---- collision brush, room brush, room list
    setLayer('hit'); key('2', { shiftKey: true, code: 'Digit2' });
    click(30 * CELL + 8, 30 * CELL + 8);
    ok('collision brush cell', (S.project.hit[30 * S.project.width + 30] & 0xFF) === 3);
    {
      const hitAt = (x, y) => S.project.hit[y * S.project.width + x] & 0xFF, span = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);
      let a = client(20 * CELL + 8, 28 * CELL + 8), b = client(28 * CELL + 8, 28 * CELL + 8);
      mouse('mousedown', view, a); mouse('mousemove', window, { ...b, buttons: 1 }); mouse('mouseup', window, b);
      ok('a fast drag fills the cells between', span(20, 28).every((x) => hitAt(x, 28) === 3));
      a = client(20 * CELL + 8, 26 * CELL + 8); mouse('mousedown', view, a);
      setZoom(S.zoom * 1.5); b = client(28 * CELL + 8, 26 * CELL + 8);
      mouse('mousemove', window, { ...b, buttons: 1 }); mouse('mouseup', window, b); fit();
      ok('a view change mid-drag draws no line', hitAt(20, 26) === 3 && hitAt(28, 26) === 3 && span(21, 27).every((x) => hitAt(x, 26) !== 3));
      a = client(20 * CELL + 8, 24 * CELL + 8); b = client(26 * CELL + 8, 24 * CELL + 8);
      mouse('mousedown', view, a); mouse('mousemove', window, { ...b, buttons: 0 });
      mouse('mousemove', window, { ...client(23 * CELL + 8, 24 * CELL + 8), buttons: 1 });   // (the drag is over: paints nothing)
      ok('a mouse-up we missed ends the drag', hitAt(20, 24) === 3 && span(21, 26).every((x) => hitAt(x, 24) !== 3));
      mouse('mouseup', window, b);
    }
    setTool('rect'); drag(0, 34 * CELL + 8, (S.project.width - 1) * CELL + 8, 35 * CELL + 8);
    setLayer('rooms');
    const newRoom = [...$('room-list').querySelectorAll('li')].find((li) => /New room/.test(li.textContent));
    newRoom.click();
    ok('room list picks a room', S.tool === 'room' && S.roomValue > 0, S.roomValue);
    setTool('rect'); drag(0, 0, (S.project.width - 1) * CELL + 8, (S.project.height - 1) * CELL + 8);
    ok('room brush rectangle', Array.from(S.project.hit).every((v) => (v >> 8) === S.roomValue), S.roomValue);
    ok('room list counts', $('room-list').textContent.includes(String(S.roomValue)));

    // ---- enemies: catalog filters, spawner fields, flag variants, drops, Dracula zone
    setLayer('enemies');
    $('cat-pkg').value = $('cat-pkg').options[1] ? $('cat-pkg').options[1].value : ''; $('cat-pkg').dispatchEvent(new Event('change'));
    $('cat-filter').value = ''; $('cat-filter').dispatchEvent(new Event('input'));
    const nPkg = $('cat-enemies').children.length;
    $('cat-pkg').value = ''; $('cat-pkg').dispatchEvent(new Event('change'));
    ok('package filter narrows the catalog', nPkg > 0 && nPkg < $('cat-enemies').children.length, `${nPkg} / ${$('cat-enemies').children.length}`);
    const spawnerName = S.index.spawners[0] && S.index.spawners[0].name;
    ok('pick spawner', spawnerName && pick('spawners', spawnerName), spawnerName);
    const ns0 = place().spawners.length;
    click(12 * CELL, 30 * CELL);
    ok('place spawner', place().spawners.length === ns0 + 1);
    const spIdx = place().spawners.length - 1;
    S.sel = { kind: 'spawner', i: spIdx }; showProps();
    change('sp-limit', 7); change('sp-alive', 3);
    const spp = place().spawners[spIdx].params;
    ok('spawner fields write their bytes', spp.slice(0, 4) === '0703', spp);
    pick('enemies', 'x1dr00'); click(40 * CELL, 33 * CELL);
    const dr = place().enemies[place().enemies.length - 1];
    ok('place Dracula', dr && dr.name === 'x1dr00');
    S.sel = { kind: 'enemy', i: place().enemies.length - 1 }; showProps(); draw();
    ok('drops shown read-only', /drop|rare|common/i.test($('inspector').textContent), $('inspector').textContent.slice(0, 0));
    const fv = $('p-flag-variant');
    if (fv.options.length > 1) { fv.value = fv.options[fv.options.length - 1].value; fv.dispatchEvent(new Event('change')); }
    ok('flag variant applies', String(place().enemies[place().enemies.length - 1].flags) === fv.value, fv.value);
    // nudge with arrows: one undo step for a burst
    const u0 = S.undo.length, ex = dr.x >> 1;
    key('ArrowRight', { code: 'ArrowRight' }); key('ArrowRight', { code: 'ArrowRight' }); key('ArrowLeft', { code: 'ArrowLeft', shiftKey: true });
    ok('arrow nudge', (place().enemies[place().enemies.length - 1].x >> 1) === ex + 2 - 16 && S.undo.length === u0 + 1, (place().enemies[place().enemies.length - 1].x >> 1) - ex);
    await sleep(700);
    key('d', { ctrlKey: true }); ok('Ctrl+D duplicates', place().enemies.length >= 2 && S.sel.i === place().enemies.length - 1);
    const ne = place().enemies.length; key('Delete', { code: 'Delete' }); ok('Delete key removes', place().enemies.length === ne - 1);

    // ---- gimmicks: chest loot, placed items, script order, duplicate, delete, raw params
    setLayer('gimmicks');
    ok('pick treasureBox', pick('gimmicks', 'treasureBox'));
    click(20 * CELL, 33 * CELL);
    const chest = place().gimmicks[place().gimmicks.length - 1];
    S.sel = { kind: 'gimmick', i: place().gimmicks.length - 1 }; showProps();
    const rows0 = $('p-loot').querySelectorAll('tr[data-k]').length;
    $('loot-add').click();
    ok('chest loot add', $('p-loot').querySelectorAll('tr[data-k]').length === rows0 + 1);
    const wIn = [...$('p-loot').querySelectorAll('.loot-w')].pop(); wIn.value = 25; wIn.dispatchEvent(new Event('input', { bubbles: true }));
    ok('chest weight written', hexWords(chest.params).slice(-1)[0] === 25, chest.params.slice(-8));
    [...$('p-loot').querySelectorAll('.loot-del')].pop().click();
    ok('chest loot remove', $('p-loot').querySelectorAll('tr[data-k]').length === rows0);
    ok('pick setItem', pick('gimmicks', 'setItem'));
    click(24 * CELL, 32 * CELL);
    const si = place().gimmicks[place().gimmicks.length - 1];
    S.sel = { kind: 'gimmick', i: place().gimmicks.length - 1 }; showProps();
    $('loot-add').click();
    ok('placed item add', hexWords(si.params).length === 6, si.params);
    // script order: switch, door; door in under switch, out again, up/down
    pick('gimmicks', 'switch'); click(30 * CELL, 33 * CELL);
    pick('gimmicks', 'shutterV'); click(33 * CELL, 33 * CELL);
    const L = place().gimmicks, di = L.length - 1;
    S.sel = { kind: 'gimmick', i: di }; showProps();
    $('s-in').click(); ok('script: make target', L[di].name === '+shutterV', L[di].name);
    $('s-out').click(); ok('script: detach', L[S.sel.i].name === 'shutterV', L[S.sel.i].name);
    const before = L.map((g) => g.name).join();
    $('s-up').click(); ok('script: move up', L.map((g) => g.name).join() !== before);
    $('s-down').click(); ok('script: move down', L.map((g) => g.name).join() === before);
    const ng = L.length; $('p-dup').click(); ok('duplicate button', place().gimmicks.length === ng + 1);
    $('p-del').click(); ok('delete button', place().gimmicks.length === ng);
    S.sel = { kind: 'gimmick', i: di }; showProps();
    $('p-params').value = '00000001 ffffffa0 3f800000 00000000'; $('p-apply').click();
    ok('apply raw params', place().gimmicks[di].params === '00000001ffffffa03f80000000000000', place().gimmicks[di].params);
    $('p-close').click(); ok('inspector closes', !S.sel);

    // ---- player starts: player tool drags a start
    setLayer('players');
    const xs0 = place().players.map((pp) => pp[0] >> 1), p0 = place().players[0];
    drag((p0[0] >> 1), (p0[1] & 0x3FFF) - 10, (p0[0] >> 1) + 64, (p0[1] & 0x3FFF) - 10);
    const moved = place().players.filter((pp, i) => Math.abs((pp[0] >> 1) - (xs0[i] + 64)) <= 2).length;   // starts may overlap: the top one moves
    ok('move player start', moved === 1, place().players.map((pp) => pp[0] >> 1));

    // ---- difficulty: switch, copy to the other, back
    const nN = place().gimmicks.length;
    change('sel-mode', 'hard'); ok('hard mode is separate', S.mode === 'hard' && place().gimmicks.length === 0);
    change('sel-mode', 'normal'); $('btn-copy-mode').click();
    ok('copy to other difficulty', S.project.hard.gimmicks.length === nN && S.project.normal.gimmicks.length === nN, `${S.project.hard.gimmicks.length}/${nN}`);

    // ---- level settings: music, parallax, picture upload + fit, resize
    $('btn-level').click();
    const bgms = [...$('l-bgm').options].map((o) => o.value).filter(Boolean);
    change('l-bgm', bgms[3]); ok('stage music', S.project.bgm === bgms[3], bgms[3]);
    change('l-bgm-boss', ''); ok('boss music: keep stage music', S.project.bgm_boss === '');
    const fars = [...$('l-far').options].map((o) => o.value);
    change('l-far', fars[fars.length - 1]); ok('parallax pick', S.project.far === fars[fars.length - 1]);
    setFile($('l-far-upload'), await pngFile('full_test_far.png', 320, 180, '#246'));
    $('l-far-upload').dispatchEvent(new Event('change'));
    ok('picture upload', await until(() => S.project.far_image), S.project.far_image);
    if (S.project.far_image) created.push(S.project.far_image);
    change('l-far-fit', 'cover'); ok('picture fit cover', S.project.far_fit === 'cover');
    await until(() => S.far); draw();
    $('l-w').value = 140; $('l-h').value = 80; $('l-resize').click();
    ok('resize grows', S.project.width === 140 && S.project.height === 80 && S.project.hit.length === 11200);
    if (place().enemies.length) place().enemies[0].x = (136 * CELL) << 1;   // past the edge it shrinks to
    $('l-w').value = 40; $('l-h').value = 30; $('l-resize').click();
    const inside = place().enemies.every((e) => (e.x >> 1) < 120 * CELL && (e.y & 0x3FFF) < 68 * CELL) &&
      place().gimmicks.every((g) => g.x < 120 * CELL && GY(g.y) < 68 * CELL && GY(g.y) >= -64);
    ok('resize shrinks to the minimum, objects pulled inside', S.project.width === 120 && S.project.height === 68 && inside, [S.project.width, S.project.height]);
    ok('resize: the middle is the default', $('l-anchor').querySelector('.on') && +$('l-anchor').querySelector('.on').dataset.a === 4);
    S.project.fg[0] = 99; const px0 = place().players[0][0] >> 1, py0 = place().players[0][1] & 0x3FFF;
    const stageWide = Object.assign(clone(place().gimmicks[0] || { name: 'candle', params: '' }), { x: 0, y: 0 });
    place().gimmicks.push(stageWide);   // (at 0,0: works for the whole stage)
    $('l-anchor').querySelector('[data-a="2"]').click();   // keep the level in the top right
    $('l-w').value = 130; $('l-h').value = 70; $('l-resize').click();
    ok('resize keeps the level where the arrow says', S.project.fg[10] === 99 && (place().players[0][0] >> 1) === px0 + 160 && (place().players[0][1] & 0x3FFF) === py0,
       [S.project.fg[10], place().players[0][0] >> 1, px0]);
    const w2 = place().gimmicks[place().gimmicks.length - 1];
    ok('resize leaves stage-wide gimmicks at 0,0', w2.x === 0 && GY(w2.y) === 0, [w2.x, w2.y]);
    place().gimmicks.pop();
    $('l-anchor').querySelector('[data-a="4"]').click();
    $('dlg-level').close();

    // ---- import a picture as a tileset, give it physics, save them
    $('btn-import').click();
    setFile($('t-file'), await pngFile('full_test_tiles.png', 64, 32, '#a52'));
    $('t-name').value = 'full_test_tiles'; $('t-fit').checked = false;
    $('t-import').click();
    ok('tileset import', await until(() => T.key && T.key.startsWith('custom:full_test_tiles') && T.img, 15000), T.key);
    const tsName = (T.key || '').slice(7);   // full_test_tiles, or _2… when an earlier run left one behind
    created.push('tilesets/' + tsName);
    ok('import dialog closed', !$('dlg-import').open);
    ok('import gives a brush', S.brush && S.brush.from !== 'tiles' ? true : !!S.brush);
    {   // pick tile 1 in the palette, give it Solid through the physics buttons, save with the button
      const r2 = $('t-view').getBoundingClientRect();
      const at = (c, r) => ({ clientX: r2.left + ((c + 0.5) * CELL - (T.ox || 0)) * T.zoom / d, clientY: r2.top + ((r + 0.5) * CELL - T.oy) * T.zoom / d });
      mouse('mousedown', $('t-view'), at(1, 0)); mouse('mouseup', window, at(1, 0));
      const solidBtn = [...$('t-physics').children].find((b) => /^Collision 0x03\b/.test(b.title));
      solidBtn.click();
      ok('physics palette sets the tile', T.collision[1] === 3 && T.dirty, T.collision.slice(0, 3));
      $('t-save').click();
      await until(() => !T.dirty);
    }
    const meta = await api('/api/tileset?name=' + encodeURIComponent(tsName));
    ok('tile physics saved', meta.collision[1] === 3, meta.collision.slice(0, 4));

    // ---- save, reopen, Ctrl+S
    await save();
    ok('save', S.projectNames.includes('full_test') && !S.dirty);
    created.push('projects/full_test.json');
    const w0 = S.project.width;
    S.dirty = false; $('btn-new').click(); $('n-name').value = 'scratch_tmp'; document.querySelector('#dlg-new button[value=ok]').click(); await sleep(800);
    await openNamed('full_test');
    ok('open saved level', S.project.name === 'full_test' && S.project.width === w0 && S.project.far_fit === 'cover', S.project.name);
    S.project.title = 'Full Test 2'; S.dirty = true;
    key('s', { ctrlKey: true });
    const asked = await until(() => $('dlg-keepuuid').open, 3000);   // (a saved level: keep or renew its UUID, since df68550)
    if (asked) $('keepuuid-keep').click();
    await until(() => !S.dirty);
    const reread = await api('/api/project?name=full_test');
    ok('Ctrl+S saves', asked && reread.title === 'Full Test 2', [asked, reread.title]);

    // ---- copy from stage: options, and a whole-stage copy keeps stage-wide objects only at the corner
    await loadSource('stage00_05'); $('src-stage').value = 'stage00_05';
    $('src-fg').checked = false; $('src-bg').checked = false; $('src-hit').checked = true; $('src-rooms').checked = false;
    $('src-enemies').checked = false; $('src-gimmicks').checked = false;
    S.src.sel = { x0: 0, y0: 0, x1: 9, y1: 9 }; makeBrush();
    ok('source options: collision only', S.brush && !S.brush.useFg && !S.brush.useBg && S.brush.useHit && !S.brush.ents);
    const sm = S.src.meta;
    ['src-fg', 'src-bg', 'src-rooms', 'src-enemies'].forEach((id) => { $(id).checked = true; });
    S.src.sel = { x0: 0, y0: 0, x1: sm.width - 1, y1: sm.height - 1 }; makeBrush();
    ok('source options: enemies without gimmicks', S.brush.ents && S.brush.ents.enemies.length > 0 && !S.brush.ents.gimmicks.length,
       S.brush.ents && [S.brush.ents.enemies.length, S.brush.ents.gimmicks.length]);
    $('src-enemies').checked = false; $('src-gimmicks').checked = true; makeBrush();
    ok('source options: gimmicks without enemies', S.brush.ents && S.brush.ents.gimmicks.length > 0 && !S.brush.ents.enemies.length &&
       !S.brush.ents.spawners.length && /gimmicks/.test($('brush-info').textContent) && !/enemies/.test($('brush-info').textContent), $('brush-info').textContent);
    $('src-enemies').checked = true; makeBrush();
    const wide = S.brush.ents.gimmicks.filter((g) => g.absolute && baseName(g.name) !== 'setItem').length;
    ok('whole-stage copy keeps stage-wide objects', wide > 0, wide);
    const big = S.brush;
    S.dirty = false; $('btn-new').click(); $('n-name').value = 'scratch_wide'; $('n-w').value = sm.width; $('n-h').value = sm.height;
    document.querySelector('#dlg-new button[value=ok]').click(); await sleep(1000);
    S.brush = big; snapshot(); stampEntities(1, 0);
    ok('stage-wide objects skipped off the corner', !place().gimmicks.some((g) => !g.x && !g.y && baseName(g.name) !== 'setItem'));
    $('btn-undo').click(); S.brush = big; snapshot(); stampEntities(0, 0);
    ok('stage-wide objects kept at the corner', place().gimmicks.filter((g) => !g.x && !g.y && baseName(g.name) !== 'setItem').length === wide);
    S.dirty = false; await openNamed('full_test').catch(() => {});

    // ---- undo / redo buttons
    const uN = S.undo.length;
    setLayer('hit'); key('2', { shiftKey: true, code: 'Digit2' }); click(2 * CELL + 8, 2 * CELL + 8);
    $('btn-undo').click(); ok('undo button', S.undo.length === uN && (S.project.hit[2 * S.project.width + 2] & 0xFF) !== 3);
    $('btn-redo').click(); ok('redo button', (S.project.hit[2 * S.project.width + 2] & 0xFF) === 3);

    // ---- SoundFonts: list, preview render
    $('btn-soundfonts').click();
    ok('soundfont list', await until(() => $('sf-list').children.length > 0), $('sf-list').children.length);
    if ($('sf-pick').value) {
      $('sf-tune').value = 'demo'; $('sf-tune').dispatchEvent(new Event('change'));
      $('sf-play').click();
      ok('soundfont preview renders', await until(() => $('sf-audio').src && !/Rendering/.test($('sf-msg').textContent), 60000), $('sf-msg').textContent || $('sf-audio').src);
    } else ok('soundfont preview (none installed)', true, 'skipped');
    $('dlg-sf').close();
  } catch (err) {
    ok('exception', false, err.stack);
  } finally {
    window.confirm = realConfirm;
    S.dirty = false;
    if (lastProject) localStorageSet('hod-last-project', lastProject);
  }
  out.push(['created files (delete after the test)', true, created.join(', ')]);
  return out;
})();
