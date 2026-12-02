// The Character Viewer (/characters, served by the Mod Loader through hodlib/charviewer.py). Read-only.
// The data model: docs/research/CHARACTER_VIEWER_DESIGN.md section 5. The animation clock: spriteanim.js.
'use strict';
const $ = id => document.getElementById(id);
const CV = window.CV = {list: [], key: '', D: null, img: null, clip: null, item: null, playing: true, seconds: 0,
  last: 0, lastKey: -1, lastPass: -1, audio: {}, played: []};

function esc(s) { return String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c])); }
async function getJSON(u) {
  const r = await fetch(u, {cache: 'no-store'});
  const j = await r.json().catch(() => ({error: 'bad answer (' + r.status + ')'}));
  if (!r.ok || j.error) throw new Error(j.error || r.statusText);
  return j;
}
function msg(t) { $('cv-msg').textContent = t || ''; $('cv-msg').classList.toggle('hidden', !t); }

// ---------------------------------------------------------------- loading
async function init() {
  try {
    const j = await getJSON('/api/charview/list');
    CV.list = j.characters;
    $('cv-fps').innerHTML = j.fps.map(f => '<option' + (f === 60 ? ' selected' : '') + '>' + f + '</option>').join('');
    const pick = $('cv-pick');
    const grp = (kind, label) => {
      const rows = CV.list.filter(c => c.kind === kind);
      if (!rows.length) return '';
      return '<optgroup label="' + label + '">' + rows.map(c => '<option value="' + esc(c.key) + '"' + (c.ok ? '' : ' disabled') +
        '>' + esc(c.name) + (c.kind === 'custom' ? ' (' + esc(c.mod.title) + ', on ' + esc(c.host) + ')' : '') +
        (c.ok ? '' : ' — ' + esc(c.why)) + '</option>').join('') + '</optgroup>';
    };
    pick.innerHTML = grp('base', 'Game characters') + grp('custom', 'Custom characters (installed mods)');
    const want = new URLSearchParams(location.search).get('key');
    const first = CV.list.find(c => c.key === want && c.ok) || CV.list.find(c => c.ok);
    if (first) { pick.value = first.key; await load(first.key); } else msg('No character can be shown: the game\'s files are not set up.');
  } catch (e) { msg('Could not list the characters: ' + e.message); }
}

async function load(key) {
  msg('');
  CV.key = key; CV.D = null; CV.clip = null;
  $('cv-list').innerHTML = '<div class="muted small" style="padding:8px">Reading the game\'s files…</div>';
  try {
    const D = await getJSON('/api/charview/data?key=' + encodeURIComponent(key));
    const img = new Image();
    await new Promise((ok, bad) => { img.onload = ok; img.onerror = () => bad(new Error('the sprite sheet did not load')); img.src = '/api/charview/sheet?key=' + encodeURIComponent(key); });
    if (CV.key !== key) return;
    CV.D = D; CV.img = img;
    renderNotes(); renderBoards(); renderList();
    const first = $('cv-list').querySelector('.row');
    if (first) first.click();
  } catch (e) { if (CV.key === key) { msg(e.message); $('cv-list').innerHTML = ''; } }
}

// ---------------------------------------------------------------- the list (states / motions / animations)
function motionOf(id) { return CV.D.motions[id] && CV.D.motions[id].id === id ? CV.D.motions[id] : CV.D.motions.find(m => m.id === id); }
function animOf(i) { return i === null || i === undefined ? null : CV.D.anims[i] || null; }
function motionLabel(m) { return m.name ? m.name + ' (' + m.id + ')' : 'motion ' + m.id; }

function items() {
  const D = CV.D, mode = $('cv-mode').value, f = $('cv-filter').value.trim().toLowerCase();
  let out = [];
  if (mode === 'states') {
    out = D.states.map(s => ({kind: 'state', id: s.id, name: s.name || 'state ' + s.id, state: s,
      tag: s.kind === 'script' ? 'script' : (s.tag === 'inferred' ? 'inferred' : ''),
      motions: s.motions.map(motionOf).filter(Boolean)}));
  } else if (mode === 'motions') {
    out = D.motions.filter(m => m.anim !== null && animOf(m.anim)).map(m => ({kind: 'motion', id: m.id,
      name: (m.name || animOf(m.anim).name || '') + ' → anim ' + m.anim, motions: [m], tag: m.source !== 'module' ? m.source : ''}));
  } else {
    out = D.anims.filter(a => a.keys.length).map(a => ({kind: 'anim', id: a.index, name: a.name || '(no name)', anim: a, tag: a.keys.length + ' keys'}));
  }
  return f ? out.filter(it => (it.id + ' ' + it.name).toLowerCase().includes(f)) : out;
}

