// The level the browser suites open: the game's Chapter 1 copied whole from this PC's own game files (what New level
// → Copy of stage00_00 makes), saved as projects/suite_ch1.json. Nothing from the game is in the repository: every
// copy of the tools makes its own. It is checked each time against a fresh copy (collision and rooms, tiles, objects,
// the stage settings, nothing the editor adds: custom enemies, level pools, placed prefabs) and saved again when it
// differs (edited by hand, or a library made from another game). A suite gets its name with
//   const LEVEL = await (await fetch('/static/tests/testlevel.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t));
// (call it first, on a freshly loaded editor page: making the level opens and saves it, and drops whatever was open.)
(async () => {
  const NAME = 'suite_ch1';
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  for (let k = 0; k < 300 && !S.ready; k++) await sleep(100);
  if (!S.ready) throw new Error('testlevel: the editor did not finish loading');
  const savedName = () => (S.projectNames || []).find((n) => n.toLowerCase() === NAME);
  await refreshProjects();
  const fresh = await stageCopy('stage00_00', NAME, 'Suite test level (Chapter 1)');
  const key = (o) => (Array.isArray(o) ? o : [o.name, o.x, o.y, o.x1, o.y1, o.x2, o.y2, o.params, o.flags, o.tail, o.mid]);
  const objs = (p) => ['normal', 'hard'].map((m) => {
    const q = p[m] || {};
    return ['enemies', 'spawners', 'gimmicks', 'players'].map((k) => JSON.stringify((q[k] || []).map(key))).concat(String(q.player_floats || '')).join(';');
  }).join('|');
  const b64 = (v) => (typeof v === 'string' ? v : b64FromTyped(v));
  const none = (v) => !v || (Array.isArray(v) && !v.length) || (typeof v === 'object' && !Array.isArray(v) && !Object.keys(v).length);
  const SETTINGS = ['width', 'height', 'bgm', 'bgm_boss', 'far', 'area', 'flag34', 'boss_room'];
  const same = (a) => {
    try {
      return !!a && b64(a.hit) === b64(fresh.hit) && b64(a.fg) === b64(fresh.fg) && b64(a.bg) === b64(fresh.bg) &&
        JSON.stringify(a.tilesets) === JSON.stringify(fresh.tilesets) && objs(a) === objs(fresh) &&
        SETTINGS.every((k) => String(a[k] ?? '') === String(fresh[k] ?? '')) &&
        ['custom_enemies', 'chest_pools', 'enemy_art', 'prefabs'].every((k) => none(a[k])) &&
        a.spawner_x === 'px' && !!a.saved_with && a.saved_with.spawner_x === 'px';
    } catch (e) { return false; }   // (a damaged file: made again)
  };
  let have = savedName(), old = null;
  if (have) {
    const r = await fetch('/api/project?name=' + encodeURIComponent(have), { cache: 'no-store' });
    old = r.ok ? await r.json() : null;
    if (have === NAME && same(old)) return NAME;   // (as it should be)
  }
  // Make it (or make it again): open the fresh copy and save it over the old file, as that file's own level.
  S.draftOf = null;   // (the level open now keeps its crash-recovery draft: this save must not clear it)
  S.openToken = (S.openToken || 0) + 1;   // (a level still opening from the start-up must not replace this one)
  S.dirty = false;
  await openProject(fresh, null);
  if (have) {   // (same file, even if its name differs in case: the save replaces it instead of asking)
    S.savedAs = have; S.savedId = (old && old.id) || ''; if (old && old.id) S.project.id = old.id;
    S.project.name = NAME;
  }
  const ask = window.confirm;
  window.confirm = () => true;   // (another tab saved it meanwhile: replace)
  try { await save(); } catch (e) { S.dirty = true; throw new Error('testlevel: could not save ' + NAME + ': ' + e.message); }
  finally { window.confirm = ask; }
  await refreshProjects();
  S.dirty = false;
  if (savedName() !== NAME) throw new Error('testlevel: could not save the suite test level ' + NAME);
  return NAME;
})();
