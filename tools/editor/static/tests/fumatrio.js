// Level check: the Fuma trio (Oxocutioner, Chimyriad, Decapiclops) only act in their own DLC stage layout. Run on a freshly
// loaded editor page (needs suite_ch1, which tests/testlevel.js copies from Chapter 1):
//   await (await fetch('/static/tests/fumatrio.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// It changes the level only in memory and reloads it from disk at the end, unsaved.
(async () => {
  const LEVEL = await (await fetch('/static/tests/testlevel.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t));
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const sleep = async (ms) => { await new Promise((r) => setTimeout(r, ms)); if (S.project) drawNow(); };
  const open = async (name) => {
    S.dirty = false; S.edits = 0;
    const sel = $('sel-project'); sel.value = name; await openNamed(name);   // (awaited: the page may have opened it already)
    for (let k = 0; k < 100 && !(S.project && S.project.name === name && S.savedAs === name); k++) await sleep(100);
    await sleep(300);
  };
  const fuma = () => checkLevel().filter((it) => /Fuma trio enemies only act/.test(it.msg));
  for (let k = 0; k < 200 && !S.ready; k++) await sleep(100);
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    await open(LEVEL);
    ok('Chapter 1 has none', fuma().length === 0, fuma().map((h) => h.msg));
    const pl = place();
    for (const n of ['DLL_FuKyokotsu', 'DLL_FuRyukibi', 'DLL_FuDokugan']) pl.enemies.push({ name: n, x: 400 << 1, y: 600, flags: 0, params: '0000000000000000' });
    pl.enemies.push({ name: 'zombi', x: 500 << 1, y: 600, flags: 0, params: '0000000000000000' });
    const h = fuma();
    ok('one warning per trio enemy, none for others', h.length === 3, h.map((x) => x.msg));
    ok('warnings, with the enemy selected', h.every((x) => x.sev === 'warn' && x.sel && x.sel.kind === 'enemy'));
    ok('the text names the enemy and its Fixed Clone', h.some((x) => /^Oxocutioner.*Use "Oxocutioner \(Fixed Clone\)" instead/.test(x.msg)) &&
      h.some((x) => /Use "Decapiclops \(Fixed Clone\)" instead/.test(x.msg)) && h.every((x) => /\(Custom enemies: Fixed Clone\)\.$/.test(x.msg)), h.map((x) => x.msg));
    // a variant of one is flagged; a Fixed Clone (a clone) is not
    pl.enemies.length = 0;
    if (!S.project.custom_enemies) S.project.custom_enemies = [];
    S.project.custom_enemies.push({ id: 'zzfvar', base: 'DLL_FuRyukibi', name: 'Test variant', desc: '', bestiary: false },
      { id: 'zzfcln', base: 'DLL_FuRyukibi', name: 'Chimyriad (Fixed Clone)', desc: '', bestiary: false, clone: { name: 'DLL_ZZFCL', image_base: '0x86000000', boss: true } });
    pl.enemies.push({ name: '@zzfvar', x: 400 << 1, y: 600, flags: 0, params: '0000000000000000' },
      { name: '@zzfcln', x: 420 << 1, y: 600, flags: 0, params: '0000000000000000' });
    const v = fuma();
    ok('the variant is flagged, the Fixed Clone is not', v.length === 1 && /Test variant/.test(v[0].msg) && /Chimyriad \(Fixed Clone\)/.test(v[0].msg), v.map((x) => x.msg));
    // placing a boss-form Fixed Clone marks it "Target tag" + "Must be beaten"; the mini-boss form and variants are not
    const mini = { id: 'zzfmin', base: 'DLL_FuRyukibi', name: 'Chimyriad (Fixed Clone, mini-boss)', clone: { name: 'DLL_ZZFMN', image_base: '0x86100000', boss: false } };
    ok('boss rules flags only for the boss form', fixedBossForm(customOf('@zzfcln')) && !fixedBossForm(customOf('@zzfvar')) && !fixedBossForm(mini) && !fixedBossForm(null));
    // the Custom enemies dialog's Fixed Clone list: both forms of all three
    ceFixedRender();
    const opts = [...$('ce-fixed').options].map((o) => o.textContent);
    ok('Fixed Clone list: 6 entries, boss and mini-boss forms', opts.length === 6 && opts.includes('Oxocutioner (Fixed Clone)') &&
      opts.includes('Decapiclops (Fixed Clone, mini-boss)') && opts.some((t) => t.startsWith('Chimyriad (Fixed Clone')), opts);
    $('ce-fixed').value = 'DLL_FuKyokotsu:boss'; ceFixedRender();
    const nb = $('ce-fixed-note').textContent;
    $('ce-fixed').value = 'DLL_FuKyokotsu:mini'; ceFixedRender();
    const nm = $('ce-fixed-note').textContent;
    ok('the note says why and the boss rule', /outside the Fuma stage/.test(nb) && /last of them is beaten, in any order/.test(nb) && /Must be beaten/.test(nb) && /takes no boss slot/.test(nm), [nb, nm]);
  } catch (err) {
    ok('exception', false, err.stack);
  } finally {
    S.dirty = false;
    await open(LEVEL);
    S.dirty = false;
  }
  return out;
})();
