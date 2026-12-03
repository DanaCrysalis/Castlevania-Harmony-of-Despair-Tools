// The level's own hidden/breakable wall pictures (editor.js ownWalls / wpOpen / wpSave / the Own picture field,
// hodlib/ownwalls.py): a wall gets the Own picture control; the painter copies an area of the map, paints with the
// palette's brush and saves the picture as the level's own (an asset in projects/assets); the wall then uses it (picture
// pack -1, picture n) and is drawn with it; the level becomes format 7; a wall pointing at a picture the level does not
// have is an error in the level check; "none" puts the game's picture back; undo takes a saved picture away again.
// Run on an editor page:
//   await (await fetch('/static/tests/ownwalls.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// It works on the suites' test level and saves nothing (pictures it saves stay in projects/assets as zz_suite_*).
(async () => {
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const until = async (f, ms = 8000) => { for (let t = 0; t < ms && !f(); t += 50) await sleep(50); return f(); };
  const brushWas = S.brush;
  let gWas = null, ownWas;
  try {
    {   // (always the suites' test level: never the player's own)
      const LEVEL = await (await fetch('/static/tests/testlevel.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t));
      S.dirty = false; S.edits = 0;
      const sel = $('sel-project'); sel.value = LEVEL; await openNamed(LEVEL);   // (awaited: the page may have opened it already)
      await until(() => S.project && S.project.name === LEVEL, 20000);
      if (!S.project || S.project.name !== LEVEL) throw new Error('the test level did not open');
    }
    const nameWas = S.project.name;
    S.project.name = 'zz_suite_ow';   // (the saved pictures' file names start with it)
    gWas = place().gimmicks.slice(); ownWas = S.project.own_walls;
    delete S.project.own_walls;
    place().gimmicks.push({ name: 'eraseWall', x: 640, y: 480, params: wordsHex([0, 0]), mid: '00000000000000000000', flags: 0 });
    const i = place().gimmicks.length - 1, o = place().gimmicks[i];
    setLayer('gimmicks'); S.sel = { kind: 'gimmick', i }; showProps(); await sleep(100);
    ok('a hidden wall has the Own picture control (none chosen, Paint new and Upload)', document.querySelector('#p-gfields select[data-ownpic]') &&
       document.querySelector('#p-gfields select[data-ownpic]').value === '-1' && document.querySelector('#p-gfields [data-ownpaint="new"]') && document.querySelector('#p-gfields [data-ownupload]'));
    document.querySelector('#p-gfields [data-ownpaint="new"]').click(); await sleep(100);
    ok('Paint new opens the painter beside the map (not modal: the palette stays usable)', $('dlg-wallpaint').open && !$('dlg-wallpaint').matches(':modal'));
    $('wp-from-map').click();
    wpPickAt({ x: 20 * CELL + 2, y: 20 * CELL + 2 }); wpPickAt({ x: 25 * CELL + 2, y: 23 * CELL + 2 });
    const p = S.project, cellAt = (layer, x, y) => p[layer][y * p.width + x] >>> 0;
    ok('Copy from map: the two corners give a 6 × 4 cell picture with both layers of the map', WP.w === 6 && WP.h === 4 &&
       (WP.fg[0] >>> 0) === cellAt('fg', 20, 20) && (WP.bg[5] >>> 0) === cellAt('bg', 25, 20), [WP.w, WP.h]);
    S.brush = { w: 1, h: 1, fg: new Uint32Array([(1 << 24) | 7]), bg: new Uint32Array(1), useFg: true, useBg: false };
    $('wp-layer').value = 'fg'; wpPaint(1, 1, false);
    ok('the palette brush paints into the chosen layer', (WP.fg[WP.w + 1] >>> 0) === ((1 << 24) | 7));
    wpPaint(2, 1, true);
    ok('a right click erases one cell of the layer', (WP.fg[WP.w + 2] >>> 0) === 0);
    wpResize(8, 4);
    ok('a bigger size keeps the painting and adds empty cells', WP.w === 8 && (WP.fg[WP.w + 1] >>> 0) === ((1 << 24) | 7) && (WP.fg[7] >>> 0) === 0);
    await wpSave(); await sleep(200);
    const e = (S.project.own_walls || {}).ewall && S.project.own_walls.ewall[0];
    ok('Save picture: the level has own hidden wall picture 0 (an asset, with its painting)', e && /^zz_suite_ow_ewall0(_\d+)?\.png$/.test(e.image) && e.cells && e.cells.w === 8 && e.cells.h === 4, e && e.image);
    ok('… and the wall uses it: picture pack -1, picture 0', hexWords(o.params)[0] === 0xFFFFFFFF && hexWords(o.params)[1] === 0, hexWords(o.params));
    await until(() => !!gimmickSprite('eraseWall', o.params), 4000);
    const spr = gimmickSprite('eraseWall', o.params);
    ok('… and is drawn with it (128 × 64 px, from its top-left corner)', spr && spr.w === 128 && spr.h === 64 && spr.origin[0] === 0, spr && [spr.w, spr.h]);
    ok('a level with own wall pictures is level format 7', levelFormatOf(S.project) === 7);
    ok('the level check is quiet while the picture is there', !checkLevel().some((m) => /own picture/.test(m.msg)));
    place().gimmicks.push({ name: 'attackBreakWall', x: 700, y: 480, params: wordsHex([0xFFFFFFFF, 3]), mid: '00000000000000000000', flags: 0 });
    ok('a breakable wall using own picture 3, which the level does not have: an error', checkLevel().some((m) => m.sev === 'error' && /own picture 3/.test(m.msg)));
    place().gimmicks.pop();
    S.sel = { kind: 'gimmick', i }; showProps(); await sleep(50);
    const s2 = document.querySelector('#p-gfields select[data-ownpic]');
    ok('the control now shows own 0 and offers Edit', s2 && s2.value === '0' && document.querySelector('#p-gfields [data-ownpaint="0"]'));
    s2.value = '-1'; s2.dispatchEvent(new Event('change', { bubbles: true })); await sleep(50);
    ok('"none" gives the wall the game\'s picture back (pack 0, picture 0)', hexWords(o.params)[0] === 0 && hexWords(o.params)[1] === 0, hexWords(o.params));
    const j = { own_walls: { ewall: [{ image: '../bad.png' }, { image: 'ok.png', cells: { w: 99, h: 2, bg: '', fg: '' } }, { image: 'ok2.png', cells: { w: 2, h: 2, bg: 'AA', fg: 'AA' } }], bwall: 'x' },
                normal: { players: [], enemies: [], spawners: [], gimmicks: [] }, width: 10, height: 10, tilesets: [] };
    sanitizeProject(j);
    ok('opening a level: bad picture names become empty entries (numbers kept), bad paintings are dropped', j.own_walls.ewall.length === 3 && !j.own_walls.ewall[0].image &&
       j.own_walls.ewall[1].image === 'ok.png' && !j.own_walls.ewall[1].cells && j.own_walls.ewall[2].cells && j.own_walls.bwall.length === 0, j.own_walls);
    restore(S.undo, S.redo); restore(S.undo, S.redo); await sleep(50);
    ok('undo takes the saved picture away again', !(S.project.own_walls && S.project.own_walls.ewall && S.project.own_walls.ewall.length), S.project.own_walls);
    $('dlg-wallpaint').close();
    S.project.name = nameWas;
  } catch (err) {
    ok('no exception', false, err.stack || String(err));
  } finally {
    if ($('dlg-wallpaint').open) $('dlg-wallpaint').close();
    WP.picking = null;
    S.brush = brushWas;
    if (gWas && S.project) { place().gimmicks.length = 0; place().gimmicks.push(...gWas); if (ownWas === undefined) delete S.project.own_walls; else S.project.own_walls = ownWas; S.sel = null; S.dirty = false; showProps(); draw(); }
  }
  return out;
})()
