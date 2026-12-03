// Gimmick pictures, moving-floor routes, map labels and the wiki's enemy names. Run on a freshly loaded editor page
// (needs the level suite_ch1, Chapter 1 copied whole by tests/testlevel.js):
//   await (await fetch('/static/tests/gimmicks.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// Nothing is changed or saved (apart from tests/testlevel.js making its level the first time): it only selects, filters and draws.
(async () => {
  const LEVEL = await (await fetch('/static/tests/testlevel.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t));   // (Chapter 1, copied from this PC's game files)
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const sleep = async (ms) => { await new Promise((r) => setTimeout(r, ms)); if (S.project) drawNow(); };
  const until = async (fn, ms = 8000) => { for (let t = 0; t < ms; t += 50) { if (fn()) return true; await sleep(50); } return !!fn(); };
  const open = async (name) => {
    S.dirty = false; S.edits = 0;
    const sel = $('sel-project'); sel.value = name; await openNamed(name);   // (awaited: the page may have opened it already)
    for (let k = 0; k < 100 && !(S.project && S.project.name === name && S.savedAs === name); k++) await sleep(100);
    await sleep(300);
  };
  const hex = (words) => words.map((w) => (w >>> 0).toString(16).padStart(8, '0')).join('');
  const pt = (x, y) => [x & 0xFFFF, y & 0xFFFF];
  // alpha mirror symmetry of a picture (1 = the same flipped left/right)
  const symmetry = (m) => {
    const c = document.createElement('canvas'); c.width = m.w; c.height = m.h;
    const g = c.getContext('2d'); g.drawImage(m.im, 0, 0, m.w, m.h, 0, 0, m.w, m.h);
    const a = g.getImageData(0, 0, m.w, m.h).data;
    let same = 0, n = 0;
    for (let y = 0; y < m.h; y++) for (let x = 0; x < m.w >> 1; x++) {
      const l = a[(y * m.w + x) * 4 + 3] > 0, r = a[(y * m.w + m.w - 1 - x) * 4 + 3] > 0;
      if (l || r) { n++; if (l === r) same++; }
    }
    return n ? same / n : 0;
  };
  const avg = (m) => {   // mean colour of the visible pixels of a picture's first frame
    const c = document.createElement('canvas'); c.width = m.w; c.height = m.h;
    const g = c.getContext('2d'); g.drawImage(m.im, 0, 0, m.w, m.h, 0, 0, m.w, m.h);
    const a = g.getImageData(0, 0, m.w, m.h).data, s = [0, 0, 0];
    let n = 0;
    for (let i = 0; i < a.length; i += 4) if (a[i + 3]) { s[0] += a[i]; s[1] += a[i + 1]; s[2] += a[i + 2]; n++; }
    return s.map((v) => v / Math.max(1, n));
  };
  for (let k = 0; k < 200 && !S.ready; k++) await sleep(100);
  const realConfirm = window.confirm;
  window.confirm = () => true;
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    await open(LEVEL);
    ok('Chapter 1 copy opened', S.project && S.project.name === LEVEL);
    S.mode = 'normal';

    // ---- names from the Castlevania wiki's Harmony of Despair bestiary
    ok('enemy names: common name and label', enemyName('axe_am') === 'Axe Knight' && enemyName('fafni') === 'Gergoth' && enemyName('armc02') === 'Bat' &&
       enemyLabel('minoHD') === 'Minotaur (minoHD)' && enemyName('no_such') === '' && enemyLabel('no_such') === 'no_such');
    const unnamed = S.index.enemies.map((e) => e.name).filter((n) => !enemyName(n));
    ok('enemy names: nearly every enemy type has one (the rest are not in the bestiary)', unnamed.length <= 4, unnamed);

    setLayer('enemies'); objListShow(false); $('cat-filter').value = ''; renderCatalog(); await sleep(50);
    const rows = [...$('cat-enemies').querySelectorAll('li')];
    const shown = rows.map((li) => (li.querySelector('.nm2 > span') || li.querySelector('.item')).textContent.trim());
    ok('catalog: rows carry the internal name and show the common one first', rows.every((li) => li.dataset.name) &&
       rows.find((li) => li.dataset.name === 'axe_am').querySelector('.nm2 > span').textContent === 'Axe Knight' &&
       rows.find((li) => li.dataset.name === 'axe_am').querySelector('.nm2 > .small').textContent === 'axe_am', shown.slice(0, 5));
    ok('catalog: sorted by the name shown', shown.every((t, i) => !i || shown[i - 1].localeCompare(t, undefined, { sensitivity: 'base' }) <= 0), shown.slice(0, 8));
    ok('catalog: tooltip says both names', /^Gergoth \(fafni\)/.test(rows.find((li) => li.dataset.name === 'fafni').title));
    $('cat-filter').value = 'gergoth'; renderCatalog();
    ok('catalog: search by common name', [...$('cat-enemies').querySelectorAll('li')].map((li) => li.dataset.name).join() === 'fafni');
    $('cat-filter').value = 'axe_am'; renderCatalog();
    ok('catalog: search by internal name still works', [...$('cat-enemies').querySelectorAll('li')].some((li) => li.dataset.name === 'axe_am'));
    $('cat-filter').value = ''; renderCatalog();

    objListShow(true); renderObjList(); await sleep(50);
    const grp = (name) => $('obj-list').querySelector(`li.ol-group[data-group="enemy:${name}"]`);
    ok('objects list: common name over internal name and count', grp('axe_am') && grp('axe_am').querySelector('.nm2 > span').textContent === 'Axe Knight' &&
       /axe_am\s*×\d+/.test(grp('axe_am').querySelector('.nm2 > .small').textContent) && grp('axe_am').title === 'Axe Knight (axe_am)',
       grp('axe_am') && grp('axe_am').textContent);
    $('cat-filter').value = 'minotaur'; $('cat-filter').dispatchEvent(new Event('input')); await sleep(30);
    const fg = [...$('obj-list').querySelectorAll('li.ol-group')].map((li) => li.dataset.group);
    ok('objects list: search by common name', fg.length === 1 && fg[0] === 'enemy:minoHD', fg);
    $('cat-filter').value = ''; $('cat-filter').dispatchEvent(new Event('input')); await sleep(30);
    objListShow(false);

    const ax = place().enemies.findIndex((e) => e.name === 'axe_am');
    S.sel = { kind: 'enemy', i: ax }; showProps();
    ok('inspector: common name first, internal name after', /^Axe Knight\s*axe_am/.test($('props-kind').textContent), $('props-kind').textContent);
    ok('inspector: type suggestions are labelled with common names', [...$('all-names').options].some((o) => o.value === 'amala' && o.label === 'Amalaric Sniper'));

    // ---- colours and mirrored parts of the extracted pictures
    ok('pictures: axe knight is blue, mermen are red (palette bytes are B, G, R)', await until(() => enemySprite('axe_am') && enemySprite('fm68')) &&
       (() => { const a = avg(enemySprite('axe_am')), f = avg(enemySprite('fm68')); return a[2] > a[0] && f[0] > f[2]; })(),
       [enemySprite('axe_am') && avg(enemySprite('axe_am')).map(Math.round), enemySprite('fm68') && avg(enemySprite('fm68')).map(Math.round)]);
    const gear = await until(() => gimmickSprite('gear0', hex([0]))) && gimmickSprite('gear0', hex([0]));
    const bell = await until(() => gimmickSprite('bell')) && gimmickSprite('bell');
    const stand = await until(() => gimmickSprite('menuSwitch')) && gimmickSprite('menuSwitch');
    ok('pictures: mirrored parts face the right way (gear, bell, menu stand are symmetric)', gear && bell && stand &&
       symmetry(gear) > 0.95 && symmetry(bell) > 0.9 && symmetry(stand) > 0.9,
       [gear && symmetry(gear).toFixed(3), bell && symmetry(bell).toFixed(3), stand && symmetry(stand).toFixed(3)]);
    ok('pictures: image URLs carry a version (no stale cached picture after re-extracting)', gear && /\?v=[0-9a-f]{10}$/.test(gear.im.src), gear && gear.im.src);

    // ---- gimmick pictures on the map and in the lists
    ok('gimmick pictures: index loaded with variants', GSPR.index && Object.keys(GSPR.index).length >= 40 && GSPR.index.treasureBox.word === 0 &&
       Object.keys(GSPR.index.candle.variants).length >= 30);
    await until(() => gimmickSprite('treasureBox', hex([3])) && gimmickSprite('treasureBox', hex([0])));
    ok('gimmick pictures: a parameter word picks the look (chest style)', gimmickSprite('treasureBox', hex([3])).image === 'treasureBox@3.png' &&
       gimmickSprite('treasureBox', hex([0])).image === 'treasureBox@0.png' && gimmickSprite('treasureBox', hex([99])).image === GSPR.index.treasureBox.file.replace('.json', '.png'));
    const G = place().gimmicks, ents = entities();
    const box = (i) => iconBox(ents.find((e) => e.kind === 'gimmick' && e.i === i));
    const chest = G.findIndex((o) => baseName(o.name) === 'treasureBox' && o.x);
    await until(() => box(chest).spr);
    const cb = box(chest);
    ok('gimmick pictures: a chest stands on its spot (the game pivot, at its foot)', cb.spr && cb.x + cb.spr.origin[0] === Math.round(G[chest].x) &&
       cb.y + cb.spr.origin[1] === Math.round(GY(G[chest].y)) && cb.spr.origin[1] >= cb.spr.h - 4, [cb.x, cb.y, cb.spr && cb.spr.origin, cb.spr && cb.spr.h, G[chest].x, GY(G[chest].y)]);
    const mf = G.findIndex((o) => baseName(o.name) === 'moveFloor' && moveFloorPath(o).pts.length === 3);
    await until(() => box(mf).spr);
    const mb = box(mf), p0 = moveFloorPath(G[mf]).pts[0];
    ok('moving floor: drawn at its route start, not at 0,0', mb.spr && mb.x + mb.spr.origin[0] === p0[0] && mb.y === p0[1], [mb.x, mb.y, p0]);
    const lift = G.findIndex((o) => baseName(o.name) === 'elevator');
    await until(() => box(lift).spr);
    ok('lift: drawn at the top stop of its shaft', box(lift).spr && box(lift).at.x === 2616 && box(lift).at.y === 224, box(lift).at);
    setLayer('gimmicks'); objListShow(false); renderCatalog(); await sleep(50);
    ok('gimmick catalog shows pictures', await until(() => { renderCatalog(); const im = $('cat-gimmicks').querySelector('li[data-name="bell"] img'); return im && im.src.startsWith('data:'); }));
    S.sel = { kind: 'gimmick', i: mf }; showProps();
    ok('inspector shows the gimmick picture', await until(() => { showProps(); return !!$('props-icon').querySelector('img'); }));

    // ---- routes: how far moving floors go, and how long it takes
    const path = moveFloorPath(G[mf]);
    ok('route of Chapter 1 floor: 3 points, back and forth at 90 px/s', path.pts.length === 3 && !path.loop && path.speed === 90 && path.start === 0, path);
    const back = moveFloorPath({ params: hex([0, 0, 1, -40, 0, ...pt(100, 50), ...pt(100, -20)]) });
    ok('route: negative speed back and forth starts at the last point; points are signed', back.start === 1 && back.pts[1][1] === -20 && back.speed === -40, back);
    const scratch = document.createElement('canvas').getContext('2d');
    let drew = 0;
    const realFill = scratch.fillText.bind(scratch);
    scratch.fillText = (...a) => { drew++; return realFill(...a); };
    const labels = drawGimmickPaths(scratch, 1).map((l) => l.text);
    ok('route labels: distance and time each way', labels.includes('264 px · 2.9 s each way') && labels.includes('↔ 128 px · 2.6 s each way') &&
       labels.includes('↕ 176 px · 3.5 s each way'), labels.slice(0, 6));
    ok('route labels: the lift and the sluice water', labels.includes('lift ↕ 1520 px (on: down, off: up)') && labels.includes('water (full)') &&
       labels.includes('fills when the sluice opens'));
    ok('route labels are returned, not drawn under the pictures', drew === 0, drew);
    const keep = G.slice();
    G.push({ name: 'moveFloor', x: 0, y: 0, flags: 0, params: hex([3, 1, 1, 50, 0, ...pt(100, 100), ...pt(200, 100), ...pt(200, 200), ...pt(100, 200)]) },
           { name: 'moveFloor', x: 0, y: 0, flags: 0, params: hex([3, 0, 1, 0, 0, ...pt(300, 100), ...pt(364, 100)]) });
    const more = drawGimmickPaths(scratch, 1).map((l) => l.text);
    G.length = 0; G.push(...keep);
    ok('route labels: a loop gives the round trip; speed 0 says still', more.includes('loop 400 px · 8.0 s round') && more.includes('↔ 64 px · still'), more.slice(-4));

    // ---- map labels: drawn last, no pile-ups, short names when zoomed out
    const seen = [], realText = vctx.fillText;
    vctx.fillText = function (text, x, y) { seen.push({ text: String(text), x, y, w: this.measureText(text).width, font: this.font }); return realText.apply(this, arguments); };
    try {
      S.sel = null; showProps();
      // two knights standing almost on top of each other (their labels would run into one another)
      const knights = place().enemies.map((e, i) => ({ i, x: e.x >> 1, y: e.y & 0x3FFF, name: e.name })).filter((k) => k.name === 'axe_am');
      const pair = knights.flatMap((a) => knights.filter((b) => b.i > a.i && Math.abs(a.x - b.x) < 60 && Math.abs(a.y - b.y) < 8).map((b) => [a, b]))[0];
      const look = (z) => { setZoom(z, false); S.ox = pair[0].x - view.width / (2 * z); S.oy = pair[0].y - view.height / (2 * z); seen.length = 0; drawNow(); return seen.slice(); };
      const far = look(0.5).filter((s) => /Knight/.test(s.text));
      ok('map labels zoomed out: common name only', far.length && far.every((s) => s.text === 'Axe Knight'), far.map((s) => s.text).slice(0, 4));
      const rects = far.map((s) => [s.x - 4, s.y - 18, s.x + s.w + 4, s.y + 6]);   // (a label's box at 50 %: 22 px text, 4 px margin)
      const overlap = rects.some((r, i) => rects.some((q, j) => j > i && r[0] < q[2] && r[2] > q[0] && r[1] < q[3] && r[3] > q[1]));
      const spots = pair.map((k) => { const b = iconBox(entities().find((e) => e.kind === 'enemy' && e.i === k.i)); return [b.x + b.w + 2 / 0.5, b.y + 10 / 0.5]; });
      const atPair = far.filter((s) => spots.some(([x, y]) => Math.abs(s.x - x) < 1 && Math.abs(s.y - y) < 1));
      ok('map labels zoomed out: two knights side by side show one name, and no labels overlap', pair && !overlap && atPair.length === 1,
         [pair && pair.map((k) => [k.x, k.y]), atPair.length, overlap]);
      const near = look(1.5).filter((s) => /Knight/.test(s.text));
      ok('map labels zoomed in: both names', near.length && near.every((s) => s.text === 'Axe Knight (axe_am)'), near.map((s) => s.text).slice(0, 3));
    } finally { vctx.fillText = realText; }
  } catch (e) { ok('exception', false, e.stack); }
  finally {
    window.confirm = realConfirm;
    $('cat-filter').value = ''; S.sel = null; showProps();
    S.dirty = false;
  }
  return out;
})();
