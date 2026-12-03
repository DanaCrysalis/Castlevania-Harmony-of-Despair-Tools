// The player's HUD in the level check: objects in the level's top-left corner the HUD always covers, and levels smaller
// than the game's view. Run on a freshly loaded editor page (needs the level suite_ch1, which tests/testlevel.js copies from Chapter 1):
//   await (await fetch('/static/tests/hudcheck.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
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
  const hud = () => checkLevel().filter((it) => /player's HUD/.test(it.msg));
  for (let k = 0; k < 200 && !S.ready; k++) await sleep(100);
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    await open(LEVEL);
    ok('the game\'s Chapter 1 has nothing under the HUD', hud().length === 0, hud().map((h) => h.msg));
    const pl = place();
    pl.players.push([(100 << 1) | 1, 150]);
    pl.enemies.push({ name: 'zombi', x: 200 << 1, y: 160, flags: 0, params: '0000000000000000' });
    pl.gimmicks.push({ name: 'treasureBox', x: 300, y: 120, flags: 0, params: '00000000000000000000000000000000' });
    pl.gimmicks.push({ name: 'switch', x: 600, y: 120, flags: 0, params: '' });   // (right of the HUD)
    pl.gimmicks.push({ name: 'snow', x: 0, y: 0, flags: 0, params: '' });         // (stage-wide: not an object on the map)
    const h = hud();
    ok('a player start under the HUD', h.some((x) => /^Player start \d+ is under/.test(x.msg) && x.sel && x.sel.kind === 'player'), h.map((x) => x.msg));
    ok('an enemy under the HUD', h.some((x) => /^zombi is under/.test(x.msg) && x.sel.kind === 'enemy'));
    ok('a chest under the HUD', h.some((x) => /^treasureBox is under/.test(x.msg) && x.sel.kind === 'gimmick'));
    ok('nothing to the right of it or stage-wide', !h.some((x) => /^(switch|snow) /.test(x.msg)) && h.length === 3, h.length);
    ok('all warnings, not errors', h.every((x) => x.sev === 'warn'));

    // a level smaller than the view: the error says it shows in a corner under the HUD
    const small = clone(serializeProject());
    Object.assign(small, { name: 'hud_small', width: 20, height: 13 });
    const n = 20 * 13;
    small.fg = b64FromTyped(new Uint32Array(n)); small.bg = b64FromTyped(new Uint32Array(n)); small.hit = b64FromTyped(new Uint16Array(n));
    await openProject(small, null); await sleep(100);
    const e = checkLevel().find((it) => /under the minimum/.test(it.msg));
    ok('a 20×13 level: an error that names the HUD', e && e.sev === 'error' && /player's HUD/.test(e.msg) && /corner of the screen/.test(e.msg), e && e.msg);
    ok('the HUD corner is drawn on the map without errors', (() => { drawNow(); return true; })());
  } catch (err) {
    ok('exception', false, err.stack);
  } finally {
    S.dirty = false;
    await open(LEVEL);   // (throws the in-memory changes away)
    S.dirty = false;
  }
  return out;
})();
