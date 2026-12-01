// Object list (O) test. Run on a freshly loaded editor page:
//   await (await fetch('/static/tests/objlist.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// Works on an unsaved throwaway level "ol_test" (nothing is written).
(async () => {
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  // (each wait ends with a frame: a hidden browser pane runs no animation frames, and the list refreshes on draw)
  const sleep = async (ms) => { await new Promise((r) => setTimeout(r, ms)); if (S.project) drawNow(); };
  const key = (k) => document.body.dispatchEvent(new KeyboardEvent('keydown', { key: k, code: 'Key' + k.toUpperCase(), bubbles: true }));
  for (let k = 0; k < 200 && !S.ready; k++) await sleep(100);
  const realConfirm = window.confirm;
  let asked = '';
  window.confirm = (m) => { asked = m; return true; };
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    S.dirty = false;
    $('btn-new').click();
    $('n-name').value = 'ol_test'; $('n-w').value = 120; $('n-h').value = 68;
    document.querySelector('#dlg-new button[value=ok]').click();
    await sleep(1200);
    fit();
    const pl = place(), E = (name, x, y, face = 0, cond = 0) => ({ name, x: (x << 1) | face, y: y | (cond << 14), flags: 0, params: '0000000000000000' });
    const zom = S.index.enemies.find((e) => e.name === 'asyu') ? 'asyu' : S.index.enemies[0].name;
    const other = S.index.enemies.find((e) => e.name !== zom && e.template.flags).name;
    pl.enemies.push(E(zom, 100, 200), E(zom, 300, 200, 1), E(zom, 500, 200, 0, 1), E('x1dr00', 700, 150));
    for (let x = 0; x < 120; x++) for (let y = 0; y < 68; y++) if (x < 20) S.project.hit[y * 120 + x] = (1 << 8);   // room 1 on the left
    const g = (name, x, y) => ({ name, x, y, flags: 0, params: '' });
    pl.gimmicks.push(g('switch', 200, 300), g('+shutterV', 260, 300), g('candle', 400, 100), g('candle', 420, 100));
    snapshot(); draw(); await sleep(50);

    setLayer('enemies'); key('o'); await sleep(50);
    ok('O shows the list', S.olist && document.body.classList.contains('olist') && getComputedStyle($('ol-pane')).display === 'block' &&
       $('cat-enemies').offsetParent === null);
    const groups = () => [...$('obj-list').querySelectorAll('li.ol-group')].map((li) => li.textContent);
    const rows = () => [...$('obj-list').querySelectorAll('li.ol-row')];
    ok('groups by type with counts', groups().length === 2 && groups().some((t) => t.includes(zom) && t.includes('×3')), groups());
    ok('rows (few types: open)', rows().length === 4, rows().length);
    ok('summary', /4 enemies and spawners, 2 types \(Normal\)/.test($('ol-sum').textContent), $('ol-sum').textContent);
    const r3 = rows().find((li) => li.textContent.startsWith('500, 200'));
    ok('row shows co-op, facing, room', r3 && /co-op/.test(r3.textContent) && /◀/.test(r3.textContent) && /outside rooms/.test(r3.textContent) &&
       rows().find((li) => li.textContent.startsWith('100, 200')).textContent.includes('room 1'), r3 && r3.textContent);
    r3.click(); await sleep(50);
    ok('click selects and centers', S.sel && S.sel.kind === 'enemy' && S.sel.i === 2 &&
       Math.abs(S.ox + view.width / S.zoom / 2 - 500) < 1 && Math.abs(S.oy + view.height / S.zoom / 2 - 200) < 1, [S.sel, S.ox, S.oy, view.width, view.height, S.zoom]);
    await sleep(50);
    ok('selected row highlighted', rows().find((li) => li.classList.contains('active')) === rows().find((li) => li.textContent.startsWith('500, 200')));

    $('cat-filter').value = zom.slice(0, 3); $('cat-filter').dispatchEvent(new Event('input')); await sleep(30);
    ok('search filters', groups().length === 1 && /3 of 4/.test($('ol-sum').textContent), [groups(), $('ol-sum').textContent]);
    $('cat-filter').value = ''; $('cat-filter').dispatchEvent(new Event('input')); await sleep(30);

    // edits show up (an arrow nudge moves the selected one)
    document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', code: 'ArrowRight', bubbles: true }));
    await sleep(10); await sleep(250);   // (the frame after the edit starts the refresh)
    ok('edits refresh the list', rows().some((li) => li.textContent.startsWith('501, 200')), rows().map((l) => l.textContent));

    // replace a type
    const grp = () => [...$('obj-list').querySelectorAll('li.ol-group')].find((li) => li.textContent.includes(zom));
    grp().querySelector('[data-act=replace]').click(); await sleep(30);
    ok('replace row', !!$('ol-to') && document.activeElement === $('ol-to'));
    $('ol-to').value = 'no_such_type'; $('obj-list').querySelector('[data-act=replace-go]').click(); await sleep(30);
    ok('unknown type refused', place().enemies.filter((e) => e.name === zom).length === 3 && !!$('ol-to'));
    const undo0 = S.undo.length;
    $('ol-to').value = other;
    $('ol-to').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); await sleep(30);
    const tmpl = S.index.enemies.find((e) => e.name === other).template, usual = usualFlags(S.index.enemies.find((e) => e.name === other));
    const rep = place().enemies.filter((e) => e.name === other);
    ok('replace changes every one', rep.length === 3 && !place().enemies.some((e) => e.name === zom), place().enemies.map((e) => e.name));
    ok('replace keeps position, facing, co-op', rep[1].x === ((300 << 1) | 1) && rep[2].y === (200 | (1 << 14)) && rep[0].x >> 1 === 100);
    ok('replace takes the type\'s usual flags', rep.every((e) => e.flags === usual && e.params === tmpl.params), [rep[0].flags, usual]);
    ok('replace is one undo step', S.undo.length === undo0 + 1 && !$('ol-to'));
    restore(S.undo, S.redo); await sleep(30);
    ok('undo brings them back', place().enemies.filter((e) => e.name === zom).length === 3);

    // delete a type
    asked = '';
    [...$('obj-list').querySelectorAll('li.ol-group')].find((li) => li.textContent.includes('x1dr00')).querySelector('[data-act=delete]').click(); await sleep(30);
    ok('delete a type', !place().enemies.some((e) => e.name === 'x1dr00') && place().enemies.length === 3 && /Delete all 1 x1dr00\?/.test(asked), asked);

    // gimmicks: a trigger takes what it drives
    setLayer('gimmicks'); await sleep(30);
    ok('gimmick list', groups().length === 3 && rows().length === 4 && rows().some((li) => li.textContent.startsWith('› ')), groups());
    [...$('obj-list').querySelectorAll('li.ol-group')].find((li) => li.textContent.includes('switch')).querySelector('[data-act=delete]').click(); await sleep(30);
    ok('deleting a trigger type takes what it drives', place().gimmicks.length === 2 && /and the 1 object they drive/.test(asked), asked);
    ok('gimmicks have no replace', !$('obj-list').querySelector('[data-act=replace]'));

    // the other difficulty
    $('sel-mode').value = 'hard'; $('sel-mode').dispatchEvent(new Event('change')); await sleep(50);
    ok('follows the difficulty', /0 gimmicks, 0 types \(Hard\)/.test($('ol-sum').textContent) && /Nothing placed/.test($('obj-list').textContent), $('ol-sum').textContent);
    $('sel-mode').value = 'normal'; $('sel-mode').dispatchEvent(new Event('change')); await sleep(50);

    // many types start folded
    for (const n of S.index.gimmicks.slice(0, 5)) place().gimmicks.push(g(n.name, 50, 50));
    touch(); await sleep(10); await sleep(250);
    ok('many types start folded', rows().length === 0 && groups().length >= 4, groups().length);
    [...$('obj-list').querySelectorAll('li.ol-group')][0].click(); await sleep(30);
    ok('a type unfolds', rows().length >= 1);

    // review fixes: escaped glyphs, spawners, locks, folding under a search, focus
    place().gimmicks.push(g('<xx', 60, 60)); touch(); await sleep(10); await sleep(250);
    ok('names are escaped', !$('obj-list').querySelector('xx') && $('obj-list').textContent.includes('<xx'));
    setLayer('enemies'); await sleep(30);
    const sps = S.index.spawners, sa = sps.find((a) => sps.some((b) => b.template.params.slice(4) !== a.template.params.slice(4)));
    const sb = sps.find((b) => b.name !== sa.name && b.template.params.slice(4) !== sa.template.params.slice(4));
    place().spawners.push(Object.assign(clone(sa.template), { x1: 200, x2: 300, y1: 100, y2: 110, params: '0a03' + sa.template.params.slice(4) }));
    touch(); await sleep(10); await sleep(250);
    const sg = () => [...$('obj-list').querySelectorAll('li.ol-group')].find((li) => li.dataset.group === 'spawner:' + sa.name);
    sg().querySelector('[data-act=replace]').click(); await sleep(30);
    $('cat-filter').focus(); $('cat-filter').value = ''; $('cat-filter').dispatchEvent(new Event('input')); await sleep(30);
    ok('the replace box does not take the focus', document.activeElement === $('cat-filter'));
    $('ol-to').value = sb.name; $('ol-to').dispatchEvent(new Event('input', { bubbles: true }));
    touch(); await sleep(10); await sleep(250);
    ok('the replace box keeps what was typed', $('ol-to') && $('ol-to').value === sb.name);
    $('obj-list').querySelector('[data-act=replace-go]').click(); await sleep(30);
    const sp = place().spawners[place().spawners.length - 1];
    ok('a spawner keeps its totals and takes the new type\'s settings', sp.name === sb.name && sp.params === '0a03' + sb.template.params.slice(4), [sp.params, sb.template.params]);
    S.locked.add('enemies'); S.sel = null;
    rows()[0].click(); await sleep(30);
    ok('a locked layer\'s objects are not selected', !S.sel);
    const n0 = place().enemies.length;
    $('obj-list').querySelector('li.ol-group [data-act=delete]').click(); await sleep(30);
    ok('a locked layer\'s types are not deleted', place().enemies.length === n0 && place().spawners.length > 0);
    S.locked.delete('enemies');
    // a row from before an edit (the list not rebuilt yet) does not select another object
    const r0 = rows()[0], k0 = r0.dataset.key.split(':');
    listOf(k0[0]).splice(+k0[1], 0, listOf(k0[0]).find((o) => o.name !== r0.dataset.name) || { ...clone(listOf(k0[0])[+k0[1]]), name: 'zz_other' });
    S.sel = null; r0.click(); await sleep(30);
    ok('a stale row selects nothing', !S.sel);
    listOf(k0[0]).splice(+k0[1], 1); await sleep(30);
    setLayer('fg'); key('o'); await sleep(30);
    ok('O from another layer shows the list', S.olist && S.layer === 'enemies');
    $('cat-filter').value = sb.name.slice(0, 4); $('cat-filter').dispatchEvent(new Event('input')); await sleep(30);
    const before = rows().length;
    $('obj-list').querySelector('li.ol-group').click(); await sleep(30);
    ok('a group folds while searching', before > 0 && rows().length < before, [before, rows().length]);
    $('cat-filter').value = ''; $('cat-filter').dispatchEvent(new Event('input')); await sleep(30);
    setLayer('gimmicks'); await sleep(30);

    key('o'); await sleep(30);
    ok('O again shows the catalog', !S.olist && $('cat-gimmicks').offsetParent !== null);
  } catch (e) { ok('exception', false, e.stack); }
  finally { window.confirm = realConfirm; S.dirty = false; }
  return out;
})();
