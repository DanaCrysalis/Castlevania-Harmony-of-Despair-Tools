// An enemy's own gravity (the Enemy Maker's Gravity: hodlib/customenemies.clean_gravity, effective_gravity; the HoD
// proxy and the module's engine set the game's gravity scale +232 with it). The server first: saving (kept, 1 dropped,
// out of range / text / a variant / a class without collision refused), the test room's level copy, the AI preview's
// jump at several gravities (still the height asked) and the warning for a jump too high for a strong gravity; then the
// field on the Enemy Maker page in a hidden frame (shown for clones and base-game enemies, hidden for variants,
// disabled with a note for a class without collision; typing, a bad value, "As its base"). Run on an editor page:
//   await (await fetch('/static/tests/gravity.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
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
    const nb = (await post('/api/enemylib/new', { base: 'zombi', kind: 'basegame' })).enemy;
    ok('a new enemy has no gravity of its own (as its base)', nb.gravity === undefined, nb);
    const sb = (await post('/api/enemylib/save', { enemy: Object.assign(nb, { name: 'T Gravity', gravity: 2.004 }) })).enemy;
    made.push(sb.id);
    ok('save: gravity kept (2 decimals)', sb.gravity === 2, sb.gravity);
    const sb1 = (await post('/api/enemylib/save', { enemy: Object.assign({}, sb, { gravity: 1 }) })).enemy;
    ok('gravity 1 is "as its base": not stored', sb1.gravity === undefined, sb1.gravity);
    for (const [v, what] of [[0.1, 'below 0.25'], [3.5, 'above 3'], ['2', 'text'], [true, 'a boolean']])
      ok(`gravity ${what} is refused`, await fails('/api/enemylib/save', { enemy: Object.assign({}, sb, { gravity: v }) }, /gravity must be/));
    const na = (await post('/api/enemylib/new', { base: 'armc02', kind: 'basegame' })).enemy;
    ok('a class without collision of its own (the Bat): gravity refused', await fails('/api/enemylib/save', { enemy: Object.assign(na, { gravity: 2 }) }, /no collision of its own/));
    const nv = (await post('/api/enemylib/new', { base: 'DLL_FCzombi', kind: 'variant' })).enemy;
    ok('a variant: gravity refused (its base\'s shared code)', await fails('/api/enemylib/save', { enemy: Object.assign(nv, { gravity: 2 }) }, /module of their own or made from base-game/));
    const nc = (await post('/api/enemylib/new', { base: 'DLL_FCzombi', kind: 'clone' })).enemy;
    const sc = (await post('/api/enemylib/save', { enemy: Object.assign(nc, { name: 'T Gravity clone', gravity: 0.5 }) })).enemy;
    made.push(sc.id);
    ok('a clone: gravity kept', sc.gravity === 0.5, sc.gravity);
    const sb2 = (await post('/api/enemylib/save', { enemy: Object.assign({}, sb1, { gravity: 3 }) })).enemy;
    const room = (await post('/api/enemylib/arena', { id: sb2.id })).project;
    ok('the test room\'s level copy carries it (enemylib.to_level)', room.custom_enemies[0].gravity === 3, room.custom_enemies[0]);
    const roomc = (await post('/api/enemylib/arena', { id: sc.id })).project;
    ok('a clone\'s too', roomc.custom_enemies[0].gravity === 0.5, roomc.custom_enemies[0]);

    // ---- the AI preview: `jump 64` rises 64 px whatever its gravity (the preview uses its base's x its own)
    const rise = async (base, gravity) => {
      const r = await post('/api/enemylib/ai', { ai: { mode: 'replace', level: 'script', script: 'state a:\n    jump 64\n    wait 5\n' }, base, seconds: 3, gravity });
      const ys = r.trace.map((row) => row[2]);
      return { up: ys[ys.length - 1] - Math.min(...ys), warn: r.move_warnings };   // (from where it stands again: the first row is after the jump frame)
    };
    const res = {};
    for (const g of [null, 0.25, 0.5, 2, 3]) res[g] = await rise('zombi', g);
    // (the plain preview's rows come every 6 frames: its peak may be missed by up to 0.5 * 600 * k * 0.1^2 px)
    const near = (r, k) => Math.abs(r.up - 64) <= 1 + 0.75 * k;
    ok('preview: jump 64 rises 64 px (as near as its rows show) at gravity as its base, 0.25, 0.5, 2 and 3',
      near(res[null], 1) && near(res[0.25], 0.25) && near(res[0.5], 0.5) && near(res[2], 2) && near(res[3], 3), res);
    const pr = await rise('pros', 2);
    ok('preview: Persephone (its own 0.5) x 2: still 64 px', near(pr, 1), pr);
    const hi = await post('/api/enemylib/ai', { ai: { mode: 'replace', level: 'script', script: 'state a:\n    jump 900\n    wait 5\n' }, base: 'zombi', seconds: 1, gravity: 3 });
    const hi1 = await post('/api/enemylib/ai', { ai: { mode: 'replace', level: 'script', script: 'state a:\n    jump 900\n    wait 5\n' }, base: 'zombi', seconds: 1 });
    ok('the AI check warns that jump 900 is out of reach at gravity 3 (not at its base\'s)', hi.move_warnings.some((w) => /with gravity x3 its fastest jump rises about \d+ px/.test(w))
      && !hi1.move_warnings.some((w) => /fastest jump/.test(w)), [hi.move_warnings, hi1.move_warnings]);
    const bad = await post('/api/enemylib/ai', { ai: { mode: 'replace', level: 'script', script: 'state a:\n    jump 64\n    wait 5\n' }, base: 'zombi', seconds: 3, gravity: 'x' });
    const plain = await post('/api/enemylib/ai', { ai: { mode: 'replace', level: 'script', script: 'state a:\n    jump 64\n    wait 5\n' }, base: 'zombi', seconds: 3 });
    ok('preview: a gravity that is not a number counts as none (the same trace as without one)', JSON.stringify(bad.trace) === JSON.stringify(plain.trace));

    // ---- the field on the page
    frame = document.createElement('iframe');
    frame.style.cssText = 'position:fixed;left:-3000px;top:0;width:1000px;height:900px';
    frame.src = '/enemies';
    document.body.appendChild(frame);
    const w = await new Promise((res2, rej) => {
      const t0 = Date.now();
      const tick = () => { try { if (frame.contentWindow.renderGravity && frame.contentWindow.eval('S.lib && S.lib.basegame')) return res2(frame.contentWindow); } catch (e) { /* loading */ }
        if (Date.now() - t0 > 20000) rej(new Error('the Enemy Maker page did not load')); else setTimeout(tick, 100); };
      tick();
    });
    const d = w.document, $ = (id) => d.getElementById(id), PS = w.eval('S');
    const vis = (id) => !$(id).classList.contains('hidden');
    const realCheck = w.aiCheckSoon;
    let checks = 0;
    w.aiCheckSoon = () => { checks++; };
    const pick = async (e) => { PS.cur = JSON.parse(JSON.stringify(e)); PS.dirty = false; await w.renderForm(); };
    const type = (v) => { $('f-gravity').value = v; $('f-gravity').dispatchEvent(new w.Event('input', { bubbles: true })); $('f-gravity').dispatchEvent(new w.Event('change', { bubbles: true })); };
    try {
      await pick(sb2);
      ok('field: shown for a base-game enemy with its value, "As its base" on', vis('f-grav-sec') && !$('f-gravity').disabled && $('f-gravity').value === '3' &&
        !$('f-gravity-reset').disabled && /falls at ×3/.test($('f-gravity-base').textContent) && /pulls it down/.test($('f-gravity-note').textContent),
        [$('f-gravity').value, $('f-gravity-base').textContent]);
      checks = 0;
      type('0.5');
      ok('typing 0.5: stored, unsaved, the AI check runs again (the preview uses it)', PS.cur.gravity === 0.5 && PS.dirty && checks >= 1 && !$('f-gravity').classList.contains('err'));
      type('9');
      ok('typing 9: marked, not stored', PS.cur.gravity === 0.5 && $('f-gravity').classList.contains('err'));
      type('1');
      ok('typing 1: as its base (dropped)', PS.cur.gravity === undefined && $('f-gravity-reset').disabled);
      type('2');
      $('f-gravity-reset').click();
      ok('"As its base": dropped, the field empty', PS.cur.gravity === undefined && $('f-gravity').value === '' && /as its base/.test($('f-gravity-base').textContent));
      type('');
      ok('an empty field: as its base', PS.cur.gravity === undefined);
      await pick(Object.assign({}, sb2, { base: 'pros', gravity: 2 }));
      ok('Persephone: its own x0.5 named, the result x1', /own gravity is ×0\.5/.test($('f-gravity-base').textContent) && /×1 of a normal enemy/.test($('f-gravity-base').textContent),
        $('f-gravity-base').textContent);
      await pick(sc);
      ok('a clone: shown with its value, the note says it needs this tools\' modules', vis('f-grav-sec') && $('f-gravity').value === '0.5' && /Build modules/.test($('f-gravity-note').textContent));
      await pick(Object.assign({}, na, { id: 'zzgrv' }));
      ok('the Bat (no collision): shown but disabled, the note says why', vis('f-grav-sec') && $('f-gravity').disabled && $('f-gravity-reset').disabled &&
        /no collision of its own/.test($('f-gravity-note').textContent), $('f-gravity-note').textContent);
      await pick(Object.assign({}, nv, { id: 'zzgrw' }));
      ok('a variant: no Gravity section', !vis('f-grav-sec'));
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
