// "My layout" (the tile palette's own arrangement, editor.js mineLayout / moveTiles / the Move tiles drag, server
// /api/tileset-layout and /api/tileset/layout, hodlib/tilesets.py clean_layout / default_layout): an imported tileset
// starts as its picture was imported, a selected block moves with Move tiles (the tiles it lands on swap into the place
// it left: none lost, none doubled), the layout is kept for the tileset (in its tileset.json) and comes back when the
// tileset is opened again, the column count changes only when the right-hand columns are empty, Reset forgets it; a
// library tileset's layout is kept apart (tilesets/_layouts); a layout the player had for it is put back at the end.
// Run on an editor page:
//   await (await fetch('/static/tests/mylayout.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// It imports the tileset zz_layout_test (tilesets/zz_layout_test: the runner deletes it).
(async () => {
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const NAME = 'zz_layout_test', KEY = 'custom:' + NAME;
  const orderWas = $('t-order').value, setWas = $('t-set').value, confirmWas = window.confirm;
  const until = async (f, ms = 8000) => { for (let t = 0; t < ms && !f(); t += 50) await sleep(50); return f(); };
  const order = async (v) => { $('t-order').value = v; $('t-order').dispatchEvent(new Event('change')); await until(() => (v === 'packed' ? !T.slots : T.mode === v)); };
  const layoutNow = async (q) => api('/api/tileset-layout?' + q);
  let libKey = null, libWas = null;   // (the player's own layout of that library tileset, put back at the end)
  try {
    {   // (always the suites' test level, Chapter 1 copied from this PC's game files: never the player's own level)
      const LEVEL = await (await fetch('/static/tests/testlevel.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t));
      S.dirty = false; S.edits = 0;
      const sel = $('sel-project'); sel.value = LEVEL; await openNamed(LEVEL);   // (awaited: the page may have opened it already)
      await until(() => S.project && S.project.name === LEVEL, 20000);
      if (!S.project || S.project.name !== LEVEL) throw new Error('the test level did not open');
    }
    // a 4×2-cell picture: 7 different tiles and one repeat of the first (cell 7 = cell 0)
    const c = document.createElement('canvas'); c.width = 64; c.height = 32;
    const x = c.getContext('2d');
    const col = ['#c22', '#2c2', '#22c', '#cc2', '#c2c', '#2cc', '#888', '#c22'];
    col.forEach((k, i) => { x.fillStyle = k; x.fillRect((i % 4) * 16, Math.floor(i / 4) * 16, 16, 16); x.fillStyle = '#000'; x.fillRect((i % 4) * 16 + (i === 7 ? 0 : i), Math.floor(i / 4) * 16, 2, 2); });
    x.fillStyle = '#000'; x.fillRect(48, 16, 2, 2);   // (cell 7 = cell 0 exactly: same colour, same dot at 0,0)
    const imp = await api('/api/tileset/import', { method: 'POST', body: JSON.stringify({ name: NAME, image: c.toDataURL('image/png'), overwrite: true }) });
    const ids = imp.tileset.cells.ids;
    ok('the test tileset: 7 tiles and a repeat', imp.tileset.tiles === 8 && ids[7] === ids[0], ids);
    await refreshCustomTilesets();
    $('t-set').value = KEY + '|both';
    await loadTileset(KEY + '|both');
    const disabled = [...$('t-order').options].filter((o) => o.disabled).map((o) => o.value).sort().join();
    ok('an imported tileset offers Packed and My layout only', disabled === 'all,pieces,stage,used' && ['packed', 'mine'].includes($('t-order').value), disabled + ' ' + $('t-order').value);

    // My layout: the picture as imported, each tile once (the repeat left blank)
    await order('mine');
    const want = ids.map((t, i) => (ids.indexOf(t) === i ? t : 0));
    ok('My layout starts as the picture was imported (4 columns, the repeat blank)', T.mode === 'mine' && T.cols === 4 && Array.from(T.slots).join() === want.join(), [T.cols, Array.from(T.slots || [])]);
    ok('… with its tools shown (Move tiles, Columns = 4, Reset)', !$('t-mine').classList.contains('hidden') && +$('t-cols').value === 4);
    ok('… and nothing saved yet', !(await layoutNow('name=' + NAME)).saved);

    // Move tiles: the top-left 2×1 block onto the bottom row's two right cells
    const before = Array.from(T.slots);
    T.sel = { c0: 0, r0: 0, c1: 1, r1: 0 };
    ok('moveTiles moves the block', moveTiles({ c0: 0, r0: 0, c1: 1, r1: 0 }, { c0: 2, r0: 1 }));
    const after = Array.from(T.slots);
    ok('… the block lands there, and the tiles it landed on go where it was',
       after[6] === before[0] && after[7] === before[1] && after[0] === before[6] && after[1] === before[7] && after[2] === before[2], [before, after]);
    ok('… no tile lost or doubled', after.filter(Boolean).sort().join() === before.filter(Boolean).sort().join());
    ok('moving onto itself changes nothing', !moveTiles({ c0: 0, r0: 0, c1: 0, r1: 0 }, { c0: 0, r0: 0 }));
    ok('a block dropped below the end makes the layout longer', moveTiles({ c0: 0, r0: 0, c1: 0, r1: 0 }, { c0: 3, r0: 3 }) && tileRows() === 4 && T.slots[15] === after[0], [tileRows(), Array.from(T.slots)]);
    ok('a block picked up past the end (a selection reaching below the last row) keeps every tile', (() => {
      const b = Array.from(T.slots), rows = tileRows();
      moveTiles({ c0: 0, r0: rows - 1, c1: 1, r1: rows + 1 }, { c0: 0, r0: 0 });
      return Array.from(T.slots).filter(Boolean).sort().join() === b.filter(Boolean).sort().join();
    })(), Array.from(T.slots));
    ok('… overlapping moves keep every tile too', (() => { moveTiles({ c0: 0, r0: 0, c1: 2, r1: 1 }, { c0: 1, r0: 1 }); return Array.from(T.slots).filter(Boolean).sort().join() === before.filter(Boolean).sort().join(); })());
    scheduleLayoutSave(); await flushLayoutSave();
    const kept = Array.from(T.slots), saved = await layoutNow('name=' + NAME);
    const trimmed = kept.slice(0, (Math.floor(Math.max(...kept.map((t, i) => (t ? i : -1))) / 4) + 1) * 4);
    ok('the layout is kept for the tileset (saved, trailing blank rows dropped)', saved.saved && saved.layout.cols === 4 && saved.layout.slots.join() === trimmed.join(), [saved, trimmed]);

    // the mouse: tick Move tiles, press on the selection, drag, let go
    $('t-move').checked = true;
    const shown = !!tv.clientWidth;
    if (shown) {
      T.sel = { c0: 1, r0: 1, c1: 1, r1: 1 };
      const moved = T.slots[5], target = T.slots[2];
      const rect = tv.getBoundingClientRect(), d = window.devicePixelRatio || 1;
      const at = (r, cc) => ({ clientX: rect.left + ((cc * CELL + 8) - (T.ox || 0)) * T.zoom / d, clientY: rect.top + ((r * CELL + 8) - T.oy) * T.zoom / d, bubbles: true });
      tv.dispatchEvent(new MouseEvent('mousedown', Object.assign({ button: 0 }, at(1, 1))));
      window.dispatchEvent(new MouseEvent('mousemove', at(0, 2)));
      window.dispatchEvent(new MouseEvent('mouseup', at(0, 2)));
      ok('a drag with Move tiles moves the selected tile (and the selection follows it)', T.slots[2] === moved && T.slots[5] === target && T.sel.c0 === 2 && T.sel.r0 === 0, Array.from(T.slots));
      await flushLayoutSave();
    } else ok('(the palette is not shown: the drag is not tried)', true);
    $('t-move').checked = false;
    T.sel = { c0: 0, r0: 0, c1: 0, r1: 0 };
    const sel0 = T.slots[0];
    const rect = tv.getBoundingClientRect();
    if (shown) {
      tv.dispatchEvent(new MouseEvent('mousedown', { button: 0, clientX: rect.left + 4, clientY: rect.top + 4, bubbles: true }));
      window.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }));
      ok('without Move tiles a press on the selection selects as before (nothing moves)', T.slots[0] === sel0);
    }

    // back again: open another tileset, then this one with My layout
    const trimRows = (s, cols) => { const last = s.reduce((m, v, i) => (v ? i : m), -1); return s.slice(0, (Math.floor(last / cols) + 1) * cols); };
    const mine = trimRows(Array.from(T.slots), T.cols);   // (as the server keeps it: no blank rows at the end)
    await loadTileset(setWas && !setWas.startsWith(KEY) ? setWas : (S.project.tilesets[0] || 'stage00_00') + '|fg');
    await loadTileset(KEY + '|both');
    await until(() => T.mode === 'mine');
    ok('opened again, the tileset shows your layout', T.mode === 'mine' && Array.from(T.slots).slice(0, mine.length).join() === mine.join(), [Array.from(T.slots), mine]);

    // Columns: wider keeps every tile where it was; narrower only with the right-hand columns empty
    $('t-cols').value = 6; $('t-cols').dispatchEvent(new Event('change'));
    ok('6 columns: the same tiles in the same rows and columns', T.cols === 6 && mine.every((t, i) => T.slots[Math.floor(i / 4) * 6 + (i % 4)] === t));
    $('t-cols').value = 4; $('t-cols').dispatchEvent(new Event('change'));
    ok('back to 4 (the two new columns are empty)', T.cols === 4 && Array.from(T.slots).slice(0, mine.length).join() === mine.join());
    $('t-cols').value = 6; $('t-cols').dispatchEvent(new Event('change'));
    moveTiles({ c0: 0, r0: 0, c1: 0, r1: 0 }, { c0: 5, r0: 0 });   // (a tile into column 6)
    $('t-cols').value = 5; $('t-cols').dispatchEvent(new Event('change'));
    ok('5 columns refused while column 6 holds a tile', T.cols === 6 && +$('t-cols').value === 6 && /Column 6 still holds tiles/.test($('status').textContent), $('status').textContent);
    $('t-cols').value = 2; $('t-cols').dispatchEvent(new Event('change'));
    ok('… and never fewer than 4 columns', T.cols >= 4 && +$('t-cols').value >= 4, T.cols);
    moveTiles({ c0: 5, r0: 0, c1: 5, r1: 0 }, { c0: 0, r0: 0 });
    $('t-cols').value = 4; $('t-cols').dispatchEvent(new Event('change'));
    ok('with column 6 empty again, back to 4 columns', T.cols === 4 && Array.from(T.slots).slice(0, mine.length).join() === mine.join(), Array.from(T.slots));
    await flushLayoutSave();

    // the server keeps only what it should: an unknown tile, a repeat and a bad column count
    const bad = await api('/api/tileset/layout', { method: 'POST', body: JSON.stringify({ name: NAME, layout: { cols: 4, slots: [1, 1, 99, 2, -3, 'x', 3] } }) });
    ok('the server keeps each tile once and drops what is not a tile', bad.layout.slots.join() === '1,0,0,2,0,0,3,0', bad.layout);
    let refused = '';
    try { await api('/api/tileset/layout', { method: 'POST', body: JSON.stringify({ name: NAME, layout: { cols: 0, slots: [1] } }) }); } catch (e) { refused = e.message; }
    ok('… and refuses an arrangement without columns', /columns/.test(refused), refused);

    // Reset: the saved layout goes, a fresh start from the picture
    window.confirm = () => true;
    await loadTileset(KEY + '|both'); await until(() => T.mode === 'mine');
    await $('t-mine-reset').onclick();
    window.confirm = confirmWas;
    ok('Reset forgets the layout (the picture as imported again)', !(await layoutNow('name=' + NAME)).saved && Array.from(T.slots).join() === want.join(), Array.from(T.slots));

    // a library tileset: its layout is kept apart and forgotten again
    const lk = S.project.tilesets.find((k) => !k.startsWith('custom:')) || 'stage00_00';
    libWas = (await layoutNow(`key=${lk}&layer=fg`)).layout;   // (kept, and put back at the end)
    libKey = lk;   // (only now: a failed read leaves the player's layout alone)
    await loadTileset(libKey + '|fg'); await until(() => T.mode === 'mine' && T.key === libKey);
    const count = T.collision.length, set = new Set(Array.from(T.slots).filter(Boolean));
    ok('a library tileset in My layout holds every tile once (also the near-black ones Pieces shows once)', set.size === count - 1 && Array.from(T.slots).filter(Boolean).length === count - 1, [set.size, count]);
    const k0 = Array.from(T.slots).findIndex(Boolean), r0 = Math.floor(k0 / T.cols), c0 = k0 % T.cols, t0 = T.slots[k0];
    moveTiles({ c0, r0, c1: c0, r1: r0 }, { c0, r0: tileRows() + 1 });
    scheduleLayoutSave(); await flushLayoutSave();
    const lib = await layoutNow(`key=${libKey}&layer=fg`);
    ok('… moved tiles are kept for it', lib.layout && lib.layout.slots.includes(t0) && lib.layout.slots.indexOf(t0) !== k0, lib.layout && lib.layout.slots.indexOf(t0));
    await api('/api/tileset/layout', { method: 'POST', body: JSON.stringify({ library: libKey, layer: 'fg', layout: libWas }) });
    const back = (await layoutNow(`key=${libKey}&layer=fg`)).layout;
    ok('… and the layout that was there before is back (none, or the player\'s own)', JSON.stringify(back) === JSON.stringify(libWas), [back && back.cols, libWas && libWas.cols]);
    libKey = null;
  } catch (err) {
    ok('no exception', false, err.stack || String(err));
  } finally {
    if (libKey) try { await flushLayoutSave(); await api('/api/tileset/layout', { method: 'POST', body: JSON.stringify({ library: libKey, layer: 'fg', layout: libWas }) }); } catch (e) { /* (best effort) */ }
    window.confirm = confirmWas;
    $('t-move').checked = false;
    if (S.project) { S.project.tilesets = S.project.tilesets.filter((k) => k !== KEY); S.dirty = false; }   // (the test level only)
    $('t-order').value = orderWas; localStorageSet('hod-tile-order2', orderWas);
    if (setWas && !setWas.startsWith(KEY)) { $('t-set').value = setWas; try { await loadTileset(setWas); } catch (e) { /* (best effort) */ } }
  }
  return out;
})()
