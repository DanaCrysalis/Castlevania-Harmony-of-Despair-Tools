// The boss setting of enemies made from scratch (enemies.js "Counts as the stage's boss" for kind "own": own.boss;
// server: enemylib.save / ownedit.validate; level side: ceFromLib, sanitizeProject, ceBossSet). In a hidden frame of
// the Enemy Maker; the enemy it makes is deleted at the end; its test pictures go to projects/assets as zz_ownboss_*.
// Run on an editor page:
//   await (await fetch('/static/tests/ownboss.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
(async () => {
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const post = (p, b) => api(p, { method: 'POST', body: JSON.stringify(b) });
  const made = [];
  let frame = null;
  const canvas = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), c); return c; };
  const pic = (color) => canvas(24, 32, (c) => { c.fillStyle = color; c.fillRect(4, 2, 16, 28); });
  const asFile = (c, name) => new Promise((res) => c.toBlob((b) => res(new File([b], name, { type: 'image/png' })), 'image/png'));
  try {
    frame = document.createElement('iframe');
    frame.style.cssText = 'position:fixed;left:-3000px;top:0;width:1500px;height:1000px';
    frame.src = '/enemies';
    document.body.appendChild(frame);
    const w = await new Promise((res, rej) => {
      const t0 = Date.now();
      const tick = () => { try { if (frame.contentWindow.renderBoss && frame.contentWindow.eval('S.lib && true')) return res(frame.contentWindow); } catch (e) { /* loading */ }
        if (Date.now() - t0 > 20000) rej(new Error('the Enemy Maker page did not load')); else setTimeout(tick, 100); };
      tick();
    });
    const d = w.document, $ = (id) => d.getElementById(id), PS = w.eval('S'), O = w.eval('OWN');
    const until = async (fn, ms = 15000) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { try { if (fn()) return true; } catch (e) { /* not yet */ } await new Promise((r) => setTimeout(r, 100)); } return false; };
    w.confirm = () => true;
    const fire = (el, ev) => el.dispatchEvent(new w.Event(ev, { bubbles: true }));
    $('em-kind').value = 'own'; fire($('em-kind'), 'change');
    $('em-new').click();
    ok('a new enemy from scratch', await until(() => PS.cur && PS.cur.kind === 'own'), PS.cur && PS.cur.kind);
    made.push(PS.cur.id);
    await w.ownAddFiles([await asFile(pic('#c03030'), 'zz_ownboss_f0.png'), await asFile(pic('#30a030'), 'zz_ownboss_f1.png')]);
    ok('two frames, packed', await until(() => PS.cur.own.frames.length === 2 && O.pack && O.pack.frames.length === 2));
    w.edit((x) => { x.own.anims = [{ name: 'idle', keys: [[0, 10], [1, 10]], loop: true }]; });
    w.renderBoss();
    ok('the boss setting shows for it, off', !$('f-boss-sec').classList.contains('hidden') && !$('f-boss').checked && !('boss' in PS.cur.own),
      $('f-boss-note').textContent);
    $('f-boss').checked = true; fire($('f-boss'), 'change');
    ok('on: own.boss true, the note says how', PS.cur.own.boss === true && /build it again/.test($('f-boss-note').textContent) &&
      /boss chest/.test($('f-boss-note').textContent), $('f-boss-note').textContent);
    $('f-boss').checked = false; fire($('f-boss'), 'change');
    ok('off: not written', !('boss' in PS.cur.own));
    $('f-boss').checked = true; fire($('f-boss'), 'change');
    $('em-save').click();
    ok('saved', await until(() => !PS.dirty), $('status').textContent);
    const lib = (await api('/api/enemylib')).enemies.find((e) => e.id === made[0]);
    ok('the library keeps own.boss', lib && lib.own.boss === true, lib && lib.own);
    const bad = await post('/api/enemylib/save', { enemy: Object.assign({}, lib, { own: Object.assign({}, lib.own, { boss: 'yes' }) }) }).catch((e) => ({ error: e.message }));
    ok('a damaged boss setting is refused by the save', bad.error && /boss/.test(bad.error), bad);
    const lc = ceFromLib(lib);
    ok('a level copy says it is a boss', lc.own && lc.own.boss === true && ceBossSet(lc) === true, lc.own);
    const level = (c) => ({ width: 10, height: 10, normal: { players: [], enemies: [], spawners: [], gimmicks: [] }, custom_enemies: [c] });
    const lv = level(Object.assign({ id: 'zb1' }, lc)), lv2 = level(Object.assign({ id: 'zb2' }, lc, { own: Object.assign({}, lc.own, { boss: 'yes' }) }));
    sanitizeProject(lv);
    sanitizeProject(lv2);
    const k1 = lv.custom_enemies[0], k2 = lv2.custom_enemies[0];
    ok('opening the level keeps it; a damaged one is dropped', k1 && k1.own.boss === true && k2 && !('boss' in k2.own), [k1 && k1.own, k2 && k2.own]);
    ok('a normal one made from scratch is not a boss', ceBossSet({ own: { name: 'DLL_Abcde' } }) === false);
  } catch (e) {
    ok('no exception', false, e.stack || String(e));
  } finally {
    if (frame) frame.remove();
    for (const id of made) await post('/api/enemylib/delete', { id }).catch(() => {});
  }
  ok('cleaned up', !(await api('/api/enemylib')).enemies.some((e) => made.includes(e.id)));
  return out;
})();
