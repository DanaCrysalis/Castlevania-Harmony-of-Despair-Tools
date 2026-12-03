// Water, moving floors, grab hooks and bats: the editor's knowledge from docs/research/WATER_ARMC02_LEDGES.md.
// Run on a freshly loaded editor page (needs the level suite_ch1, Chapter 1 copied whole by tests/testlevel.js):
//   await (await fetch('/static/tests/water.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// It changes the level only in memory (Auto rooms) and reloads it from disk at the end, unsaved.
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
  const realConfirm = window.confirm;
  window.confirm = () => true;
  const msgs = (re) => checkLevel().filter((it) => re.test(it.msg));
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    ok('Water is a collision type (0x08) and a tile physics choice', COLLISION.some(([v, l]) => v === 0x08 && /water/i.test(l)) && TILE_PHYSICS.some(([v]) => v === 0x08));
    ok('elevator option 1 is chapter 5, not "chapter 1 tower"', /chapter 5/.test(GIMMICK_SPECS.elevator[0].options[1]) && /chapter 1/.test(GIMMICK_SPECS.elevator[0].options[0]));
    ok('moveFloor fields: look names (as the game colours them), jump-through confirmed', /gold tile/.test(MOVE_FLOOR[0].options[0]) &&
       /teal bowl/.test(MOVE_FLOOR[0].options[2]) && /orange bar/.test(MOVE_FLOOR[0].options[5]) && MOVE_FLOOR[2].label === 'Jump-through');

    await open(LEVEL);
    ok('Chapter 1 copy opened with its 50 rooms', S.project && S.project.name === LEVEL && new Set([...S.project.hit].map((v) => v >> 8).filter(Boolean)).size === 50);
    ok('no water, moving-floor, hook, bat or wall warnings on the original layout', !msgs(/Chapter 1's water|moveFloor|magnetHook|armc02|inside a wall/).length,
       msgs(/Chapter 1's water|moveFloor|magnetHook|armc02|inside a wall/).map((m) => m.msg).slice(0, 4));
    const g = place().gimmicks, swi = g.findIndex((o) => baseName(o.name) === 'sluiceWater');
    ok('the sluice chain is switch → sluice → sluiceWater', swi > 1 && baseName(g[parentIndex(g, swi)].name) === 'sluice' &&
       baseName(g[parentIndex(g, parentIndex(g, swi))].name) === 'switch');
    S.sel = { kind: 'gimmick', i: swi }; showProps();
    ok('the inspector explains the fixed pools and 0x08 water', /two pools/.test($('p-gnote').textContent) && /0x08/.test($('p-gnote').textContent), $('p-gnote').textContent.slice(0, 120));
    S.sel = null; showProps();

    // Auto rooms cut the pools into screens: the check has to say so
    setLayer('rooms'); await sleep(50);
    $('l-autorooms').click(); await sleep(200);
    const water = msgs(/Chapter 1's water/);   // (Normal and Hard both carry the sluice: two pools each)
    ok('Auto rooms: both pools are reported as split, in both difficulties', water.length === 4 && water.every((m) => /are not in room/.test(m.msg)) &&
       water.filter((m) => m.mode === 'normal').length === 2, water.map((m) => m.msg.slice(0, 60)));
    ok('Auto rooms: moving floors that now cross rooms are reported', msgs(/moveFloor.*crosses rooms/).length > 0, msgs(/moveFloor/).length);

    // the catalog finds enemies by what they are
    setLayer('enemies'); await sleep(50);
    $('cat-filter').value = 'bat'; $('cat-filter').dispatchEvent(new Event('input')); renderCatalog();
    const bats = [...$('cat-enemies').querySelectorAll('li')].map((li) => li.dataset.name);
    ok('searching "bat" finds armc02', bats.includes('armc02'), bats.slice(0, 3));
    $('cat-filter').value = 'minotaur'; renderCatalog();
    ok('searching "minotaur" finds minoHD', [...$('cat-enemies').querySelectorAll('li')].some((li) => li.dataset.name === 'minoHD'));
    $('cat-filter').value = ''; renderCatalog();
  } finally {
    window.confirm = realConfirm;
    await open(LEVEL);   // throw the in-memory Auto rooms away
    S.dirty = false;
  }
  return out;
})();