function renderList() {
  const box = $('cv-list');
  if (!CV.D) return;
  box.innerHTML = '';
  for (const it of items()) {
    const row = document.createElement('div');
    row.className = 'row'; row.setAttribute('role', 'option');
    row.innerHTML = '<span class="id">' + esc(it.id) + '</span><span class="nm">' + esc(it.name) + '</span>' +
      (it.tag ? '<span class="tg">' + esc(it.tag) + '</span>' : '');
    row.dataset.id = it.id;
    row.onclick = () => select(it, row);
    box.appendChild(row);
    if (it.kind === 'state') {
      const mots = document.createElement('div');
      mots.className = 'mots';
      if (!it.motions.length) mots.innerHTML = '<span class="chip none" title="The RE did not read which motion this state plays: try All motions">motion not known</span>';
      for (const m of it.motions) {
        const c = document.createElement('span');
        const has = m.anim !== null && animOf(m.anim) && animOf(m.anim).keys.length;
        c.className = 'chip' + (has ? '' : ' none');
        c.textContent = motionLabel(m) + (has ? '' : ' · no art');
        c.title = has ? 'animation ' + m.anim + ' (' + (animOf(m.anim).name || 'no name') + ')' : 'this motion id has no animation in the art';
        if (has) c.onclick = ev => { ev.stopPropagation(); select(it, row, m); };
        mots.appendChild(c);
      }
      box.appendChild(mots);
    }
  }
}

function select(it, row, motion) {
  document.querySelectorAll('#cv-list .row.sel').forEach(r => r.classList.remove('sel'));
  document.querySelectorAll('#cv-list .chip.sel').forEach(r => r.classList.remove('sel'));
  if (row) row.classList.add('sel');
  CV.item = it;
  let anim = null, m = motion || null;
  if (it.kind === 'anim') anim = it.anim;
  else {
    m = m || it.motions.find(x => x.anim !== null && animOf(x.anim) && animOf(x.anim).keys.length) || null;
    anim = m ? animOf(m.anim) : null;
  }
  if (m && row && row.nextSibling && row.nextSibling.classList.contains('mots')) {
    const i = it.motions.indexOf(m);
    const chip = row.nextSibling.children[i];
    if (chip) chip.classList.add('sel');
  }
  CV.clip = anim && anim.keys.length ? {anim: anim, motion: m, ticks: anim.keys.map(k => k[1]), state: it.state || null,
    rate: m && m.speed > 0 ? m.speed : 1} : null;
  // a motion loops or plays once as its table entry says (word 1: 2 loops); a bare animation loops
  $('cv-loop').checked = m ? m.loop !== false : true;
  restart();
  renderStateSounds(); renderInfo(); renderKeys();
}

// ---------------------------------------------------------------- the player
function restart() { CV.seconds = 0; CV.lastKey = -1; CV.lastPass = -1; CV.last = performance.now(); draw(); }
function fps() { return +$('cv-fps').value || 60; }
function sample() {
  const c = CV.clip;
  if (!c) return null;
  const s = animSampleAt(c.ticks, CV.seconds, fps(), $('cv-loop').checked, c.rate);
  const total = c.ticks.reduce((a, b) => a + b, 0) || 1;
  s.pass = $('cv-loop').checked ? Math.floor(s.tick / total) : 0;   // (a clip played once has one pass)
  return s;
}

// The exe's default body box (docs/research/PLAYER_DEFAULT_HURTBOX.md): used in game for a frame without its own hurt box.
// Crouched for the host's states listed as crouched; script states and bare motions/animations are shown standing.
function defaultBox(c) {
  const db = CV.D && CV.D.character.default_box;
  if (!db) return null;
  const st = c.state, known = !!(st && st.kind === 'native' && db.crouch_states);
  const crouch = known && db.crouch_states.includes(st.id);
  return {box: crouch ? db.crouch : db.stand, posture: crouch ? 'crouched' : 'standing', assumed: !known};
}

function clipBounds(c) {
  let x0 = -16, y0 = -48, x1 = 16, y1 = 8;
  const d = defaultBox(c);
  if (d) { x0 = Math.min(x0, d.box.x); y0 = Math.min(y0, d.box.y); x1 = Math.max(x1, d.box.x + d.box.w); y1 = Math.max(y1, d.box.y + d.box.h); }
  for (const k of c.anim.keys) {
    const f = CV.D.frames[k[0]];
    x0 = Math.min(x0, f.ox); y0 = Math.min(y0, f.oy); x1 = Math.max(x1, f.ox + f.w); y1 = Math.max(y1, f.oy + f.h);
    for (const b of f.boxes) { x0 = Math.min(x0, b.x); y0 = Math.min(y0, b.y); x1 = Math.max(x1, b.x + b.w); y1 = Math.max(y1, b.y + b.h); }
  }
  return {x0, y0, x1, y1};
}

