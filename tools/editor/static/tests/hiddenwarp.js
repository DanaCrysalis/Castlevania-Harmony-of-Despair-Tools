// The warpMirror Behaviour setting (word 3: 0 normal, "HIDE" hidden, "AUTO" hidden automatic, "DOOR" hidden "Enter"
// door; the HoD proxy's hidden-warp, tools/hodproxy/hiddenwarp.h, in the game mod Enhanced Level Editor Features).
// Run on a freshly loaded editor page (needs the level suite_ch1, Chapter 1 copied whole by tests/testlevel.js):
//   await (await fetch('/static/tests/hiddenwarp.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
// Nothing is saved (apart from tests/testlevel.js making its level the first time): the test adds a mirror to the
// open level and reloads it at the end.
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
  const hex = (words) => words.map((w) => (w >>> 0).toString(16).padStart(8, '0')).join('');
  const change = (el, v) => { el.value = v; el.dispatchEvent(new Event('change', { bubbles: true })); };
  for (let k = 0; k < 200 && !S.ready; k++) await sleep(100);
  const realConfirm = window.confirm;
  window.confirm = () => true;
  try {
    document.querySelectorAll('dialog[open]').forEach((d) => d.close());
    await open(LEVEL);
    ok('Chapter 1 copy opened', S.project && S.project.name === LEVEL);
    S.mode = 'normal'; setLayer('gimmicks');
    const list = place().gimmicks;
    list.push({ name: 'warpMirror', x: 1200, y: 900, params: hex([1400, 900, 1]), mid: '00'.repeat(10), flags: 0 });
    const o = list[list.length - 1];
    S.sel = { kind: 'gimmick', i: list.length - 1 }; showProps();
    const labels = [...$('p-gfields').querySelectorAll('label.fl')].map((l) => l.textContent);
    ok('the setting is called Behaviour', labels.includes('Behaviour') && !labels.includes('Hidden'), labels);
    const sel = () => $('p-gfields').querySelector('select[data-w="3"]');
    const opts = [...sel().options].map((x) => [Number(x.value) >>> 0, x.textContent]);
    ok('five behaviours: normal, hidden, automatic, door, switched on',
       JSON.stringify(opts.map((x) => x[0]).sort()) === JSON.stringify([0, 0x48494445, 0x4155544F, 0x444F4F52, 0x53574F4E].sort()), opts);
    ok('a 3-word mirror is normal (not marked)', !warpHidden(o) && Number(sel().value) === 0);
    const want = [[0x48494445, 'hidden mirror'], [0x4155544F, 'auto warp'], [0x444F4F52, 'Enter door'], [0, undefined]];
    for (const [w, label] of want) {
      change(sel(), String(w));
      const ws = hexWords(o.params || '');
      ok('Behaviour ' + (label || 'normal') + ': word 3 written', (ws[3] >>> 0) === w && ws[0] === 1400 && ws[2] === 1, ws);
      ok('... editor outline label', warpHidden(o) === label, String(warpHidden(o)));
    }
    o.params = hex([1400, 900, 1, 0x41555450]);   // (a stray word 3 next to a magic: not marked)
    ok('a stray word 3 is not a behaviour', !warpHidden(o));
    list.pop();
  } catch (e) {
    ok('no exception', false, e.stack || String(e));
  } finally {
    window.confirm = realConfirm;
    S.dirty = false; S.edits = 0;
    await open(LEVEL);
  }
  return out;
})();
