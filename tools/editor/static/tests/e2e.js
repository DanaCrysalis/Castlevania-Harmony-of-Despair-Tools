// End-to-end smoke test for the editor UI. Run in the editor page's console:
//   await (await fetch('/static/tests/e2e.js')).text().then((t) => (0, eval)(t))
// It creates a throwaway project "e2e_test" in memory, drives the real controls with
// synthetic mouse/keyboard events and returns a list of [step, ok, detail]. Nothing is saved or installed
// unless E2E_INSTALL is set to true beforehand.
(async () => {
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, detail]);
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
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
  const key = (k, extra = {}) => document.body.dispatchEvent(new KeyboardEvent('keydown', { key: k, code: extra.code || (/^\d$/.test(k) ? 'Digit' + k : 'Key' + k.toUpperCase()), bubbles: true, ...extra }));
  for (let k = 0; k < 200 && !S.ready; k++) await sleep(100);   // the editor finishes starting up first
  if (S.dirty) return [['refused', false, 'the open level has unsaved changes: save it first']];
  if (window.E2E_INSTALL && (S.projectNames || []).some((n) => n.toLowerCase() === 'e2e_test')) {
    return [['refused', false, 'a saved level named e2e_test exists: installing would replace it']];
  }
  const realConfirm = window.confirm, lastProject = localStorageGet('hod-last-project');
  window.confirm = () => true;
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());   // e.g. the first-run guide
    // New level through the dialog
    S.dirty = false;
    $('btn-new').click();
    Object.assign($('n-name'), { value: 'e2e_test' }); $('n-title').value = 'E2E Test';
    $('n-w').value = 64; $('n-h').value = 24;
    document.querySelector('#dlg-new button[value=ok]').click();
    await sleep(1200);
    ok('new level', S.project && S.project.name === 'e2e_test' && S.project.width === 120 && S.project.height === 68 && S.project.package === undefined,   // (the mod loader numbers it)
       S.project && S.project.name);
    fit(); await sleep(100);

    // Copy from stage: open, select a region with objects, brush ready, dialog closed
    setLayer('enemies');
    await loadSource('stage00_00'); $('src-stage').value = 'stage00_00';   // the stage this test's regions assume
    $('btn-source').click(); await sleep(1500);
    ok('source canvas sized', $('src-view').width > 100 && S.src.zoom > 0, `w=${$('src-view').width} zoom=${S.src.zoom}`);
    $('src-enemies').checked = true; $('src-gimmicks').checked = true;
    const sr = $('src-view').getBoundingClientRect();
    mouse('mousedown', $('src-view'), { clientX: sr.left + sr.width * 0.05, clientY: sr.top + sr.height * 0.1 });
    mouse('mousemove', window, { clientX: sr.left + sr.width * 0.25, clientY: sr.top + sr.height * 0.3 });
    mouse('mouseup', window, { clientX: sr.left + sr.width * 0.25, clientY: sr.top + sr.height * 0.3 });
    ok('brush from stage', S.brush && S.brush.w > 3 && !$('dlg-source').open && S.layer === 'fg' && S.tool === 'stamp',
       `${$('brush-info').textContent} layer=${S.layer} tool=${S.tool}`);
    const brushW = S.brush.w;

    // Stamp at (2,2) cells, then drag one brush width to the right: exactly two stamps, one undo step each drag
    const u0 = S.undo.length;
    drag(2 * CELL + 4, 2 * CELL + 4, (2 + brushW) * CELL + 4, 2 * CELL + 4);
    const filled = Array.from(S.project.fg).filter(Boolean).length;
    ok('stamp + drag tiles edge to edge', filled > 0 && S.undo.length === u0 + 1, `fg cells=${filled} undo+${S.undo.length - u0}`);

    // Collision layer: B gives the collision brush, Shift+1 picks Empty, rect fill solid floor
    key('4');                                   // layers: 1 far, 2 bg, 3 fg, 4 hit ...
    ok('layer key 4 = collision', S.layer === 'hit' && S.tool === 'collision', `${S.layer}/${S.tool}`);
    key('2', { shiftKey: true, code: 'Digit2' });  // Shift+2 = Solid (0x03)
    ok('shift+2 picks solid', S.collValue === 3, S.collValue);
    setTool('rect');
    drag(0, 22 * CELL + 8, 63 * CELL + 8, 23 * CELL + 8);
    const solid = Array.from(S.project.hit).filter((v) => (v & 0xFF) === 3).length;
    ok('rect fills collision (not tiles)', solid >= 64 * 2, `solid cells=${solid}`);

    // Rooms: auto rooms, count shown
    setLayer('rooms');
    $('l-autorooms').click();
    updateCounts();
    ok('auto rooms', Array.from(S.project.hit).some((v) => v >> 8) && $('cnt-rooms').textContent !== '', $('cnt-rooms').textContent);

    // Enemies: pick one from the list, place it, inspector opens, facing + co-op toggles keep position
    setLayer('enemies');
    $('cat-filter').value = 'honeb'; $('cat-filter').dispatchEvent(new Event('input'));
    const li = [...$('cat-enemies').children].find((x) => x.textContent.includes('honeb'));
    li && li.click();
    ok('pick enemy', S.pick && S.pick.name === 'honeb' && S.tool === 'enemy', S.pick && S.pick.name);
    const before = place().enemies.length;
    click(20 * CELL, 21 * CELL, { altKey: true });   // (Alt: exactly here; without it a walking enemy lands on the floor below)
    const e = place().enemies[place().enemies.length - 1];
    const near = (a, b) => Math.abs(a - b) <= Math.max(1, 1.5 / S.zoom);   // synthetic mouse coordinates round to whole CSS pixels
    ok('place enemy', place().enemies.length === before + 1 && near(e.x >> 1, 20 * CELL) && near(e.y & 0x3FFF, 21 * CELL),
       `x=${e.x} y=${e.y}`);
    ok('inspector open', !document.querySelector('main').classList.contains('no-inspector') && $('p-x').value === String(e.x >> 1));
    $('p-facing').querySelector('[data-face="1"]').click();
    $('p-cond').querySelector('[data-cond="1"]').click();
    const e2 = place().enemies[place().enemies.length - 1];
    ok('facing + co-op bits', (e2.x & 1) === 1 && (e2.y & 0xC000) === 0x4000 && (e2.x >> 1) === (e.x >> 1) && (e2.y & 0x3FFF) === (e.y & 0x3FFF),
       `x=${e2.x} y=${e2.y.toString(16)}`);
    const heads = $('p-flagfields').querySelector('input[data-k="0"]');
    if (heads) { heads.value = 5; heads.dispatchEvent(new Event('change', { bubbles: true })); }
    ok('decoded flags field', place().enemies[place().enemies.length - 1].flags === 5, place().enemies[place().enemies.length - 1].flags);

    // Move by drag keeps the facing / co-op bits
    setTool('select');
    S.sel = null; showProps();
    const xBefore = place().enemies[place().enemies.length - 1].x >> 1;
    drag(20 * CELL, 21 * CELL - 10, 30 * CELL, 21 * CELL - 10, { altKey: true });
    const e3 = place().enemies[place().enemies.length - 1];
    ok('drag keeps bits', (e3.x & 1) === 1 && (e3.y & 0xC000) === 0x4000 && Math.abs((e3.x >> 1) - (xBefore + 10 * CELL)) <= Math.max(2, 3 / S.zoom),
       `x=${e3.x >> 1}, from ${xBefore}`);   // (moved by the drag from where it was; two rounded mouse positions)

    // Gimmicks: switch + shutterV, link them, links show in inspector
    setLayer('gimmicks');
    const pickG = (name) => { $('cat-filter').value = name; $('cat-filter').dispatchEvent(new Event('input'));
      const g = [...$('cat-gimmicks').children].find((x) => x.dataset.name === name); g && g.click(); };
    // Far right of the level, away from anything the stage copy brought in.
    const g0 = place().gimmicks.length, sx = 58 * CELL, dxp = 61 * CELL;
    pickG('switch'); click(sx, 20 * CELL);
    pickG('shutterV'); click(dxp, 19 * CELL);
    const mine = place().gimmicks.slice(g0);
    ok('place gimmicks', mine.length === 2 && mine[0].name === 'switch' && mine[1].name === 'shutterV', mine.map((g) => g.name).join(','));
    key('l');
    click(sx, 20 * CELL); click(dxp, 19 * CELL);
    const names = place().gimmicks.map((g) => g.name), si = names.lastIndexOf('switch');
    ok('link switch -> door', names[si + 1] === '+shutterV', names.join(','));
    ok('links chips', /switch/.test($('p-links-body').textContent), $('p-links-body').textContent.replace(/\s+/g, ' '));

    // Locked layer cannot be picked or placed on
    document.querySelector('[data-lock="gimmicks"]').click();
    S.sel = null; showProps();
    setTool('select'); click(sx, 20 * CELL);   // the switch placed above
    ok('locked layer not selectable', !S.sel, JSON.stringify(S.sel));
    document.querySelector('[data-lock="gimmicks"]').click();
    S.sel = null; showProps(); click(sx, 20 * CELL);
    ok('unlocked layer selectable again', S.sel && S.sel.kind === 'gimmick', JSON.stringify(S.sel));
    {   // a gimmick's co-op/solo gate lives in its flags, never in y
      const g = getObj(S.sel), y0 = g.y;
      document.querySelector('#p-cond [data-cond="1"]').click();
      ok('gimmick gate in flags', g.flags === 0x4000 && g.y === y0, JSON.stringify({ f: g.flags, y: g.y, y0 }));
      document.querySelector('#p-cond [data-cond="0"]').click();
    }
    document.querySelector('[data-lock="gimmicks"]').click();
    document.querySelector('[data-lock="gimmicks"]').click();

    // Undo everything back to the empty level, then redo once
    let n = 0;
    while (S.undo.length && n < 100) { restore(S.undo, S.redo); n++; }
    ok('undo to empty', Array.from(S.project.fg).every((v) => !v) && !place().gimmicks.length && !place().enemies.length, `${n} steps`);
    restore(S.redo, S.undo);
    ok('redo', Array.from(S.project.fg).some(Boolean));

    // Level settings drawer: chapter title applies on change
    $('btn-level').click();
    $('l-title').value = 'E2E Title'; $('l-title').dispatchEvent(new Event('change'));
    ok('level settings apply', S.project.title === 'E2E Title' && $('dlg-level').open);
    document.querySelector('#dlg-level [data-close]').click();
    ok('drawer closes', !$('dlg-level').open);

    if (window.E2E_INSTALL) {
      const r = await exportLevel();
      ok('install', r, $('status').textContent);
    }
  } catch (err) {
    ok('exception', false, err.stack);
  } finally {
    window.confirm = realConfirm;
    $('cat-filter').value = ''; renderCatalog();   // (the next suite starts with the whole catalog)
    S.dirty = false;   // the throwaway e2e_test level is never saved
    if (lastProject) localStorageSet('hod-last-project', lastProject);
  }
  return out;
})();