function draw() {
  const cv = $('cv-canvas'), g = cv.getContext('2d'), z = +$('cv-zoom').value;
  const c = CV.clip;
  if (!c) { g.clearRect(0, 0, cv.width, cv.height); $('cv-readout').textContent = CV.D ? 'No animation for this entry.' : ''; return; }
  const bb = clipBounds(c);
  const w = Math.max(200, (bb.x1 - bb.x0) * z + 40), h = Math.max(160, (bb.y1 - bb.y0) * z + 40);
  if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
  g.clearRect(0, 0, w, h);
  g.imageSmoothingEnabled = false;
  const px = 20 - bb.x0 * z, py = 20 - bb.y0 * z;
  const s = sample();
  const key = c.anim.keys[s.key], f = CV.D.frames[key[0]];
  g.drawImage(CV.img, f.x, f.y, f.w, f.h, px + f.ox * z, py + f.oy * z, f.w * z, f.h * z);
  const css = getComputedStyle(document.documentElement);
  const on = {hurt: $('cv-b-hurt').checked, attack: $('cv-b-attack').checked, other: $('cv-b-other').checked};
  g.lineWidth = 1;
  for (const b of f.boxes) {
    if (!on[b.role]) continue;
    g.strokeStyle = css.getPropertyValue('--' + b.role).trim();
    g.fillStyle = g.strokeStyle + '22';
    g.fillRect(px + b.x * z, py + b.y * z, b.w * z, b.h * z);
    g.strokeRect(px + b.x * z + .5, py + b.y * z + .5, b.w * z - 1, b.h * z - 1);
  }
  const hasHurt = f.boxes.some(b => b.role === 'hurt'), dflt = hasHurt ? null : defaultBox(c);
  if (dflt && on.hurt) {
    const b = dflt.box;
    g.setLineDash([3, 2]);
    g.strokeStyle = css.getPropertyValue('--hurt').trim();
    g.strokeRect(px + b.x * z + .5, py + b.y * z + .5, b.w * z - 1, b.h * z - 1);
    g.setLineDash([]);
  }
  if ($('cv-b-script').checked && c.state && c.state.boxes) {
    g.setLineDash([4, 3]);
    g.strokeStyle = css.getPropertyValue('--script').trim();
    for (const b of c.state.boxes) g.strokeRect(px + b.x * z + .5, py + b.y * z + .5, b.w * z - 1, b.h * z - 1);
    g.setLineDash([]);
  }
  if ($('cv-pivot').checked) {
    g.strokeStyle = css.getPropertyValue('--attack').trim();
    g.beginPath(); g.moveTo(px - 5, py + .5); g.lineTo(px + 6, py + .5); g.moveTo(px + .5, py - 5); g.lineTo(px + .5, py + 6); g.stroke();
  }
  const opd = f.opd;
  $('cv-readout').textContent = 'Key ' + (s.key + 1) + '/' + c.anim.keys.length + ' · art frame ' + opd + ' · ' + key[1] +
    ' tick' + (key[1] === 1 ? '' : 's') + ' (' + (key[1] * 1000 / 60).toFixed(1) + ' ms) · clock ' + s.tick.toFixed(2) +
    ' ticks · shown frame ' + s.shown + ' at ' + fps() + ' fps · boxes: ' +
    (f.boxes.map(b => b.role + ' ' + b.x + ',' + b.y + ' ' + b.w + 'x' + b.h).concat(hasHurt ? [] : [dflt ?
      'hurt (default, ' + dflt.posture + (dflt.assumed ? ' assumed' : '') + ') ' + dflt.box.x + ',' + dflt.box.y + ' ' +
      dflt.box.w + 'x' + dflt.box.h + ': default body box (exe entity+0x980, ctrl entry 164)' :
      'no hurt box in the art; the default body box is unknown for this character']).join('; '));
  document.querySelectorAll('#cv-keys span').forEach((e, i) => e.classList.toggle('cur', i === s.key));
  sounds(s);
  CV.lastKey = s.key; CV.lastPass = s.pass;
}

function tick(now) {
  requestAnimationFrame(tick);
  const dt = Math.min(0.25, (now - CV.last) / 1000);
  CV.last = now;
  if (!CV.playing || !CV.clip) return;
  const before = sample();
  CV.seconds += dt * (+$('cv-speed').value || 1);
  const after = sample();
  if (after && before && (after.shown !== before.shown)) draw();
}

