// Clone building (tools/editor/enemymaker.py kit_*, hodlib/clonekit.py): the Enemy Maker's state says whether the kit
// applies to the game in use and whether clones can be built for it (or it needs a repair); the plan lists its steps
// with sizes and sources (the release's values are built in: no "blocked" step, Microsoft's license link in its step);
// a game the kit can't serve is refused with the reason; status and cancel answer when nothing runs. Then the dialog's
// own logic on the Enemy Maker page (in a hidden frame) with made-up plans: Start / Resume / Repair, Remove / Clear
// downloads, and Remove's question naming Microsoft's components; only answers to the latest run's question count, a
// No drops the question, the dialog reopened mid-run shows only Cancel, and "Clone kits on this PC" lists other
// releases' kits and Microsoft's components no kit uses; emBusy (the host's close warning) and the status after
// removing downloads of no known release; the Yes/No box only while the live status has a question, the list's Remove
// buttons disabled while one is open; a kit whose game runtime doesn't fit offers no Repair; a Yes pressed while the
// ended run's poll reloads the library starts a run that is polled (all with a stand-in api in the frame). A question
// the player has open on the server is left alone (kit_clear runs
// only when no run and no question is there). Nothing is downloaded, built, removed or cancelled: every
// request that could start, remove or cancel something is one the server always refuses (an answer to a run that
// never was, a bogus tag, no tag, the cancel of a run that never was), and the dialog's own posts go to a stand-in
// (the setup itself is checked by the scratchpad's t_clonekit.py and t_kitbuild.py). Run on an editor page:
//   await (await fetch('/static/tests/clonekit.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
(async () => {
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const post = (p, b) => api(p, { method: 'POST', body: JSON.stringify(b) });
  const fails = async (p, b, re) => { try { await post(p, b); return false; } catch (e) { return re.test(e.message) ? true : e.message; } };
  const LICENSE = 'https://go.microsoft.com/fwlink/?LinkId=2179911';
  let frame = null;
  try {
    const st = await api('/api/enemylib');
    const k = st.kit;
    ok('state: a kit summary', k && typeof k.applies === 'boolean' && typeof k.ready === 'boolean' && typeof k.running === 'boolean' && typeof k.repair === 'boolean', k);
    ok('state: each recomp says where it builds from', Object.values(st.profiles).every((p) => ['root', 'kit'].includes(p.source)), st.profiles);
    const plan = await api('/api/enemylib/kit_plan');
    ok('plan: game, steps, status', plan.game && Array.isArray(plan.steps) && plan.status && typeof plan.status.running === 'boolean', Object.keys(plan));
    ok('plan: sizes of the kit, our downloads and Microsoft\'s components (numbers), repair flag', ['size', 'downloads', 'msvc_ours'].every((x) => typeof plan[x] === 'number') && typeof plan.repair === 'boolean', plan);
    ok('plan: no blocked step (the release\'s values are built in)', !plan.steps.some((s) => s.state === 'blocked'), plan.steps);
    if (!k.applies) {
      ok('plan for a game the kit can\'t serve: a reason, no steps', plan.game.why && !plan.steps.length && (!plan.tag || k.advice), plan.game);
      ok('starting it is refused with the reason', await fails('/api/enemylib/kit_start', { answer: { run: -1, step: 'nothing' } },new RegExp(plan.game.why.slice(0, 20).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))));
      ok('removing with a bogus tag is refused', await fails('/api/enemylib/kit_remove', { tag: 'not-a-tag' }, /bad release tag/));
    } else {
      ok('plan for a Wrexxial release: a tag and the kit folder', /^v\d+\.\d+\.\d+$/.test(plan.tag) && /clonekit[\\/]wrexxial-v/.test(plan.kit), plan);
      const ids = plan.steps.map((s) => s.id);
      ok('plan: both release assets (or, for a repair, the package), the Microsoft step, unpack', ids.includes('harmonyrecomp-package.zip') && (plan.repair || ids.includes('harmonyrecomp-toolchain.zip')) &&
         ids.some((i) => i === 'msvc' || i === 'msvc-license') && ids.includes('unpack'), ids);
      ok('plan: an asking download names its size and the official URL', plan.steps.filter((s) => s.state === 'ask' && s.id.endsWith('.zip'))
         .every((s) => s.bytes > 0 && s.source.startsWith('https://github.com/Wrexxial/HarmonyRecomp/releases/download/' + plan.tag + '/')), plan.steps);
      ok('plan: Microsoft\'s license step carries the license link', plan.steps.filter((s) => s.id === 'msvc-license').every((s) => s.license_url === LICENSE && s.state === 'ask'), plan.steps);
      ok('plan: a ready, healthy kit has every step done', !plan.ready || !plan.health || !plan.health.ok || plan.steps.every((s) => s.state === 'done'), plan.steps);
      ok('plan of a ready kit: its health (match and Microsoft\'s components)', !plan.ready || (plan.health && typeof plan.health.ok === 'boolean' && plan.match && typeof plan.match.ok === 'boolean' && plan.health.msvc), plan.health);
      ok('state and plan agree on ready / repair', k.ready === plan.ready && k.repair === plan.repair, [k, plan.ready, plan.repair]);
    }
    ok('allow must be a list', await fails('/api/enemylib/kit_start', { allow: 'x' }, /must be a list|not|kit/i));
    // (review round 31: yeses come only from answering the latest run's question; nothing here can start a download:
    // the step names are made up and each request is refused before a run starts)
    ok('a list of yeses is refused (only answers count)', await fails('/api/enemylib/kit_start', { allow: ['nothing'] }, /answering|must be|kit/i));
    ok('an answer to a question no run asked is refused', await fails('/api/enemylib/kit_start', { answer: { run: -1, step: 'nothing' } },
      k.applies ? /no longer open/ : /./));
    ok('remove with a bad tag is refused', await fails('/api/enemylib/kit_remove', { tag: '../x' }, /bad release tag/));
    // (review round 32: never the game's kit by default; a tag with nothing on this PC is refused too)
    ok('remove with no tag ({}) is refused: the page names what to remove', await fails('/api/enemylib/kit_remove', {}, /say what to remove/));
    ok('remove of a release with nothing on this PC is refused', await fails('/api/enemylib/kit_remove', { tag: 'v0.0.1' }, /nothing of clone building|being set up|being built/));
    ok('state: version advice and files-on-this-PC flags', typeof k.advice === 'string' && typeof k.on_pc === 'boolean', k);
    ok('plan: other releases\' kits (a list), Microsoft\'s components left (a number), the page\'s sizes', Array.isArray(plan.pc) && typeof plan.msvc_left === 'number'
       && plan.kit_mb > 0 && /1\.3 GB/.test(plan.msvc_text) && plan.msvc_mb === 1300, [plan.pc, plan.msvc_left, plan.kit_mb, plan.msvc_text]);
    const ks = await api('/api/enemylib/kit_status');
    ok('status answers (with its run number)', typeof ks.running === 'boolean' && Array.isArray(ks.log) && typeof ks.run_id === 'number', ks);
    // (release review 0.1.1: a question the player has open on this server is never dropped by the test; kit_clear only
    // runs when nothing runs and no question is open, so it drops nothing of the player's)
    if (!ks.running && !ks.ask) {
      const kcl = await post('/api/enemylib/kit_clear', {});
      ok('No / reopen (kit_clear) with nothing running and no question open: answers, still no question', kcl.ok && !(await api('/api/enemylib/kit_status')).ask, kcl);
    } else {
      ok('kit_clear skipped: a run or an open question of the player\'s is left alone', true, ks.ask ? 'question open' : 'running');
    }
    const kc = await post('/api/enemylib/kit_cancel', { run: -1 });   // (a run that never was: a real setup is never stopped)
    ok('cancel of a run that is not the one going: nothing stops', kc.stopping === false, kc);

    // ---- the dialog's logic on the Enemy Maker page (made-up plans; nothing is posted)
    frame = document.createElement('iframe');
    frame.style.cssText = 'position:fixed;left:-3000px;top:0;width:1000px;height:800px';
    frame.src = '/enemies';
    document.body.appendChild(frame);
    const w = await new Promise((res, rej) => {
      const t0 = Date.now();
      // (also waits for the page's library, its S.lib: the checks below read it (lib0) and its own first kitRender must not
      // land on theirs; it was flaky when read before it loaded)
      const tick = () => { try { if (frame.contentWindow.kitStartWord && frame.contentWindow.document.getElementById('kit-start')
          && frame.contentWindow.eval('!!(S.lib && S.lib.kit)')) return res(frame.contentWindow); } catch (e) { /* loading */ }
        if (Date.now() - t0 > 20000) rej(new Error('the Enemy Maker page did not load')); else setTimeout(tick, 100); };
      tick();
    });
    const P = (o) => Object.assign({ game: { why: '' }, tag: 'v0.6.0', kit: 'X', ready: false, repair: false, health: null, match: null, steps: [], size: 0, downloads: 0, msvc_ours: 0 }, o);
    ok('button: Start with nothing on this PC', w.kitStartWord(P({})) === 'Start');
    ok('button: Resume with only a partial download', w.kitStartWord(P({ downloads: 1000 })) === 'Resume');
    ok('button: Resume with an unpacked kit folder', w.kitStartWord(P({ size: 5 })) === 'Resume');
    ok('button: Repair for a ready kit that lost Microsoft\'s components', w.kitStartWord(P({ ready: true, repair: true, size: 9 })) === 'Repair');
    ok('button: none for a ready, healthy kit (or one that doesn\'t fit the game)', w.kitStartWord(P({ ready: true, size: 9 })) === '');
    ok('button: none for a game the kit can\'t serve', w.kitStartWord(P({ game: { why: 'update the tools' } })) === '');
    const d = w.document;
    const vis = (id) => !d.getElementById(id).classList.contains('hidden');
    w.kitRender(P({ downloads: 25 << 20, steps: [{ id: 'harmonyrecomp-package.zip', title: 'Download', state: 'ask', bytes: 25 << 20, source: 'https://github.com/x', detail: '24 of 24 MB downloaded already' }] }));
    ok('render: only a partial download -> "Clear downloads" shown, the main button says Resume', vis('kit-remove') && d.getElementById('kit-remove').textContent === 'Clear downloads'
       && vis('kit-start') && d.getElementById('kit-start').textContent === 'Resume', [d.getElementById('kit-remove').textContent, d.getElementById('kit-start').textContent]);
    w.kitRender(P({ ready: true, repair: true, size: 238 << 20, health: { ok: false, repair: true, why: 'gone', msvc: { ok: false, why: 'no Visual Studio' }, match: { ok: true } }, match: { ok: true } }));
    ok('render: a kit that needs a repair -> Repair shown, Remove the kit shown, the reason', vis('kit-start') && d.getElementById('kit-start').textContent === 'Repair' && vis('kit-remove')
       && d.getElementById('kit-remove').textContent === 'Remove the kit' && /repair/i.test(d.getElementById('kit-progress').textContent), d.getElementById('kit-progress').textContent);
    w.kitRender(P({ ready: true, size: 238 << 20, health: { ok: true, msvc: { ok: true } }, match: { ok: true, how: 'same' } }));
    ok('render: a healthy kit -> no main button, Remove shown, Ready', !vis('kit-start') && vis('kit-remove') && /^Ready/.test(d.getElementById('kit-progress').textContent));
    w.kitRender(P({}));
    ok('render: nothing on this PC -> no Remove, Start', !vis('kit-remove') && d.getElementById('kit-start').textContent === 'Start');
    const t1 = w.kitRemoveText(P({ ready: true, size: 238 << 20, downloads: 170 << 20, msvc_ours: 420 << 20 }));
    ok('Remove\'s question names the kit, the downloads and Microsoft\'s components when they go too', /clone kit/.test(t1) && /downloads/.test(t1) && /Microsoft's C\+\+ components/.test(t1), t1);
    const t2 = w.kitRemoveText(P({ ready: true, size: 238 << 20 }));
    ok('Remove\'s question leaves Microsoft\'s components out when they stay', !/Microsoft/.test(t2), t2);
    ok('the license link shown in the question is Microsoft\'s (the page builds no other)', (() => { w.kitAsk({ step: 'msvc-license', bytes: 1, license_url: LICENSE, question: 'q' });
      const a = d.getElementById('kit-license-link'); const r = a.href === LICENSE && !d.getElementById('kit-license').classList.contains('hidden'); d.getElementById('kit-ask').classList.add('hidden'); return r; })());
    // ---- review round 31
    w.kitRender(P({ downloads: 25 << 20, size: 5, status: { running: true, progress: 'Unpacking', seconds: 3 } }));
    ok('render mid-run (dialog reopened): only Cancel, no Resume and no Remove, the live progress', !vis('kit-start') && !vis('kit-remove') && vis('kit-cancel')
       && /Unpacking/.test(d.getElementById('kit-progress').textContent), [vis('kit-start'), vis('kit-remove'), vis('kit-cancel')]);
    w.kitRender(P({ downloads: 25 << 20, size: 5, status: { running: false } }));
    ok('render after the run: Resume and Remove back, no Cancel', vis('kit-start') && vis('kit-remove') && !vis('kit-cancel'));
    w.kitRender(P({ ready: true, repair: true, size: 9, health: { ok: false, repair: true, rebuild: true, why: '2 of the clone kit\'s files are gone (x): open Set up…', msvc: { ok: true }, match: { ok: true } }, match: { ok: true } }));
    ok('render: a kit that lost its own files -> Repair, "makes the kit again"', d.getElementById('kit-start').textContent === 'Repair' && /makes the kit again/.test(d.getElementById('kit-progress').textContent),
       d.getElementById('kit-progress').textContent);
    w.kitRender(P({ game: { why: 'the game is Wrexxial\'s v0.5.1: this version of the tools needs Wrexxial v0.6.0 to build clones: update the game with Wrexxial\'s setup', family: 'wrexxial', tag: 'v0.5.1' }, tag: 'v0.5.1', kit: null }));
    ok('render for an older Wrexxial: its version in the title, the advice, no main button', /v0\.5\.1/.test(d.getElementById('kit-game').textContent)
       && /update the game/.test(d.getElementById('kit-progress').textContent) && !vis('kit-start'), d.getElementById('kit-progress').textContent);
    w.kitRender(P({ game: { why: 'Dojutsu', family: 'dojutsu' }, pc: [{ tag: 'v0.6.0', size: 238 << 20, downloads: 170 << 20, ready: true }], msvc_left: 0 }));
    const rows = d.querySelectorAll('#kit-pc-list li');
    ok('Dojutsu in use: "Clone kits on this PC" lists the Wrexxial kit with Remove', vis('kit-pc') && rows.length === 1 && /v0\.6\.0/.test(rows[0].textContent)
       && rows[0].querySelector('button[data-kit-tag="v0.6.0"]') && /Dojutsu/.test(d.getElementById('kit-game').textContent), d.getElementById('kit-pc-list').innerHTML);
    w.kitRender(P({ pc: [{ tag: 'v0.5.1', size: 0, downloads: 1000, ready: false }], msvc_left: 1300 << 20, status: { running: true, progress: 'x', seconds: 1 } }));
    const btns = [...d.querySelectorAll('#kit-pc-list button')];
    ok('the list: another release\'s downloads and Microsoft\'s components no kit uses; disabled while a run goes', btns.length === 2 && btns.every((b) => b.disabled)
       && /1\.3 GB/.test(d.getElementById('kit-pc-list').textContent), d.getElementById('kit-pc-list').textContent);
    w.kitRender(P({}));
    ok('nothing else on this PC: no list', !vis('kit-pc'));
    w.kitRender(P({ msvc_text: 'a 300-500 MB download, about 1.3 GB on disk once unpacked', kit_mb: 227 }));
    ok('the dialog states the kit\'s and Microsoft\'s sizes from the plan', /1\.3 GB/.test(d.getElementById('kit-msvc-text').textContent)
       && d.getElementById('kit-mb').textContent === '227', [d.getElementById('kit-msvc-text').textContent, d.getElementById('kit-mb').textContent]);
    // ---- review round 32
    w.kitRender(P({ zips_mb: 172, kit_mb: 227 }));   // (not the page's default 170: kitRender must set it)
    ok('the dialog counts the kept release zips as well as the kit', d.getElementById('kit-zips-mb').textContent === '172' && /zips/.test(d.querySelector('#kit-dlg p').textContent),
       d.getElementById('kit-zips-mb').textContent);
    w.kitRender(P({ steps: [{ id: 'msvc-license', title: 'Download Microsoft\'s C++ components', state: 'ask', bytes: 500 << 20, size_text: '300-500 MB download, 1.3 GB on disk', source: 's', detail: 'd', license_url: LICENSE }] }));
    ok('Microsoft\'s step shows the download size and the disk size', /300-500 MB download, 1\.3 GB on disk/.test(d.getElementById('kit-steps').textContent), d.getElementById('kit-steps').textContent);
    w.kitRender(P({ need_free: 5.3 * 1073741824 }));
    ok('nothing set up: the progress line says so (never empty), with the free space it needs', /Not set up yet/.test(d.getElementById('kit-progress').textContent)
       && /5\.3 GB/.test(d.getElementById('kit-progress').textContent), d.getElementById('kit-progress').textContent);
    w.kitRender(P({ size: 5 }));
    ok('set up partly: the progress line says Resume goes on', /Set up partly: Resume/.test(d.getElementById('kit-progress').textContent), d.getElementById('kit-progress').textContent);
    ok('"Resume" in a server message reads as the button the dialog shows (Start, Repair)', w.kitWord('the download failed; Resume tries again', P({})) === 'the download failed; Start tries again'
       && w.kitWord('x; Resume tries again', P({ size: 5 })) === 'x; Resume tries again' && w.kitWord('Resume', P({ ready: true, repair: true })) === 'Repair');
    w.kitRender(P({ pc: [{ tag: 'v0.5.1', size: 9 << 20, downloads: 0, ready: true, repair: true }, { tag: null, unknown: true, size: 0, downloads: 3 << 20, ready: false }], msvc_left: 0 }));
    const rows32 = [...d.querySelectorAll('#kit-pc-list li')].map((li) => li.textContent);
    ok('the list: a kit that lost files says it needs a repair; downloads of no known release on their own, with Remove', rows32.length === 2 && /needs a repair/.test(rows32[0])
       && /no known release/.test(rows32[1]) && d.querySelector('#kit-pc-list button[data-kit-unknown]') && !/null/.test(rows32.join(' ')), rows32);
    // the main Remove names the game's tag (the server refuses {}); the dialog's posts go to a stand-in here
    const sent = [], realApi = w.api, realConfirm = w.confirm;
    try {
      w.api = async (path, opts) => { sent.push([path, opts && opts.body]); throw new Error('stand-in'); };
      w.confirm = () => true;
      w.kitRender(P({ ready: true, size: 9, tag: 'v0.6.0', health: { ok: true, msvc: { ok: true } }, match: { ok: true, how: 'same' } }));
      await d.getElementById('kit-remove').onclick();
    } finally { w.api = realApi; w.confirm = realConfirm; }
    const rm = sent.find((s) => s[0] === '/api/enemylib/kit_remove');
    ok('"Remove the kit" posts the game\'s tag (never {})', rm && JSON.parse(rm[1]).tag === 'v0.6.0', sent);
    // ---- release review 0.1.1
    // the status after removing the downloads of no known release (the server's answer has tag null, unknown true)
    const sent2 = [];
    try {
      w.api = async (path, opts) => { sent2.push(path); if (path === '/api/enemylib/kit_remove') return { freed_mb: 3, tag: null, msvc: false, unknown: true }; throw new Error('stand-in'); };
      w.confirm = () => true;
      await w.kitRemove({ unknown: true }, 'q');
    } finally { w.api = realApi; w.confirm = realConfirm; }
    const stx = d.getElementById('status').textContent;
    ok('removing the downloads of no known release: the status says so (no "Wrexxial null")', /^Downloads of no known release removed \(3 MB freed\)/.test(stx) && !/null/.test(stx), [stx, sent2]);
    // ---- release review 0.1.1 round 2 (last minors 1, 4, 5): every request below goes to a stand-in api in the frame
    const until = async (f, ms = 8000) => { const t0 = Date.now(); while (!f()) { if (Date.now() - t0 > ms) return false; await new Promise((r) => setTimeout(r, 20)); } return true; };
    const lib0 = JSON.parse(w.eval('JSON.stringify(S.lib)'));   // (the page's own state, loaded by a GET: the stand-in answers with it)
    const kitSaved = w.eval('[KIT.running, KIT.polling]');
    const ASK = { run: 7, step: 'harmonyrecomp-package.zip', bytes: 25 << 20, source: 'https://github.com/x', question: 'Download it (stand-in)?' };
    const WHY = "the game's rexruntime.dll is not the one of Wrexxial's v0.6.0 release (3 of the release's functions are missing in it, 0 of the game's are not in the release): modules built with this kit would not load in this game. Reinstall the game with Wrexxial's setup for v0.6.0 (or build its clones from its source checkout)";
    const pcRow = [{ tag: 'v0.5.1', size: 9 << 20, downloads: 0, ready: true, repair: false }];
    const pcBtns = () => [...d.querySelectorAll('#kit-pc-list button')];
    try {
      // item 5: the Yes/No box only while the live status has a question; the list's Remove buttons wait while it is open
      w.kitRender(P({ size: 5, pc: pcRow, msvc_left: 0, status: { running: false, ask: ASK } }));
      w.kitAsk(ASK);
      ok('r34/5 a question open: the Yes/No box shows, the "Clone kits on this PC" Remove buttons are disabled', vis('kit-ask') && pcBtns().length === 1 && pcBtns().every((b) => b.disabled),
         [vis('kit-ask'), pcBtns().map((b) => b.disabled)]);
      w.kitRender(P({ size: 5, pc: pcRow, msvc_left: 0, status: { running: false, ask: ASK } }));
      ok('r34/5 rendered again with the question still open: the box stays, the buttons stay disabled', vis('kit-ask') && pcBtns().every((b) => b.disabled));
      w.kitRender(P({ size: 5, pc: pcRow, msvc_left: 0, status: { running: false, ask: null } }));
      ok('r34/5 the live status has no question: the box is hidden, the Remove buttons work again', !vis('kit-ask') && pcBtns().every((b) => !b.disabled), [vis('kit-ask'), pcBtns().map((b) => b.disabled)]);
      w.kitAsk(ASK);
      ok('r34/5 kitAsk itself disables the list\'s Remove buttons', pcBtns().every((b) => b.disabled));
      // a Remove that drops the question on the server (here "Remove the kit"): the box goes with it
      const sent5 = [];
      w.api = async (path, opts) => {
        sent5.push(path);
        if (path === '/api/enemylib/kit_remove') return { freed_mb: 1, tag: 'v0.6.0', msvc: false, unknown: false };
        if (path === '/api/enemylib/kit_plan') return P({ pc: pcRow, msvc_left: 0, status: { running: false, ask: null, log: [], seconds: 0 } });
        if (path === '/api/enemylib') return JSON.parse(JSON.stringify(lib0));
        throw new Error('stand-in: ' + path);
      };
      w.confirm = () => true;
      await w.kitRemove({ tag: 'v0.6.0' }, 'q');
      w.api = realApi; w.confirm = realConfirm;
      ok('r34/5 a Remove while the question was open: the Yes/No box is hidden afterwards, the list works again', !vis('kit-ask') && pcBtns().every((b) => !b.disabled)
         && sent5.includes('/api/enemylib/kit_remove'), [vis('kit-ask'), sent5]);
      // item 4: a kit that doesn't fit the game's runtime: no Repair, no "set up", reinstall the game
      w.kitRender(P({ ready: true, repair: false, size: 9, health: { ok: false, repair: false, rebuild: false, why: WHY, msvc: { ok: true }, match: { ok: false, how: 'runtime', why: WHY }, missing: ['package/sdk/lib/x.lib'] }, match: { ok: false, how: 'runtime', why: WHY } }));
      const p4 = d.getElementById('kit-progress').textContent;
      ok('r34/4 a kit whose game runtime doesn\'t fit (even with a kit file gone): no Repair button, "reinstall the game with Wrexxial\'s setup", no "set up"', !vis('kit-start')
         && /Reinstall the game with Wrexxial's setup/.test(p4) && !/\bRepair\b/.test(p4) && !/set up/i.test(p4), p4);
      // item 1: a Yes pressed while the ended run's poll reloads the library starts a run that is polled (progress,
      // Cancel, the next answer); item 4: that run's result for a game it doesn't fit is no success
      let started = false, nStatus = 0, release = null;
      const gate = new Promise((r) => { release = r; });
      const seen = [];
      w.api = async (path, opts) => {
        seen.push(path);
        if (path === '/api/enemylib/kit_status') {
          if (!started) return { running: false, ask: ASK, log: ['asked'], seconds: 1, progress: '', run_id: 7 };
          nStatus += 1;
          if (nStatus === 1) return { running: true, ask: null, log: ['downloading'], seconds: 2, progress: 'Downloading the package (stand-in)', run_id: 8 };
          return { running: false, ask: null, log: ['done'], seconds: 3, progress: 'Done', run_id: 8, result: { tag: 'v0.6.0', mb: 227, repaired: false, match: { ok: false, how: 'runtime', why: WHY } } };
        }
        if (path === '/api/enemylib/kit_plan') return P({ size: 5, pc: pcRow, msvc_left: 0, status: started ? { running: false, ask: null, log: [], seconds: 3 } : { running: false, ask: ASK, log: [], seconds: 1 } });
        if (path === '/api/enemylib') { const lib = JSON.parse(JSON.stringify(lib0)); lib.kit = Object.assign({}, lib.kit, { running: false }); return gate.then(() => lib); }
        if (path === '/api/enemylib/kit_start') { started = true; return { ok: true }; }   // (a stand-in: nothing runs)
        throw new Error('stand-in: ' + path);
      };
      w.eval('KIT.running = false; KIT.polling = false');
      d.getElementById('kit-dlg').showModal();
      const poll1 = w.kitPoll();
      const gap = await until(() => seen.includes('/api/enemylib') && vis('kit-ask'));
      ok('r34/1 the run ended with a question: the box is up and the poll reloads the library (held open here)', gap && w.eval('KIT.polling') === false, [gap, seen, w.eval('KIT.polling')]);
      d.getElementById('kit-yes').click();   // (in the gap: before the old poll's loadLib returns)
      const polled = await until(() => nStatus >= 1 && /Downloading the package/.test(d.getElementById('kit-progress').textContent));
      ok('r34/1 a Yes in that gap: the new run is polled (its progress shows, Cancel shows, no Start/Resume, no Remove)', polled && vis('kit-cancel') && !vis('kit-start') && !vis('kit-remove')
         && w.eval('KIT.polling') === true && w.eval('KIT.running') === true && seen.indexOf('/api/enemylib/kit_start') < seen.lastIndexOf('/api/enemylib/kit_status'),
         [polled, d.getElementById('kit-progress').textContent, vis('kit-cancel'), seen]);
      ok('r34/1 ... and the close question knows a setup runs (emBusy "kit")', w.emBusy() === 'kit', w.emBusy());
      release();
      await poll1;
      ok('r34/1 the old poll\'s library reload (its answer older than the new run) leaves the new poll\'s flags alone', w.eval('KIT.polling') === true && w.eval('KIT.running') === true,
         w.eval('[KIT.polling, KIT.running]'));
      const done1 = await until(() => nStatus >= 2 && w.eval('KIT.polling') === false, 10000);
      const st1 = d.getElementById('status').textContent;
      ok('r34/1 the new run is followed to its end (the poll lets go, nothing running, no question box)', done1 && w.eval('KIT.running') === false && !vis('kit-ask') && !vis('kit-cancel'),
         [done1, w.eval('[KIT.polling, KIT.running]'), vis('kit-ask')]);
      ok('r34/4 a run whose kit doesn\'t fit the game: the status says so (reinstall), never "set up" as a success', /can't build for the game in use/.test(st1) && /Reinstall the game with Wrexxial's setup/.test(st1)
         && !/^Clone building is set up/.test(st1) && d.getElementById('status').classList.contains('err'), st1);
    } finally {
      w.api = realApi; w.confirm = realConfirm;
      try { d.getElementById('kit-dlg').close(); } catch (e) { /* closed */ }
      w.eval(`KIT.running = ${!!kitSaved[0]}; KIT.polling = ${!!kitSaved[1]}`);
    }
    // emBusy: the host's close warning asks it from native code (synchronous, from what the page knows last)
    ok('emBusy is a top-level function of the page', typeof w.emBusy === 'function' && !(w.emBusy() instanceof Promise));
    const saved = w.eval('[KIT.running, BUILDING.on]');
    try {
      w.eval('KIT.running = false; BUILDING.on = false');
      ok('emBusy: nothing running -> ""', w.emBusy() === '', w.emBusy());
      w.eval('KIT.running = true');
      ok('emBusy: a clone kit setup running -> "kit"', w.emBusy() === 'kit', w.emBusy());
      w.eval('KIT.running = false; BUILDING.on = true');
      ok('emBusy: a module build running -> "build"', w.emBusy() === 'build', w.emBusy());
      w.eval('KIT.running = true; BUILDING.on = true');
      ok('emBusy: both -> "kit" first', w.emBusy() === 'kit', w.emBusy());
    } finally { w.eval(`KIT.running = ${!!saved[0]}; BUILDING.on = ${!!saved[1]}`); }
    ok('emBusy on the live page agrees with the server\'s kit status (nothing built by this test)', w.emBusy() === (ks.running ? 'kit' : ''), [w.emBusy(), ks.running]);
  } catch (e) {
    ok('no exception', false, e.stack || String(e));
  } finally {
    if (frame) frame.remove();
  }
  return out;
})();
