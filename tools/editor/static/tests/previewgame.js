// "Preview in game" on the Enemy Maker's AI page (enemies_preview.js; server: enemymaker.py preview_options / scenario /
// preview_in_game / preview_status; hodlib/aiscenarios.py, hodlib/enemypreview.py). The server ops first, only with
// requests the op refuses before anything starts (never a real launch), then the button on the Enemy Maker page in a
// hidden frame with a stand-in for the page's calls (gpApi) and confirm: the controls, the confirm (the Play slot, the
// character), No, a running game (asked, No keeps it), the whole run to "In the game" with the request's fields, the
// op's refusal, Play's failure, and the busy state (a module build: disabled, nothing asked). Nothing is saved or started.
//   await (await fetch('/static/tests/previewgame.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
(async () => {
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const raw = async (p, b) => { const r = await fetch(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b || {}) });
    return Object.assign(await r.json().catch(() => ({})), { status: r.status }); };
  let frame = null;
  try {
    // ---- the server ops (refusals only: nothing is installed or started)
    const o = await raw('/api/enemylib/preview_options', {});
    const maria = (o.characters || []).find((c) => c.id === 8);
    ok('op preview_options: ten layouts (id, name), eleven characters with lobby numbers (Maria = 8, pack 12), distances in px, toward/away',
      o.ok && o.scenarios.length === 10 && o.scenarios.every((s) => s.id && s.name) && o.characters.length === 11 && maria && maria.name === 'Maria'
      && maria.pack === 12 && o.facings.join() === 'toward,away' && o.distance.min < o.distance.default && o.distance.default < o.distance.max, o);
    const names = o.scenarios.map((s) => s.id);
    ok('op preview_options: same level, above, below, slopes (45° and 2-cell, up and down), pit, wall, ledge (the shared rooms)',
      ['flat', 'above', 'below', 'slope45_up', 'slope45_down', 'slope2_up', 'slope2_down', 'pit', 'wall', 'ledge'].every((n) => names.includes(n)), names);
    const sc = await raw('/api/enemylib/preview_room', { layout: 'slope2_down', distance: 320, facing: 'away' });
    const flat = (sc.cells || []).flat();
    ok('op preview_room: the room (at least the game view: 120 x 68 cells), the 2-cell slope codes, positions 320 px apart, facing away (+1); nothing written',
      sc.ok && sc.rows === 68 && sc.cells.length === 68 && sc.cols >= 120 && sc.cells[0].length === sc.cols && flat.includes(0xA5) && flat.includes(0x85) && sc.face === 1 && sc.distance === 320
      && sc.enemy.x - sc.player.x === 320 && sc.enemy.floor < sc.player.floor, { e: sc.enemy, p: sc.player, face: sc.face });
    const lib = await api('/api/enemylib');
    const anyId = (lib.enemies[0] || {}).id || 'zz_none';
    const r1 = await raw('/api/enemylib/preview_in_game', { id: anyId, layout: 'lava', character: 8 });
    ok('op preview_in_game: an unknown layout is refused (400, said)', r1.status === 400 && /layout/.test(r1.error), r1);
    const r2 = await raw('/api/enemylib/preview_in_game', { id: anyId, layout: 'flat', character: 11 });
    ok('op preview_in_game: character 11 is refused', r2.status === 400 && /character/.test(r2.error), r2);
    const r3 = await raw('/api/enemylib/preview_in_game', { id: 'zz_nope', layout: 'flat', character: 8 });
    ok('op preview_in_game: an unknown enemy is refused', r3.status === 400 && r3.error, r3);
    const r4 = await raw('/api/enemylib/preview_in_game', { id: anyId, layout: 'flat', facing: 'up' });
    ok('op preview_in_game: a bad facing is refused', r4.status === 400 && /facing/.test(r4.error), r4);
    const st0 = await raw('/api/enemylib/preview_status', {});
    ok('op preview_status: answers with steps and running (nothing started by these requests)', st0.ok && Array.isArray(st0.steps) && st0.running === false, st0);

    // ---- the button (stand-ins for gpApi and confirm: nothing reaches the server's preview or Play)
    frame = document.createElement('iframe');
    frame.style.cssText = 'position:fixed;left:-3000px;top:0;width:1100px;height:900px';
    frame.src = '/enemies';
    document.body.appendChild(frame);
    const w = await new Promise((res, rej) => {
      const t0 = Date.now();
      const tick = () => { try { if (frame.contentWindow.gpStart && frame.contentWindow.eval('S.lib && GP.opts')) return res(frame.contentWindow); } catch (e) { /* loading */ }
        if (Date.now() - t0 > 20000) rej(new Error('the Enemy Maker page did not load')); else setTimeout(tick, 100); };
      tick();
    });
    const d = w.document, $ = (id) => d.getElementById(id), PS = w.eval('S'), GP = w.eval('GP'), BUILDING = w.eval('BUILDING');
    GP.pollMs = 5;
    const calls = [], asked = [];
    let answers = [], confirms = [];
    const realGpApi = w.gpApi, realConfirm = w.confirm;
    w.gpApi = async (path, body) => { calls.push([path, body]); const a = answers.shift(); return typeof a === 'function' ? a(path, body) : (a || { error: 'no answer left' }); };
    w.confirm = (q) => { asked.push(q); return confirms.length ? confirms.shift() : false; };
    const reset = () => { calls.length = 0; asked.length = 0; answers = []; confirms = []; };
    const status = () => $('ai-game-status').textContent;
    const settle = async () => { for (let i = 0; i < 200 && GP.busy; i++) await new Promise((r) => setTimeout(r, 10)); };
    try {
      ok('controls: character (menus + 11, lobby numbers, data-pack), layout (10), distance, facing, the button, a status line, a note',
        $('ai-char').options.length === 12 && $('ai-char').options[0].value === '' && $('ai-char').querySelector('option[value="8"]').dataset.pack === '12' && $('ai-layout').options.length === 10
        && $('ai-distance') && $('ai-facing').options.length === 2 && $('ai-preview-game') && $('ai-game-status') && $('ai-game-note'));
      PS.cur = { id: 'zz_preview_fake', name: 'Fake Ghoul', kind: 'clone', base: 'DLL_FCzombi', clone: { name: 'DLL_ZZ_PF', image_base: '0x86000000' }, ai: { mode: 'original' } };
      PS.dirty = false;
      $('ai-char').value = ''; $('ai-char').dispatchEvent(new Event('change'));
      ok('note: "the one the menus pick" says so, and the Play slot', /character the menus pick/.test($('ai-game-note').textContent) && /Play slot/.test($('ai-game-note').textContent), $('ai-game-note').textContent);
      $('ai-char').value = '8'; $('ai-layout').value = 'pit'; $('ai-distance').value = '400'; $('ai-facing').value = 'away';
      $('ai-layout').dispatchEvent(new Event('change'));
      ok('note: Maria picked; distance limits from the server', /Plays as Maria/.test($('ai-game-note').textContent)
        && +$('ai-distance').min === GP.opts.distance.min && +$('ai-distance').max === GP.opts.distance.max, $('ai-game-note').textContent);
      w.gpRender();
      ok('button enabled with an enemy and nothing busy', !$('ai-preview-game').disabled);

      // No at the confirm
      reset(); confirms = [false];
      await w.gpStart(); await settle();
      ok('confirm: asked once, names the room, the enemy, Maria and the Play slot (chapter 32)', asked.length === 1 && /A pit between them/.test(asked[0]) && /Fake Ghoul/.test(asked[0])
        && /Maria/.test(asked[0]) && /Play slot/.test(asked[0]) && /chapter 32/.test(asked[0]), asked[0]);
      ok('confirm No: nothing sent, "Not started"', calls.length === 0 && /Not started/.test(status()), status());

      // a running game: asked; No keeps it
      reset(); confirms = [true, false];
      answers = [{ error: 'the game is running: Preview in game closes it and starts it again in the Play slot', code: 'game_running' }];
      await w.gpStart(); await settle();
      ok('game running: asked whether to close it; No: one request, no close_game, the game keeps running',
        asked.length === 2 && /running/.test(asked[1]) && calls.length === 1 && !calls[0][1].close_game && /keeps running/.test(status()), [asked, calls.length, status()]);

      // the whole run: running game closed on Yes, steps, Play running, in the game
      reset(); confirms = [true, true];
      answers = [{ error: 'the game is running', code: 'game_running' }, { ok: true, started: true },
        { running: true, steps: ['Making the pit between room with Fake Ghoul…'], seconds: 1 },
        { running: false, steps: ['Starting the game straight into the room…'], result: { stage: 'stage31_99', warnings: [] }, play: { running: true } },
        { running: false, steps: [], result: { stage: 'stage31_99', warnings: [] }, play: { running: false, code: 0, last: 'started' } }];
      await w.gpStart(); await settle();
      const req = calls[1] && calls[1][1];
      ok('run: the second request has close_game and the fields: id, Maria (8), pit, 400 px, away', req && req.close_game === true && req.id === 'zz_preview_fake'
        && req.character === 8 && req.layout === 'pit' && req.distance === 400 && req.facing === 'away', req);
      ok('run: preview_status asked until Play started; "In the game" with the room and Maria', calls.filter((c) => c[0] === '/api/enemylib/preview_status').length === 3
        && /In the game: Fake Ghoul in the "A pit between them" room, playing as Maria/.test(status()) && !$('ai-game-status').classList.contains('err'), status());
      ok('run: the button is enabled again', !GP.busy && !$('ai-preview-game').disabled);

      // the menus' character: null sent
      reset(); confirms = [true]; $('ai-char').value = ''; $('ai-char').dispatchEvent(new Event('change'));
      answers = [{ error: "Play can't start this level: its custom enemies made from base-game enemies need the HoD proxy" }];
      await w.gpStart(); await settle();
      ok('the menus\' character: character null in the request', calls[0] && calls[0][1].character === null, calls[0]);
      ok('op refused: its message shown as an error, nothing followed', calls.length === 1 && /Play can't start this level/.test(status()) && $('ai-game-status').classList.contains('err'), status());

      // Play fails after the install
      reset(); confirms = [true];
      answers = [{ ok: true, started: true }, { running: false, steps: [], result: { stage: 'stage31_99', warnings: [] }, play: { running: false, code: 1, last: 'Maria is not in this game' } }];
      await w.gpStart(); await settle();
      ok('Play failed: "Play could not start the stage" with its last line, as an error', /Play could not start the stage: Maria is not in this game/.test(status())
        && $('ai-game-status').classList.contains('err'), status());

      // the job's own error
      reset(); confirms = [true];
      answers = [{ ok: true, started: true }, { running: false, steps: [], error: "Play can't install the room: chapter 32 is kept for Play", code: 'export' }];
      await w.gpStart(); await settle();
      ok('install refused in the background: shown as an error', /chapter 32 is kept for Play/.test(status()) && $('ai-game-status').classList.contains('err'), status());

      // busy: a module build running
      reset(); BUILDING.on = true; w.gpRender();
      ok('busy (a module build: emBusy "build"): the button is disabled and says why', w.emBusy() === 'build' && $('ai-preview-game').disabled && /build/.test($('ai-preview-game').title));
      confirms = [true];
      await w.gpStart(); await settle();
      ok('busy: gpStart asks nothing and sends nothing', asked.length === 0 && calls.length === 0 && /module build is running/.test(status()), status());
      BUILDING.on = false; w.gpRender();
      ok('not busy again: enabled', !$('ai-preview-game').disabled);
      PS.cur = null; w.gpRender();
      ok('no enemy picked: disabled', $('ai-preview-game').disabled);
    } finally { w.gpApi = realGpApi; w.confirm = realConfirm; }
  } catch (e) { ok('suite ran', false, String(e && e.stack || e)); }
  finally { if (frame) frame.remove(); }
  return out;
})();
