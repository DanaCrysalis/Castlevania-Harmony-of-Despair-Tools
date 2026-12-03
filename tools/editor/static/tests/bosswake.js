// Level check: Astarte (and her copies) wakes only when a player is in the room of the floor cell under her
// (game-tested 2026-11-29): a floor in another room is an error. Dracula is not flagged (the rule is not confirmed for him). Run on an editor page (uses the level
// test_level_bosses, which has Astarte and Dracula on its floor):
//   await (await fetch('/static/tests/bosswake.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// It changes the level only in memory and reloads it from disk at the end, unsaved.
(async () => {
  const LEVEL = 'test_level_bosses';
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const sleep = async (ms) => { await new Promise((r) => setTimeout(r, ms)); if (S.project) drawNow(); };
  const open = async (name) => {
    S.dirty = false; S.edits = 0;
    const sel = $('sel-project'); sel.value = name; await openNamed(name);   // (awaited: the page may have opened it already)
    for (let k = 0; k < 100 && !(S.project && S.project.name === name && S.savedAs === name); k++) await sleep(100);
    await sleep(300);
  };
  const wakeMsgs = () => checkLevel().filter((m) => /never wakes and can't be hit/.test(m.msg) && m.mode === 'normal');
  for (let k = 0; k < 200 && !S.ready; k++) await sleep(100);
  const realConfirm = window.confirm;
  window.confirm = () => true;
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    await open(LEVEL);
    const p = S.project;
    ok('the level is open', p && p.name === LEVEL);
    ok('Astarte and Dracula on a floor of their own room: no wake error', wakeMsgs().length === 0, wakeMsgs().map((m) => m.msg));
    const ens = p.normal.enemies;
    const a = ens.findIndex((e) => e.name === 'asyu'), d = ens.findIndex((e) => e.name === 'x1dr00');
    const floorUnder = (e) => {   // (the first solid cell under it: its index in p.hit)
      const x = e.x >> 1, y = e.y & 0x3FFF, cx = Math.floor(x / CELL);
      for (let cy = Math.floor((y - 8) / CELL); cy < p.height; cy++) { const i = cy * p.width + cx; if (SOLID.has(p.hit[i] & 0xFF)) return i; }
      return -1;
    };
    const fa = floorUnder(ens[a]), fd = floorUnder(ens[d]);
    ok('both stand on a floor', fa >= 0 && fd >= 0, [fa, fd]);
    const room = p.hit[fa] >> 8;
    p.hit[fa] = (((room % 250) + 1) << 8) | (p.hit[fa] & 0xFF);   // (Astarte's floor cell in another room)
    let m = wakeMsgs();
    ok('Astarte on a floor of another room: an error naming both rooms', m.length === 1 && /Astarte/.test(m[0].msg) && m[0].sev === 'error' &&
       new RegExp(`room ${room}\\b`).test(m[0].msg) && new RegExp(`room ${(room % 250) + 1}\\b`).test(m[0].msg), m.map((x) => x.msg));
    p.hit[fd] = (0 << 8) | (p.hit[fd] & 0xFF);   // (Dracula's floor cell in no room)
    m = wakeMsgs();
    ok('Dracula on a floor in no room: not flagged (not confirmed for him)', !m.some((x) => /Dracula/.test(x.msg)), m.map((x) => x.msg));
    // a copy of Astarte (a custom enemy of base asyu) placed on that floor: the same check
    p.custom_enemies = (p.custom_enemies || []).concat([{ id: 'tw0', base: 'asyu', name: 'T Astarte copy', desc: '', bestiary: false }]);
    ens[a].name = '@tw0';
    m = wakeMsgs();
    ok('an Astarte copy on that floor: the same error with its own name', m.some((x) => /T Astarte copy/.test(x.msg)), m.map((x) => x.msg));
    // the inspector's boss notes say how they wake (copies get their base's)
    ok('Astarte\'s note: she wakes when a player walks into the room of her floor', /room of the floor she stands on/.test(bossNote('asyu')) && /room of the floor she stands on/.test(bossNote('@tw0')), bossNote('@tw0'));
    ok('Dracula\'s note: room and 192 px', /in his room and within 192 px/.test(bossNote('x1dr00')), bossNote('x1dr00'));
  } catch (e) {
    ok('no exception', false, String(e && e.stack || e));
  } finally {
    window.confirm = realConfirm;
    S.dirty = false;
    try { await open(LEVEL); } catch (e) { /* reload best effort */ }
  }
  return out;
})();
