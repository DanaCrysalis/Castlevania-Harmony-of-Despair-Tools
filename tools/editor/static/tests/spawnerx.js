// Spawner areas in plain pixels (x1/x2 as the game reads them; earlier editors halved them). Run on a freshly
// loaded editor page (needs the level suite_ch1, which tests/testlevel.js copies from Chapter 1, whose spawners are Chapter 1's own):
//   await (await fetch('/static/tests/spawnerx.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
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
  for (let k = 0; k < 200 && !S.ready; k++) await sleep(100);
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    await open(LEVEL);
    const pl = place(), z = pl.spawners.findIndex((s) => s.name === 'zombi' && s.x1 === 592);
    ok('Chapter 1\'s start-room zombie spawner is at x 592–880', z >= 0, pl.spawners.map((s) => s.name + ' ' + s.x1));
    const pos = posOf(pl.spawners[z], 'spawner');
    ok('… and shown there (not at 296)', pos.x === 592 && pos.x2 === 880, pos);
    ok('the map finds it there', (() => { const h = hitTest({ x: 700, y: 2352 }); return h && h.kind === 'spawner' && h.i === z; })());
    ok('no note about older spawners for this level (its values are the game\'s)', !S.compatNotes.some((n) => n.spawnerX));
    ok('the room count puts it in the start room', roomStats().size > 0);

    // move: the area keeps its width and lands where it is dragged
    moveObj({ kind: 'spawner', i: z }, 1000, 2352);
    ok('moving keeps plain pixels and the width', pl.spawners[z].x1 === 1000 && pl.spawners[z].x2 === 1288, [pl.spawners[z].x1, pl.spawners[z].x2]);
    // duplicate: 32 px to the right
    const d = duplicateOne('spawner', pl.spawners[z]);
    const c = pl.spawners[typeof d === 'number' ? d : pl.spawners.length - 1];
    ok('a duplicate is 32 px to the right', c.x1 === 1032 && c.x2 === 1320, [c.x1, c.x2]);
    // the level check: an area past the right edge
    pl.spawners.push({ name: 'zombi', x1: 4200, x2: 4500, y1: 2352 | 0xC000, y2: 2352 | 0xC000, params: '0903010000000000', tail: '0000000000000000' });
    ok('the check warns about an area past the right edge', checkLevel().some((x) => /^Spawner zombi.* reaches past the level's right edge/.test(x.msg)));
    S.sel = { kind: 'spawner', i: pl.spawners.length - 1 }; showProps();
    $('p-y').value = 2300; applyProps({ target: {} });
    ok('… its other fields can still be changed in the inspector', (pl.spawners[pl.spawners.length - 1].y1 & 0x3FFF) === 2300 && pl.spawners[pl.spawners.length - 1].x2 === 4500,
       pl.spawners[pl.spawners.length - 1]);
    S.sel = null; showProps();
    pl.spawners.pop();
    // co-op / solo bits make a spawner spawn nothing (tested in game): an error, and the inspector only offers Always back
    pl.spawners.push({ name: 'zombi', x1: 1000, x2: 1200, y1: 2352 | 0x8000, y2: 2352 | 0x8000, params: '0903010000000000', tail: '0000000000000000' });
    ok('a spawner set to solo only is an error in the check', checkLevel().some((x) => x.sev === 'error' && /set to co-op or solo only/.test(x.msg)));
    S.sel = { kind: 'spawner', i: pl.spawners.length - 1 }; showProps();
    const condShown = !$('p-cond').classList.contains('hidden');
    $('p-cond').querySelector('button[data-cond="0"]').click();
    ok('… its inspector offers Always, which clears the bits', condShown && !((pl.spawners[pl.spawners.length - 1].y1 | pl.spawners[pl.spawners.length - 1].y2) & 0xC000));
    showProps();
    ok('a plain spawner has no co-op/solo choice', $('p-cond').classList.contains('hidden'));
    // a multi-selection's Co-op goes to the enemy, not the spawner
    pl.enemies.push({ name: 'zombi', x: 1000 << 1, y: 2352, flags: 0, params: '0000000000000000' });
    S.multi = [{ kind: 'spawner', i: pl.spawners.length - 1 }, { kind: 'enemy', i: pl.enemies.length - 1 }]; S.sel = null; showMultiProps();
    $('p-multi').querySelector('button[data-mcond="1"]').click();
    ok('a multi-selection set to Co-op leaves the spawner as it is', !((pl.spawners[pl.spawners.length - 1].y1 | pl.spawners[pl.spawners.length - 1].y2) & 0xC000) &&
       (pl.enemies[pl.enemies.length - 1].y & 0xC000) === 0x4000 && /not for spawner areas/.test($('status').textContent));
    pl.enemies.pop(); S.multi = []; showProps();
    pl.spawners.pop(); S.sel = null; showProps();
    // Copy from stage: a brush from Chapter 1's own stage keeps the values
    const st = await stageCells('stage00_00');
    const brush = copyObjects(st.meta.normal, 30, 140, 30, 10, st.meta.width, st.meta.height);
    const bz = brush.spawners.find((s) => s.name === 'zombi');
    ok('copying an area of the stage takes its spawner in plain pixels', bz && bz.x1 === 592 - 30 * CELL && bz.x2 === 880 - 30 * CELL, bz && [bz.x1, bz.x2]);
    // saved areas: marked; one from an earlier editor gets its spawners where that editor showed them (x halved)
    const sb = { w: 2, h: 2, fg: new Uint32Array(4), bg: new Uint32Array(4), hit: new Uint16Array(4), tilesets: [],
                 ents: { enemies: [], gimmicks: [], spawners: [{ name: 'zombi', x1: 400, x2: 600, y1: 50, y2: 50, params: '0903010000000000', tail: '0000000000000000' }] } };
    const sj = brushToJson(sb);
    ok('a saved area says its spawner x is pixels', sj.spawner_x === 'px' && brushFromJson(clone(sj)).ents.spawners[0].x1 === 400);
    const oldj = clone(sj); delete oldj.spawner_x;
    const obb = brushFromJson(oldj), ob = obb.ents.spawners[0];
    ok('an area saved by an earlier editor: spawner x halved, and counted to check', ob.x1 === 200 && ob.x2 === 300 && sj.ents.spawners[0].x1 === 400 && obb.oldSpawners === 1 && brushFromJson(clone(sj)).oldSpawners === 0, [ob.x1, ob.x2]);
    // saved levels say so
    const sv = serializeProject();
    ok('a save marks the spawner x as pixels, in saved_with too, as format 4', sv.spawner_x === 'px' && sv.saved_with.spawner_x === 'px' && sv.format === 4 &&
       newProject({ name: 'a', width: 120, height: 68 }).spawner_x === 'px', [sv.spawner_x, sv.saved_with, sv.format]);
    const nos = clone(sv); nos.normal.spawners = []; nos.hard.spawners = [];
    ok('… a level without spawners stays format 2', levelFormatOf(nos) === 2);
    // saved again by an older editor: it rewrites saved_with ({tool, version}) and keeps the top-level mark
    const rt = clone(sv); rt.saved_with = { tool: 'HoD Level Editor', version: '0.0.4-ALPHA' }; rt.format = 2;
    ok('a level saved again by an older editor gets the note', levelCompatNotes(rt).some((n) => n.spawnerX));
    const fresh = clone(sv); delete fresh.saved_with;
    ok('a level never saved (a stage copy) with the mark gets none', !levelCompatNotes(fresh).some((n) => n.spawnerX));

    // a level saved by an older editor with spawners gets a note
    const old = clone(serializeProject()); delete old.spawner_x; delete old.saved_with.spawner_x; old.format = 3; old.name = 'spx_old';
    const notes = levelCompatNotes(old);
    ok('an older level with spawners gets a note', notes.some((n) => n.spawnerX && n.sev === 'warn' && /twice its x/.test(n.msg)), notes.map((n) => n.msg));
    const none = clone(old); none.normal.spawners = []; none.hard.spawners = [];
    ok('… but not one without spawners', !levelCompatNotes(none).some((n) => n.spawnerX));
    // resize from the left: areas move with the level
    await openProject(clone(old), null); await sleep(100);
    const before = place().spawners[0].x1;
    S.resizeAnchor = 2; $('l-w').value = S.project.width + 4; $('l-h').value = S.project.height; resizeLevel();
    ok('growing the level on the left moves the areas 64 px', place().spawners[0].x1 === before + 64, [before, place().spawners[0].x1]);
    S.resizeAnchor = 4;
    // the note stays (a save keeps it: Play and Install save first) until "Spawners checked"
    ok('an opened older level has the note and no mark', S.compatNotes.some((n) => n.spawnerX) && S.project.spawner_x !== 'px' && !serializeProject().saved_with.spawner_x);
    const hid = $('check-panel').classList.contains('hidden');
    $('check-panel').classList.remove('hidden'); renderCheck();
    const btn = document.querySelector('#check-list .spx-ok');
    ok('the note in the level check has a "Spawners checked" button', !!btn);
    if (btn) btn.click();
    ok('… which marks the level and takes the note away', S.project.spawner_x === 'px' && !S.compatNotes.some((n) => n.spawnerX) &&
       serializeProject().saved_with.spawner_x === 'px' && !document.querySelector('#check-list .spx-ok') && S.dirty);
    if (hid) $('check-panel').classList.add('hidden');
  } catch (err) {
    ok('exception', false, err.stack);
  } finally {
    S.dirty = false;
    await open(LEVEL);
    S.dirty = false;
  }
  return out;
})();
