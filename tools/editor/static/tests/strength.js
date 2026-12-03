// Enemy strength per difficulty, Make Hard from Normal (Level settings) and the inspector's On Hard / On Normal row.
// Run on a freshly loaded editor page
// (needs the level suite_ch1, which tests/testlevel.js copies from Chapter 1, whose set files carry the game's
// strength: Normal x1, Hard 4 4 1 2.75 4 2):
//   await (await fetch('/static/tests/strength.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// It changes the level only in memory and reloads it from disk at the end, unsaved.
(async () => {
  const LEVEL = await (await fetch('/static/tests/testlevel.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t));
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const sleep = async (ms) => { await new Promise((r) => setTimeout(r, ms)); if (S.project) drawNow(); };
  const same = (a, b) => a.length === b.length && a.every((x, i) => Math.abs(x - b[i]) < 1e-6);
  const open = async (name) => {
    S.dirty = false; S.edits = 0;
    const sel = $('sel-project'); sel.value = name; await openNamed(name);   // (awaited: the page may have opened it already)
    for (let k = 0; k < 100 && !(S.project && S.project.name === name && S.savedAs === name); k++) await sleep(100);
    await sleep(300);
  };
  const realConfirm = window.confirm;
  for (let k = 0; k < 200 && !S.ready; k++) await sleep(100);
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    await open(LEVEL);
    const p = S.project, CH1_HARD = [4, 4, 1, 2.75, 4, 2];
    ok('Chapter 1 copy: Normal strength ×1', same(strengthOf(p.normal, 'normal'), [1, 1, 1, 1, 1, 1]), strengthOf(p.normal, 'normal'));
    ok('Chapter 1 copy: Hard strength is Chapter 1\'s Hard', same(strengthOf(p.hard, 'hard'), CH1_HARD), strengthOf(p.hard, 'hard'));
    ok('hex round trip', same(strengthOf({ player_floats: strengthHex([1.5, 2, 3, 4.25, 5, 6]) }, 'normal'), [1.5, 2, 3, 4.25, 5, 6]));
    ok('empty or broken values fall back to the defaults', same(strengthOf({ player_floats: '' }, 'hard'), CH1_HARD) &&
       same(strengthOf({ player_floats: 'zz' }, 'normal'), [1, 1, 1, 1, 1, 1]) && same(strengthOf({ player_floats: strengthHex([0, 1, 1, 1, 1, 1]) }, 'hard'), CH1_HARD));

    // the table in Level settings
    $('btn-level').click(); await sleep(200);
    const cell = (mode, i) => document.querySelector(`#l-str tr[data-mode="${mode}"] input[data-i="${i}"]`);
    ok('the table shows both rows of six', document.querySelectorAll('#l-str input[data-i]').length === 12);
    ok('… with the level\'s values', +cell('hard', 0).value === 4 && +cell('hard', 3).value === 2.75 && +cell('normal', 0).value === 1);
    cell('hard', 0).value = '6'; cell('hard', 0).dispatchEvent(new Event('change', { bubbles: true }));
    ok('editing a Hard value changes only Hard', strengthOf(p.hard, 'hard')[0] === 6 && strengthOf(p.normal, 'normal')[0] === 1, strengthOf(p.hard, 'hard'));
    cell('normal', 1).value = '0'; cell('normal', 1).dispatchEvent(new Event('change', { bubbles: true }));
    ok('a value of 0 is refused and shown back', strengthOf(p.normal, 'normal')[1] === 1 && +cell('normal', 1).value === 1);

    // the copy button keeps the other difficulty's strength
    S.mode = 'normal'; $('sel-mode') && ($('sel-mode').value = 'normal');
    $('btn-copy-mode').click(); await sleep(100);
    ok('copy Normal → Hard keeps Hard\'s strength', strengthOf(p.hard, 'hard')[0] === 6 && S.project.hard.enemies.length === S.project.normal.enemies.length,
       strengthOf(S.project.hard, 'hard'));

    // Make Hard from Normal: a plain copy
    S.project.hard.enemies.push({ x: 2, y: 2, name: 'zombi', flags: 0, params: '' });   // (something only Hard had)
    let asked = '';
    window.confirm = (m) => { asked = m; return true; };
    ok('no swap checkbox any more', !$('l-hard-swaps'));
    $('btn-make-hard').click(); await sleep(100);
    const h = S.project.hard;
    ok('it asked first, naming the strength kept', /copy of Normal/.test(asked) && /keeps its own enemy strength/.test(asked), asked);
    ok('Hard has exactly Normal\'s enemies, spawners and gimmicks', JSON.stringify(h.enemies) === JSON.stringify(S.project.normal.enemies) &&
       h.spawners.length === S.project.normal.spawners.length && h.gimmicks.length === S.project.normal.gimmicks.length);
    ok('Hard keeps its own strength', strengthOf(h, 'hard')[0] === 6);
    ok('Hard is a copy, not the same object', h !== S.project.normal && h.enemies !== S.project.normal.enemies);
    window.confirm = () => false;
    const before = S.project.hard;
    $('btn-make-hard').click(); await sleep(100);
    ok('Cancel changes nothing', S.project.hard === before);

    // the inspector's On Hard row
    const modeTo = (m) => { $('sel-mode').value = m; $('sel-mode').dispatchEvent(new Event('change')); };
    modeTo('normal');
    const ni = S.project.normal.enemies.findIndex((e) => e.name === 'axe_am');
    const ei = ni >= 0 ? ni : 0, e0 = S.project.normal.enemies[ei];
    S.sel = { kind: 'enemy', i: ei }; showProps(); await sleep(50);
    ok('the row shows the same enemy on Hard', !$('p-other').classList.contains('hidden') && $('p-other-label').textContent === 'On Hard' &&
       $('p-other-name').value === e0.name && $('p-other-act').textContent === 'Remove' && /out of Hard/.test($('p-other-act').title), [$('p-other-label').textContent, $('p-other-name').value]);
    $('p-other-name').value = 'troop'; $('p-other-name').dispatchEvent(new Event('change'));
    const hi = S.project.hard.enemies.findIndex((e) => e.x === e0.x && e.y === e0.y);
    ok('a type typed there changes it on Hard only', S.project.hard.enemies[hi].name === 'troop' && S.project.normal.enemies[ei].name === e0.name);
    $('p-other-name').value = 'bad name!'; $('p-other-name').dispatchEvent(new Event('change'));
    ok('a bad name is refused', S.project.hard.enemies[hi].name === 'troop' && $('p-other-name').value === 'troop');
    const nh = S.project.hard.enemies.length;
    $('p-other-act').click(); await sleep(50);
    ok('Remove from Hard: Normal only', S.project.hard.enemies.length === nh - 1 && counterpartOf(S.project.normal.enemies[ei]) < 0 &&
       $('p-other-act').textContent === 'Add' && /on Hard too/.test($('p-other-act').title) && $('p-other-name').placeholder === 'not on Hard');
    $('p-other-act').click(); await sleep(50);
    ok('Add to Hard: back, same type', S.project.hard.enemies.length === nh && S.project.hard.enemies[counterpartOf(S.project.normal.enemies[ei])].name === e0.name);
    modeTo('hard');
    const hj = S.project.hard.enemies.findIndex((e) => e.x === e0.x && e.y === e0.y);
    S.sel = { kind: 'enemy', i: hj }; showProps(); await sleep(50);
    ok('editing Hard, the row is On Normal', $('p-other-label').textContent === 'On Normal' && $('p-other-name').value === e0.name);
    // two enemies stacked on one spot, one of them taken out of the other difficulty: not matched to its neighbour
    modeTo('normal');
    const N = S.project.normal.enemies, H = S.project.hard.enemies;
    N.push({ x: 4000, y: 300, name: 'DLL_FCaltair', flags: 0, params: '' }, { x: 4000, y: 300, name: 'DLL_FCnomi', flags: 1, params: '' });
    H.push({ x: 4000, y: 300, name: 'DLL_FCaltair', flags: 0, params: '' });
    ok('stacked: the rider taken out of Hard shows as not on Hard', counterpartOf(N[N.length - 1]) < 0);
    ok('stacked: its mount still finds its own partner', H[counterpartOf(N[N.length - 2])].name === 'DLL_FCaltair');
    H[H.length - 1].name = 'troop';
    ok('a swapped one is still found (the only type left unmatched)', counterpartOf(N[N.length - 2]) === H.length - 1);
    N.splice(N.length - 2, 2); H.pop();
    modeTo('hard');
    S.sel = { kind: 'gimmick', i: 0 }; showProps(); await sleep(50);
    ok('not shown for gimmicks', $('p-other').classList.contains('hidden'));
    modeTo('normal'); S.sel = null; showProps();

    // the level check
    setStrength('hard', strengthOf(S.project.normal, 'normal'));
    ok('the check warns when Hard is no stronger than Normal', validate().some((t) => /Hard enemies are no stronger/.test(t)));
    $('l-str-default').click(); await sleep(50);
    ok('Defaults: both empty, Hard back to Chapter 1\'s Hard', !S.project.normal.player_floats && !S.project.hard.player_floats &&
       same(strengthOf(S.project.hard, 'hard'), CH1_HARD));
    ok('… and the warning is gone', !validate().some((t) => /Hard enemies are no stronger/.test(t)));

    // from a chapter
    const sel = $('l-str-from');
    ok('the chapter list is filled', sel.querySelectorAll('option[value="stage00_03"]').length === 1);
    sel.value = 'stage00_03'; sel.dispatchEvent(new Event('change'));
    for (let k = 0; k < 30 && same(strengthOf(S.project.hard, 'hard'), CH1_HARD); k++) await sleep(100);
    ok('Set from Chapter 4 (stage00_03): its Normal and Hard', same(strengthOf(S.project.normal, 'normal'), [2.5, 2.5, 1, 1, 1, 1]) &&
       same(strengthOf(S.project.hard, 'hard'), [5.5, 4.5, 1.25, 2, 2, 2]), [strengthOf(S.project.normal, 'normal'), strengthOf(S.project.hard, 'hard')]);
    ok('… shown in the table', +cell('hard', 0).value === 5.5 && +cell('normal', 0).value === 2.5);
  } catch (e) {
    ok('no exception', false, String(e && e.stack || e));
  } finally {
    window.confirm = realConfirm;
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    await open(LEVEL);   // (back as saved: nothing here was saved)
  }
  const failed = out.filter((r) => !r[1]);
  console.table(out);
  return `strength: ${out.length - failed.length}/${out.length} passed` + (failed.length ? '\n' + failed.map((r) => `FAIL ${r[0]}: ${r[2]}`).join('\n') : '');
})();
