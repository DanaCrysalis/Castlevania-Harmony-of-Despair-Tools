// Boss settings of custom enemies (hodlib/customenemies BASE_GAME_BOSSES, clone.boss; enemyproxy "poke" lines): saving
// in the library (kept only when unlike the base, data-only base-game bosses refuse an AI or gravity), then the Enemy
// Maker's Boss section on the page in a hidden frame (every clone and base-game copy, Gergoth's floor box, the AI section
// hidden for the data-only bosses). Run on an editor page (needs the Origins DLC):
//   await (await fetch('/static/tests/bosses.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// It makes enemies in the library and deletes them at the end.
(async () => {
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const post = (p, b) => api(p, { method: 'POST', body: JSON.stringify(b) });
  const fails = async (p, b, re) => { try { await post(p, b); return false; } catch (e) { return re.test(e.message) ? true : e.message; } };
  const made = [];
  let frame = null;
  try {
    // ---- saving
    const g = (await post('/api/enemylib/new', { base: 'fafni', kind: 'basegame' })).enemy;
    ok('Gergoth can be copied (base game)', g.kind === 'basegame' && g.base === 'fafni' && g.boss === undefined, g);
    const gs = (await post('/api/enemylib/save', { enemy: Object.assign(g, { name: 'T Gergoth', boss: false, floor_break: false }) })).enemy;
    made.push(gs.id);
    ok('save: a mini-boss Gergoth that keeps the floor', gs.boss === false && gs.floor_break === false, gs);
    const gs2 = (await post('/api/enemylib/save', { enemy: Object.assign({}, gs, { boss: true, floor_break: true }) })).enemy;
    ok('save: "boss" and "breaks the floor" as its base are not stored', gs2.boss === undefined && gs2.floor_break === undefined, gs2);
    ok('a base-game boss copy refuses an AI of its own', await fails('/api/enemylib/save', { enemy: Object.assign({}, gs, { ai: { mode: 'extend', level: 'script', script: 'state a:\n    wait 5\n' } }) }, /AI of its own/));
    ok('and a gravity of its own', await fails('/api/enemylib/save', { enemy: Object.assign({}, gs, { gravity: 2 }) }, /gravity of its own/));
    const d = (await post('/api/enemylib/new', { base: 'dula00', kind: 'basegame' })).enemy;
    const ds = (await post('/api/enemylib/save', { enemy: Object.assign(d, { name: 'T Dullahan boss', boss: true, floor_break: false }) })).enemy;
    made.push(ds.id);
    ok('save: a Dullahan made a boss (floor_break is Gergoth\'s only)', ds.boss === true && ds.floor_break === undefined, ds);
    const c = (await post('/api/enemylib/new', { base: 'DLL_FCzombi', kind: 'clone' })).enemy;
    const cs = (await post('/api/enemylib/save', { enemy: Object.assign(c, { name: 'T Zombie boss', clone: Object.assign({}, c.clone, { boss: true }) }) })).enemy;
    made.push(cs.id);
    ok('save: a DLC clone made a boss', cs.clone.boss === true, cs.clone);

    // ---- the Boss section on the page
    frame = document.createElement('iframe');
    frame.style.cssText = 'position:fixed;left:-3000px;top:0;width:1000px;height:900px';
    frame.src = '/enemies';
    document.body.appendChild(frame);
    const w = await new Promise((res2, rej) => {
      const t0 = Date.now();
      const tick = () => { try { if (frame.contentWindow.renderBoss && frame.contentWindow.eval('S.lib && S.lib.basegame')) return res2(frame.contentWindow); } catch (e) { /* loading */ }
        if (Date.now() - t0 > 20000) rej(new Error('the Enemy Maker page did not load')); else setTimeout(tick, 100); };
      tick();
    });
    const doc = w.document, $ = (id) => doc.getElementById(id), PS = w.eval('S');
    const vis = (id) => !$(id).classList.contains('hidden');
    const realCheck = w.aiCheckSoon;
    w.aiCheckSoon = () => {};
    const pick = async (e) => { PS.cur = JSON.parse(JSON.stringify(e)); PS.dirty = false; await w.renderForm(); };
    const click = (id) => $(id).click();
    try {
      await pick(gs);
      ok('Gergoth copy: Boss section with both boxes off, no AI section', vis('f-boss-sec') && !$('f-boss').checked && vis('f-floor-lbl') && !$('f-floor').checked &&
        !vis('ai-sec') && /mini-boss/i.test($('f-boss-note').textContent), $('f-boss-note').textContent);
      click('f-boss');
      ok('ticking "boss": as its base again (not stored)', PS.cur.boss === undefined && PS.dirty);
      click('f-floor');
      ok('ticking "breaks the floor": as its base again', PS.cur.floor_break === undefined);
      click('f-floor');
      ok('unticking it: floor_break false', PS.cur.floor_break === false);
      await pick(ds);
      ok('Dullahan copy: "boss" ticked (made a boss), no floor box, its AI section stays', vis('f-boss-sec') && $('f-boss').checked && !vis('f-floor-lbl') && vis('ai-sec') &&
        /Made a boss/.test($('f-boss-note').textContent), $('f-boss-note').textContent);
      click('f-boss');
      ok('unticking: a normal enemy as its base (not stored)', PS.cur.boss === undefined);
      await pick(cs);
      ok('DLC clone made a boss: ticked, the note says to build again', $('f-boss').checked && /Build modules/.test($('f-boss-note').textContent));
      click('f-boss');
      ok('unticking: clone.boss dropped (as its base)', PS.cur.clone.boss === undefined && PS.cur.clone.name === cs.clone.name);
      click('f-boss');
      ok('ticking again: clone.boss true', PS.cur.clone.boss === true);
    } finally {
      w.aiCheckSoon = realCheck;
      try { PS.cur = null; PS.dirty = false; } catch (e) { /* gone */ }
    }
  } catch (e) {
    ok('ran to the end', false, e.stack || e.message);
  } finally {
    if (frame) frame.remove();
    for (const id of made) await post('/api/enemylib/delete', { id }).catch(() => {});
  }
  return out;
})();