function step(n) {
  CV.playing = false; $('cv-play').textContent = 'Play';
  CV.seconds = Math.max(0, (Math.floor(CV.seconds * fps() + 1e-9) + n) / fps());
  if (n < 0) { CV.lastKey = -1; CV.lastPass = -1; }
  draw();
}

function renderKeys() {
  const c = CV.clip, box = $('cv-keys');
  box.innerHTML = '';
  if (!c) return;
  const skipped = new Set(animSkippedKeys(c.ticks, fps(), c.rate));
  const total = c.ticks.reduce((a, b) => a + b, 0);
  c.anim.keys.forEach((k, i) => {
    const e = document.createElement('span');
    e.style.flex = String(k[1]);
    e.textContent = k[1];
    const f = CV.D.frames[k[0]];
    if (skipped.has(i)) e.classList.add('skip');
    if (f.boxes.some(b => b.role === 'attack')) e.classList.add('hasbox');
    e.title = 'key ' + (i + 1) + ': art frame ' + f.opd + ', ' + k[1] + '/60 s' + (skipped.has(i) ? ' — never drawn at ' + fps() + ' fps' : '') +
      (f.boxes.some(b => b.role === 'attack') ? ' — has an attack box' : '');
    e.onclick = () => { CV.playing = false; $('cv-play').textContent = 'Play'; CV.seconds = Math.ceil(c.ticks.slice(0, i).reduce((a, b) => a + b, 0) / 60 / c.rate * fps() - 1e-9) / fps(); CV.lastKey = i; draw(); };
    box.appendChild(e);
  });
  box.title = total + ' ticks = ' + (total / 60).toFixed(2) + ' s; grey keys are never drawn at ' + fps() + ' fps';
}

function renderInfo() {
  const c = CV.clip, it = CV.item, D = CV.D;
  const bits = [];
  if (it && it.state) {
    const s = it.state;
    bits.push((s.kind === 'script' ? 'Script state "' + esc(s.id) + '"' + (s.slot ? ' (base state ' + s.slot + ')' : '') : 'State ' + s.id) +
      (s.name && s.kind !== 'script' ? ' — ' + esc(s.name) : '') + (s.host ? ' (the host\'s)' : ''));
    if (s.note) bits.push(esc(s.note));
    if (s.scanned && s.scanned.length) bits.push('Motions ' + s.scanned.join(', ') + ' read from the state\'s enter code.');
    if (s.motion_names && s.motion_names.length) bits.push('Motions named in the script: ' + s.motion_names.map(esc).join(', '));
    if (s.computed_boxes) bits.push(s.computed_boxes + ' strike box(es) computed in the script (not drawn).');
  }
  if (c) bits.push('Animation ' + c.anim.index + (c.anim.name ? ' "' + esc(c.anim.name) + '"' : '') + ': ' + c.anim.keys.length +
    ' keys, ' + c.anim.ticks + ' ticks (' + (c.anim.ticks / 60).toFixed(2) + ' s)' + (c.motion ? ', motion ' + c.motion.id +
    (c.motion.source !== 'module' ? ' (' + c.motion.source + ' by the mod)' : '') + (c.motion.loop ? ', loops' : ', plays once') +
    (c.rate !== 1 ? ', speed ' + c.rate + 'x' : '') : ''));
  if (D && D.character.names_inferred) bits.push('State names are inferred by the RE; motions and boxes are read from the files.');
  $('cv-info').innerHTML = bits.join('<br>');
}

function renderNotes() {
  const D = CV.D;
  const lines = ['<b>' + esc(D.character.name) + '</b> · art: ' + esc(D.character.art || '')];
  if (D.character.kind === 'custom') lines.push('Custom character on host ' + esc(D.character.host) + ' (mod ' + esc(D.character.mod.id || D.character.mod.src) + ')');
  for (const n of D.notes || []) lines.push(esc(n));
  lines.push('Box 0 = hurt box, box 1 = attack box (the game\'s rule for player art). Weapon swings also use the weapon\'s own art, not shown here.');
  $('cv-notes').innerHTML = lines.join('<br>');
}

// ---------------------------------------------------------------- sounds
function soundURL(bank, cue) { return '/api/charview/sound?key=' + encodeURIComponent(CV.key) + '&bank=' + encodeURIComponent(bank) + '&cue=' + encodeURIComponent(cue); }
function playSound(bank, cue) {
  CV.played.push(bank + ':' + cue);
  if ($('cv-mute').checked) return;
  const u = soundURL(bank, cue);
  let a = CV.audio[u];
  if (!a) {
    a = CV.audio[u] = new Audio(u);
    a.onerror = () => { msg('That sound could not be played: ' + cue + ' (ffmpeg missing or the bank not installed?)'); };
  }
  try { a.currentTime = 0; } catch (e) { /* not loaded yet */ }
  const p = a.play();
  if (p && p.catch) p.catch(() => {});
}

