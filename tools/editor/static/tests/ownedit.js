// The Frames and Animations tabs of an enemy made from scratch (M4 step 3: enemies_own.js; server: own_pack's picture
// coordinates in enemymaker.py). In a hidden frame of the Enemy Maker: a new own enemy with three PNG frames, then the
// Frames tab (thumbnails, the checks, box 0 from the picture's opaque area, the pivot and a box dragged, a corner
// resized, arrow-key nudges with and without Shift, the number fields, zoom, onion skin, box 1 "kept for later", Copy
// boxes to next frames, Remove box) and the Animations tab (add / rename / reorder / delete, keys and their lengths,
// loop or once, the preview's timing at 60 ticks a second, the AI and patrol cross-checks), saved and packed by the
// server. Its test pictures go to projects/assets as zz_ownedit_* (the same bytes each run: reused); the enemy it makes
// is deleted at the end. Run on an editor page:
//   await (await fetch('/static/tests/ownedit.js', { cache: 'no-store' })).text().then((t) => (0, eval)(t))
(async () => {
  const out = [];
  const ok = (step, cond, detail = '') => out.push([step, !!cond, typeof detail === 'string' ? detail : JSON.stringify(detail)]);
  const post = (p, b) => api(p, { method: 'POST', body: JSON.stringify(b) });
  const made = [];
  let frame = null;
  const canvas = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), c); return c; };
  // frame 0 and 2: 16x28 at (4, 2); frame 1 narrower (8x28 at (8, 2)), so the onion skin shows around it
  const pic = (color, x, w) => canvas(24, 32, (c) => { c.fillStyle = color; c.fillRect(x, 2, w, 28); c.fillStyle = '#ffffff'; c.fillRect(x + 2, 6, 3, 3); });
  const asFile = (c, name) => new Promise((res) => c.toBlob((b) => res(new File([b], name, { type: 'image/png' })), 'image/png'));
  const J = (v) => JSON.stringify(v);
  try {
    frame = document.createElement('iframe');
    frame.style.cssText = 'position:fixed;left:-3000px;top:0;width:1500px;height:1000px';
    frame.src = '/enemies';
    document.body.appendChild(frame);
    const w = await new Promise((res, rej) => {
      const t0 = Date.now();
      const tick = () => { try { if (frame.contentWindow.ofRender && frame.contentWindow.eval('S.lib && true')) return res(frame.contentWindow); } catch (e) { /* loading */ }
        if (Date.now() - t0 > 20000) rej(new Error('the Enemy Maker page did not load')); else setTimeout(tick, 100); };
      tick();
    });
    const d = w.document, $ = (id) => d.getElementById(id), PS = w.eval('S'), O = w.eval('OWN');
    const vis = (id) => !$(id).classList.contains('hidden') && !$(id).closest('.hidden');
    const until = async (fn, ms = 15000) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { try { if (fn()) return true; } catch (e) { /* not yet */ } await new Promise((r) => setTimeout(r, 100)); } return false; };
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    w.confirm = () => true;
    const fr = (i) => PS.cur.own.frames[i];
    const msgs = (id) => [...$(id).querySelectorAll('li')].map((li) => li.textContent);
    $('em-kind').value = 'own'; $('em-kind').dispatchEvent(new w.Event('change'));
    $('em-new').click();
    ok('a new enemy from scratch', await until(() => PS.cur && PS.cur.kind === 'own' && vis('em-own')), PS.cur && PS.cur.kind);
    made.push(PS.cur.id);
    ok('tabs: Frames, Animations and Behaviour (M4 step 4) open', !$('own-tabs').querySelector('[data-tab="frames"]').disabled &&
      !$('own-tabs').querySelector('[data-tab="anims"]').disabled && !$('own-tabs').querySelector('[data-tab="behaviour"]').disabled);
    ok('the shared drawing helper (the Look preview\'s) is there', typeof w.animFrameAt === 'function' && w.animFrameAt([10, 20, 30], 35, true) === 2 &&
      w.animFrameAt([10, 20, 30], 65, true) === 0 && w.animFrameAt([10, 20, 30], 65, false) === 2);
    await w.ownAddFiles([await asFile(pic('#c03030', 4, 16), 'zz_ownedit_f0.png'), await asFile(pic('#30a030', 8, 8), 'zz_ownedit_f1.png'),
      await asFile(pic('#3030c0', 4, 16), 'zz_ownedit_f2.png')]);
    ok('three frames, packed', await until(() => PS.cur.own.frames.length === 3 && O.pack && O.pack.frames.length === 3), $('status').textContent);
    ok('the pack reports picture coordinates (opaque area, size, pivot, boxes)', J(O.pack.frames[0].src_at) === '[4,2]' && J(O.pack.frames[0].size) === '[24,32]' &&
      J(O.pack.frames[0].pivot) === J(fr(0).pivot) && J(O.pack.frames[0].boxes) === '[]', O.pack.frames[0]);

    // ---- Frames
    $('own-tabs').querySelector('[data-tab="frames"]').click();
    ok('Frames tab shows, Art hidden', vis('own-frames') && !vis('own-art') && O.tab === 'frames');
    ok('a thumbnail per frame, each marked: no body box yet', await until(() => d.querySelectorAll('#of-list .of-th img').length === 3) && d.querySelectorAll('#of-list .of-dot').length === 3);
    ok('checks: "frame N: box 0 (body) is missing…" for each frame', [0, 1, 2].every((i) => msgs('of-msgs').some((m) => m.startsWith(`frame ${i}: box 0 (body) is missing`))), msgs('of-msgs'));
    ok('the canvas is drawn at zoom 4 (picture area plus room)', $('of-cv').width === (24 + 24) * 4 && $('of-cv').height >= (32 + 24) * 4, [$('of-cv').width, $('of-cv').height]);
    $('of-addbox').click();
    ok('Add box: box 0 around the picture\'s opaque area, picked', await until(() => fr(0).boxes && J(fr(0).boxes[0]) === '[4,2,20,30]') && O.sel === 0 &&
      /Box 0 \(body\)/.test($('of-items').textContent), fr(0).boxes);
    ok('frame 0 no longer in the "missing" checks', !msgs('of-msgs').some((m) => m.startsWith('frame 0: box 0')) && msgs('of-msgs').some((m) => m.startsWith('frame 1: box 0')));
    // drags (pointer events at canvas pixels from picture points)
    const cv = $('of-cv');
    const at = (x, y) => { const [cx, cy] = w.ofToCanvas(x, y), r = cv.getBoundingClientRect(), k = r.width / cv.width; return { clientX: r.left + cx * k, clientY: r.top + cy * k }; };
    const drag = (from, to) => {
      const a = at(...from), b = at(...to);
      cv.dispatchEvent(new w.PointerEvent('pointerdown', Object.assign({ bubbles: true, pointerId: 7, button: 0 }, a)));
      cv.dispatchEvent(new w.PointerEvent('pointermove', Object.assign({ bubbles: true, pointerId: 7 }, { clientX: (a.clientX + b.clientX) / 2, clientY: (a.clientY + b.clientY) / 2 })));
      cv.dispatchEvent(new w.PointerEvent('pointermove', Object.assign({ bubbles: true, pointerId: 7 }, b)));
      cv.dispatchEvent(new w.PointerEvent('pointerup', Object.assign({ bubbles: true, pointerId: 7 }, b)));
    };
    const p0 = fr(0).pivot.slice();
    drag(p0, [p0[0] + 3, p0[1] - 2]);
    ok('dragging the pivot cross moves the pivot (whole pixels), unsaved', J(fr(0).pivot) === J([p0[0] + 3, p0[1] - 2]) && O.sel === 'pivot' && PS.dirty, [p0, fr(0).pivot]);
    ok('the pivot fields follow', +$('of-coords').querySelector('input[data-k="0"]').value === p0[0] + 3);
    drag([8, 10], [10, 11]);
    ok('dragging inside box 0 moves the box', J(fr(0).boxes[0]) === '[6,3,22,31]' && O.sel === 0, fr(0).boxes[0]);
    drag([22, 31], [26, 33]);
    ok('dragging its corner resizes it', J(fr(0).boxes[0]) === '[6,3,26,33]', fr(0).boxes[0]);
    drag([6, 3], [30, 5]);
    ok('a corner dragged past the other side keeps the box the right way round', J(fr(0).boxes[0]) === '[26,5,30,33]', fr(0).boxes[0]);
    $('of-coords').querySelector('input[data-k="0"]').value = '6'; $('of-coords').querySelector('input[data-k="0"]').dispatchEvent(new w.Event('change', { bubbles: true }));
    $('of-coords').querySelector('input[data-k="1"]').value = '3'; $('of-coords').querySelector('input[data-k="1"]').dispatchEvent(new w.Event('change', { bubbles: true }));
    ok('the box fields set it exactly', J(fr(0).boxes[0]) === '[6,3,30,33]', fr(0).boxes[0]);
    // arrow keys
    const key = (k, shift) => cv.dispatchEvent(new w.KeyboardEvent('keydown', { key: k, shiftKey: !!shift, bubbles: true, cancelable: true }));
    key('ArrowLeft');
    ok('Left nudges the picked box by 1 px', J(fr(0).boxes[0]) === '[5,3,29,33]', fr(0).boxes[0]);
    key('ArrowUp', true);
    ok('Shift+Up nudges it by 8 px', J(fr(0).boxes[0]) === '[5,-5,29,25]', fr(0).boxes[0]);
    $('of-items').querySelector('[data-sel="pivot"]').click();
    const pv = fr(0).pivot.slice();
    key('ArrowRight'); key('ArrowDown', true);
    ok('with the pivot picked, the keys move the pivot', J(fr(0).pivot) === J([pv[0] + 1, pv[1] + 8]) && J(fr(0).boxes[0]) === '[5,-5,29,25]', fr(0).pivot);
    const inField = $('of-coords').querySelector('input');
    inField.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true, cancelable: true }));
    ok('arrow keys in a number field are the field\'s, not a nudge', J(fr(0).pivot) === J([pv[0] + 1, pv[1] + 8]));
    // zoom
    const w4 = cv.width;
    $('of-zoom').value = '2'; $('of-zoom').dispatchEvent(new w.Event('input'));
    ok('zoom 2: the canvas halves', cv.width * 2 === w4 && /2×/.test($('of-zoom-v').textContent), [w4, cv.width]);
    $('of-zoom').value = '8'; $('of-zoom').dispatchEvent(new w.Event('input'));
    ok('zoom 8: twice zoom 4', cv.width === w4 * 2, [w4, cv.width]);
    $('of-zoom').value = '4'; $('of-zoom').dispatchEvent(new w.Event('input'));
    // onion skin on frame 1
    d.querySelector('#of-list [data-i="1"]').click();
    ok('the thumbnail picks frame 1', O.frame === 1 && d.querySelector('#of-list .of-th.on').dataset.i === '1');
    const pixels = () => Array.from(cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data);
    const IM = w.eval('ownIm');
    await until(() => IM[O.pack.frames[0].original] && IM[O.pack.frames[1].original]);
    w.ofDraw();
    const withOnion = pixels();
    $('of-onion').checked = false; $('of-onion').dispatchEvent(new w.Event('change'));
    const without = pixels();
    ok('onion skin: frame 0 shows faintly under frame 1 (and not when off)', withOnion.some((v, i) => v !== without[i]));
    $('of-onion').checked = true; $('of-onion').dispatchEvent(new w.Event('change'));
    // back to frame 0: box 1 and copy
    d.querySelector('#of-list [data-i="0"]').click();
    $('of-addbox').click();
    ok('a second box is box 1, "kept for later"', await until(() => fr(0).boxes.length === 2) && O.sel === 1 && /Box 1 \(kept for later\)/.test($('of-items').textContent) &&
      msgs('of-msgs').some((m) => /frame 0 has boxes 1-3: kept for later/.test(m)), msgs('of-msgs'));
    $('of-copy-n').value = '2';
    $('of-copy').click();
    ok('Copy boxes to next frames: frames 1 and 2 get frame 0\'s boxes', J(fr(1).boxes) === J(fr(0).boxes) && J(fr(2).boxes) === J(fr(0).boxes) &&
      /Copied 2 boxes to frames 1-2/.test($('status').textContent), [fr(1).boxes, $('status').textContent]);
    ok('no "missing" check left; the thumbnails lose their marks', !msgs('of-msgs').some((m) => /box 0 \(body\) is missing/.test(m)) && !d.querySelector('#of-list .of-dot'));
    d.querySelector('#of-list [data-i="2"]').click();
    $('of-items').querySelector('[data-sel="1"]').click();
    $('of-delbox').click();
    ok('Remove box takes box 1 off frame 2 only', fr(2).boxes.length === 1 && fr(1).boxes.length === 2 && O.sel === 0, fr(2).boxes);
    const right = $('of-coords').querySelector('input[data-k="2"]');
    right.value = String(fr(2).boxes[0][0]); right.dispatchEvent(new w.Event('change', { bubbles: true }));
    ok('a box with no width: "frame 2: box 0 (body) has no size"', msgs('of-msgs').some((m) => m === 'frame 2: box 0 (body) has no size'), msgs('of-msgs'));
    right.value = String(fr(2).boxes[0][0] + 16); right.dispatchEvent(new w.Event('change', { bubbles: true }));
    w.eval('edit((x) => { x.own.frames[2].pivot = [12, 200]; }); ofRender();');
    ok('a pivot far outside its picture is checked', msgs('of-msgs').some((m) => /^frame 2: the pivot is 168 px outside its picture/.test(m)), msgs('of-msgs'));
    w.eval('edit((x) => { x.own.frames[2].pivot = [12, 30]; }); ofRender();');
    d.querySelector('#of-msgs li').click();
    ok('clicking a check picks its frame', O.frame === +d.querySelector('#of-msgs li').dataset.frame);

    // ---- Animations
    $('own-tabs').querySelector('[data-tab="anims"]').click();
    ok('Animations tab shows', vis('own-anims') && !vis('own-frames'));
    ok('no animations: said', msgs('oa-msgs').some((m) => /needs at least one animation/.test(m)), msgs('oa-msgs'));
    O.frame = 0;
    $('oa-add').click();
    ok('Add: animation 0 with one key, looping', PS.cur.own.anims.length === 1 && J(PS.cur.own.anims[0].keys) === '[[0,8]]' && PS.cur.own.anims[0].loop === true &&
      /plays first/.test($('oa-list').textContent), PS.cur.own.anims);
    $('oa-addkey').click(); $('oa-addkey').click();
    ok('Add key: the next frames, the same length', J(PS.cur.own.anims[0].keys) === '[[0,8],[1,8],[2,8]]', PS.cur.own.anims[0].keys);
    const setLen = (j, v) => { const inp = $('oa-keys').querySelector(`input[data-d="${j}"]`); inp.value = String(v); inp.dispatchEvent(new w.Event('change', { bubbles: true })); };
    setLen(0, 10); setLen(1, 20); setLen(2, 30);
    ok('lengths in 1/60 s; the total in words', J(PS.cur.own.anims[0].keys) === '[[0,10],[1,20],[2,30]]' && /60\/60 s = 1\.00 s, then again/.test($('oa-total').textContent), $('oa-total').textContent);
    setLen(1, 0);
    ok('a length of 0 is refused', J(PS.cur.own.anims[0].keys) === '[[0,10],[1,20],[2,30]]' && $('status').classList.contains('err'));
    const sel = $('oa-keys').querySelector('select[data-f="2"]'); sel.value = '0'; sel.dispatchEvent(new w.Event('change', { bubbles: true }));
    ok('a key\'s frame from its menu', PS.cur.own.anims[0].keys[2][0] === 0);
    const sel2 = $('oa-keys').querySelector('select[data-f="2"]'); sel2.value = '2'; sel2.dispatchEvent(new w.Event('change', { bubbles: true }));
    $('oa-keys').querySelector('[data-kd="0"]').click();
    ok('a key moved later', J(PS.cur.own.anims[0].keys) === '[[1,20],[0,10],[2,30]]', PS.cur.own.anims[0].keys);
    $('oa-keys').querySelector('[data-ku="1"]').click();
    ok('and back', J(PS.cur.own.anims[0].keys) === '[[0,10],[1,20],[2,30]]');
    $('oa-name').value = 'walk'; $('oa-name').dispatchEvent(new w.Event('input'));
    ok('rename in the name field', PS.cur.own.anims[0].name === 'walk' && /walk/.test($('oa-list').textContent));
    // timing: the shared state at fixed times, then the drawn preview
    const a0 = PS.cur.own.anims[0];
    const st = (ms) => w.ownAnimState(a0, ms);
    ok('timing at 60 ticks a second (looping): 100 ms key 0, 200 ms key 1, 600 ms key 2, 1000 ms key 0 again',
      st(100).key === 0 && st(200).key === 1 && st(600).key === 2 && st(1000).key === 0 && st(1000).tick === 0 && !st(1000).done, [st(100), st(200), st(600), st(1000)]);
    O.t0 = w.performance.now() - 400;
    w.oaDraw(w.performance.now());
    ok('the preview draws that frame (400 ms: tick 24, key 1)', $('oa-cv').dataset.frame === '1' && /key 1 · frame 1 · tick 24\/60/.test($('oa-at').textContent), $('oa-at').textContent);
    const cvA = $('oa-cv');
    ok('the preview shows the packed picture', await until(() => { w.oaDraw(w.performance.now()); return Array.from(cvA.getContext('2d').getImageData(0, 0, cvA.width, cvA.height).data).some((v, i) => i % 4 === 3 && v > 0); }));
    $('oa-loop').checked = false; $('oa-loop').dispatchEvent(new w.Event('change'));
    ok('loop off: once, then it holds its last frame', a0.loop === false && /then it holds its last frame/.test($('oa-total').textContent) && /once/.test($('oa-list').textContent));
    ok('timing, once: 1000 ms holds key 2 and has ended', st(1000).key === 2 && st(1000).done && st(990).done === false && st(5000).key === 2, [st(990), st(1000)]);
    O.t0 = w.performance.now() - 1500;
    w.oaDraw(w.performance.now());
    ok('the preview says it ended (anim_done)', $('oa-cv').dataset.frame === '2' && $('oa-cv').dataset.done === '1' && /ended \(anim_done\)/.test($('oa-at').textContent), $('oa-at').textContent);
    ok('animation 0 playing once is noted', msgs('oa-msgs').some((m) => /animation 0 plays once/.test(m)), msgs('oa-msgs'));
    $('oa-restart').click();
    await sleep(250);
    ok('in real time: Restart, ~250 ms later it shows key 1 (game speed)', $('oa-cv').dataset.key === '1', $('oa-at').textContent);
    $('oa-play').click();
    await sleep(60);
    const paused = $('oa-at').textContent;
    await sleep(300);
    ok('Pause holds the frame', O.playing === false && $('oa-play').textContent === 'Play' && $('oa-at').textContent === paused, [paused, $('oa-at').textContent]);
    $('oa-play').click();
    // more animations, reorder, delete, patrol follows
    $('oa-add').click();
    $('oa-name').value = 'bite'; $('oa-name').dispatchEvent(new w.Event('input'));
    $('oa-add').click();
    ok('three animations', PS.cur.own.anims.length === 3 && O.anim === 2 && PS.cur.own.anims[1].name === 'bite');
    w.eval('edit((x) => { x.own.move = { think: "patrol", gravity: true, box: "auto", half: null, patrol: { idle: 1, walk: 0 } }; })');
    O.anim = 1; $('oa-up').click();
    ok('▲ moves bite to 0; the patrol\'s numbers follow', PS.cur.own.anims[0].name === 'bite' && PS.cur.own.anims[1].name === 'walk' && O.anim === 0 &&
      PS.cur.own.move.patrol.idle === 0 && PS.cur.own.move.patrol.walk === 1 && /AI's anim numbers are not changed/.test($('status').textContent), PS.cur.own.move.patrol);
    $('oa-down').click();
    ok('▼ moves it back', PS.cur.own.anims[1].name === 'bite' && O.anim === 1 && PS.cur.own.move.patrol.idle === 1);
    O.anim = 2; w.oaRender(); $('oa-del').click();
    ok('Delete removes the picked one', PS.cur.own.anims.length === 2 && PS.cur.own.anims.map((a) => a.name).join() === 'walk,bite');
    w.eval('edit((x) => { x.own.move.patrol.idle = 5; }); oaRender();');
    ok('a patrol animation that does not exist is checked', msgs('oa-msgs').some((m) => /patrol's idle animation is 5, which doesn't exist/.test(m)), msgs('oa-msgs'));
    w.eval('edit((x) => { x.own.move = { think: "idle", gravity: false, box: null }; }); oaRender();');
    // AI cross-check
    w.eval(`edit((x) => { x.ai = { mode: 'replace', level: 'script', script: 'state a:\\n    anim 1\\n    attack 4\\n    wait 1\\n    anim 9\\n' }; }); oaRender();`);
    ok('the AI plays an animation that does not exist: warned (4 and 9, not 1)', await until(() => msgs('oa-msgs').some((m) => /the AI plays animation 4 \("attack 4", line 3 of its script\), which doesn't exist: there are 2 \(0-1\)/.test(m)) &&
      msgs('oa-msgs').some((m) => /animation 9 \("anim 9", line 5/.test(m)) && !msgs('oa-msgs').some((m) => /animation 1 /.test(m))), msgs('oa-msgs'));
    w.eval(`edit((x) => { x.ai = { mode: 'replace', level: 'script', script: 'state a:\\n    anim 1\\n' }; }); oaRender();`);
    ok('an AI within the animations: no warning', !msgs('oa-msgs').some((m) => /the AI plays/.test(m)), msgs('oa-msgs'));
    w.eval('edit((x) => { delete x.ai; });');
    // the Art tab again, then save: the server keeps it and packs it
    $('own-tabs').querySelector('[data-tab="art"]').click();
    ok('Art tab again', vis('own-art') && !vis('own-anims'));
    $('em-save').click();
    ok('Save keeps pivots, boxes, animations and their loop flags', await until(() => !PS.dirty), $('status').textContent);
    const lib = (await api('/api/enemylib')).enemies.find((e) => e.id === made[0]);
    ok('saved: frame 0\'s boxes and pivot, animation 0 once, animation 1 looping', lib && J(lib.own.frames[0].boxes) === J(fr(0).boxes) && J(lib.own.frames[0].pivot) === J(fr(0).pivot) &&
      lib.own.anims[0].loop === false && lib.own.anims[1].loop === true && J(lib.own.anims[0].keys) === '[[0,10],[1,20],[2,30]]', lib && lib.own);
    const pk = await post('/api/enemylib/own_pack', { enemy: lib });
    ok('the server packs it with those boxes (picture coordinates)', J(pk.frames[0].boxes) === J(lib.own.frames[0].boxes) && J(pk.frames[0].pivot) === J(lib.own.frames[0].pivot), pk.frames[0].boxes);
  } catch (e) {
    ok('no exception', false, e.stack || String(e));
  } finally {
    if (frame) frame.remove();
    for (const id of made) await post('/api/enemylib/delete', { id }).catch(() => {});
  }
  ok('cleaned up', !(await api('/api/enemylib')).enemies.some((e) => made.includes(e.id)));
  return out;
})();