function stateSounds() {
  const s = CV.clip && CV.clip.state;
  if (!s) return [];
  const out = [];
  for (const v of s.voices || []) if (v.cue) out.push({bank: '@voice', cue: v.cue, when: 'enter', what: 'voice ' + v.id});
  for (const x of s.sounds || []) out.push({bank: x.bank, cue: String(x.cue), when: x.when, what: 'hod.sound'});
  return out;
}

// Plays a state's sounds as the game would start them: "enter" at the start of each pass, a number on that key.
function sounds(s) {
  const list = stateSounds();
  if (!list.length || !CV.playing) return;
  const newPass = s.pass !== CV.lastPass, newKey = s.key !== CV.lastKey || newPass;
  for (const x of list) {
    if (x.when === 'enter' && newPass && s.key === 0) playSound(x.bank, x.cue);
    else if (typeof x.when === 'number' && newKey && s.key === x.when) playSound(x.bank, x.cue);
  }
}

function renderStateSounds() {
  const list = stateSounds(), box = $('cv-state-sounds');
  if (!CV.clip || !CV.clip.state) { box.innerHTML = '<span class="muted">Pick a state to hear its sounds.</span>'; return; }
  box.innerHTML = list.length ? list.map((x, i) => '<button class="snd" data-i="' + i + '">▶ ' + esc(x.cue) + ' <span class="muted">(' +
    esc(x.what) + ', ' + (typeof x.when === 'number' ? 'key ' + (x.when + 1) : x.when === 'enter' ? 'on enter' : 'during the state') + ')</span></button>').join('')
    : '<span class="muted">No sound known for this state' + (CV.D.character.kind === 'base' ? ' (sound effects are played by the game\'s code; their timing isn\'t read: use the boards below).' : '.') + '</span>';
  box.querySelectorAll('.snd').forEach(b => { b.onclick = () => { const x = list[+b.dataset.i]; playSound(x.bank, x.cue); }; });
}

function renderBoards() {
  const D = CV.D;
  const fill = (boxId, filterId, bank, names) => {
    const f = $(filterId).value.trim().toLowerCase();
    const rows = names.filter(n => !f || n.toLowerCase().includes(f)).slice(0, 400);
    $(boxId).innerHTML = rows.length ? rows.map(n => '<button class="snd" data-cue="' + esc(n) + '">▶ ' + esc(n) + '</button>').join('') : '<span class="muted">None.</span>';
    $(boxId).querySelectorAll('.snd').forEach(b => { b.onclick = () => playSound(bank, b.dataset.cue); });
  };
  const voice = D.voice_bank ? D.voice_bank.cues : [];
  fill('cv-voice', 'cv-vfilter', '@voice', voice);
  fill('cv-se', 'cv-sfilter', '@se', D.se || []);
  $('cv-board-voice').classList.toggle('hidden', !voice.length);
  $('cv-vfilter').oninput = () => fill('cv-voice', 'cv-vfilter', '@voice', voice);
  $('cv-sfilter').oninput = () => fill('cv-se', 'cv-sfilter', '@se', D.se || []);
}

// ---------------------------------------------------------------- wiring
$('cv-pick').onchange = () => load($('cv-pick').value);
$('cv-mode').onchange = () => { if (!CV.D) return; renderList(); const r = $('cv-list').querySelector('.row'); if (r) r.click(); };
$('cv-filter').oninput = renderList;
$('cv-play').onclick = () => { CV.playing = !CV.playing; $('cv-play').textContent = CV.playing ? 'Pause' : 'Play'; CV.last = performance.now(); };
$('cv-back').onclick = () => step(-1);
$('cv-fwd').onclick = () => step(1);
$('cv-restart').onclick = restart;
$('cv-fps').onchange = () => { renderKeys(); draw(); };
['cv-zoom', 'cv-b-hurt', 'cv-b-attack', 'cv-b-other', 'cv-b-script', 'cv-pivot', 'cv-loop'].forEach(id => { $(id).onchange = draw; });
document.addEventListener('keydown', e => {
  if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT') return;
  if (e.key === ' ') { e.preventDefault(); $('cv-play').click(); } else if (e.key === ',') step(-1); else if (e.key === '.') step(1);
});
requestAnimationFrame(tick);
init();
