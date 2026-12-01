// Loop editor: a track's waveform, played the way the game plays music (from the start; at the loop end it jumps back
// to the loop start, forever; what comes after the loop end is cut off on import), with loop start and end markers to
// drag or type. Used by the Music tab's import box (music.js). Files the browser can't decode (MIDI, WMA, AC3, ...)
// are decoded by the editor for the preview (POST /api/musicpacks/source_preview).
//   const le = new LoopEditor(element, { onChange })
//   await le.load(file, dataUrl)      // dataUrl: the file as a data: URL (only fetched when the server must decode)
//   le.loop()  -> { loop, loop_start, loop_end }   (seconds; null start/end: the whole track)
//   le.setLooping(bool); le.clear()
(function () {
  const SNAP_S = 0.01;   // (snap to a zero crossing within 10 ms: a loop seam without a click)
  // One audio graph for the tab: every preview goes through the master volume (listening only: never imported).
  const A = { ctx: null, master: null, level: 0.8 };
  try { const v = parseFloat(localStorage.getItem('hodMusicMaster')); if (isFinite(v)) A.level = Math.max(0, Math.min(1, v)); } catch (e) { /* (no storage) */ }
  function audio() {
    if (!A.ctx) {
      A.ctx = new (window.AudioContext || window.webkitAudioContext)();
      A.master = A.ctx.createGain(); A.master.gain.value = A.level; A.master.connect(A.ctx.destination);
    }
    if (A.ctx.state === 'suspended') A.ctx.resume();
    return A;
  }
  function setMaster(level) {
    A.level = Math.max(0, Math.min(1, level));
    if (A.master) A.master.gain.value = A.level;
    try { localStorage.setItem('hodMusicMaster', String(A.level)); } catch (e) { /* (no storage) */ }
  }
  const LONGEST = 31 * 60;   // (seconds: the importers refuse more than 30 minutes)
  const CANVAS_H = 96;       // (the waveform's height in CSS pixels)
  function mediaSeconds(file) {   // a file's length from its header (no decoding), NaN when the browser can't tell
    return new Promise((res) => {
      const a = new Audio(), u = URL.createObjectURL(file);
      const done = (v) => { URL.revokeObjectURL(u); a.removeAttribute('src'); res(v); };
      a.preload = 'metadata';
      a.onloadedmetadata = () => done(isFinite(a.duration) ? a.duration : NaN);
      a.onerror = () => done(NaN);
      setTimeout(() => done(NaN), 5000);
      a.src = u;
    });
  }
  function stats(buf) {   // {rms, peak} in dBFS over the whole track (all channels)
    let sum = 0, peak = 0, n = 0;
    for (let c = 0; c < buf.numberOfChannels; c++) {
      const d = buf.getChannelData(c);
      for (let i = 0; i < d.length; i++) { const v = d[i]; sum += v * v; const a = v < 0 ? -v : v; if (a > peak) peak = a; }
      n += d.length;
    }
    const db = (x) => (x > 0 ? 20 * Math.log10(x) : -120);
    return { rms: db(Math.sqrt(sum / Math.max(1, n))), peak: db(peak) };
  }
  const fmt = (s) => {
    if (!isFinite(s)) return '–';
    const m = Math.floor(s / 60), r = s - m * 60;
    return `${m}:${r < 10 ? '0' : ''}${r.toFixed(2)}`;
  };
  class LoopEditor {
    constructor(el, opts = {}) {
      this.el = el; this.onChange = opts.onChange || (() => {});
      this.buf = null; this.ctx = null; this.src = null; this.looping = true; this.gainDb = 0; this.gain = null; this.st = null;
      players.add(this);   // (one thing plays at a time: LoopEditor.stopOthers)
      this.ls = 0; this.le = 0; this.v0 = 0; this.v1 = 0; this.drag = null; this.peaks = null; this.token = 0;
      el.classList.add('le');
      el.innerHTML = `
        <div class="le-msg small muted"></div>
        <div class="le-wrap"><canvas class="le-canvas" height="96"></canvas></div>
        <div class="le-bar small">
          <button class="le-play small" title="Play from the start, looping as the game does">▶ Play</button>
          <button class="le-seam small" title="Play the last few seconds before the loop end, then the jump back to the loop start">▶ Hear the loop</button>
          <button class="le-stop small" title="Stop">■</button>
          <span class="le-time muted"></span>
          <span class="grow"></span>
          <label class="le-l">Loop start <input class="le-ls" type="number" min="0" step="0.01" size="7"></label>
          <button class="le-set-ls small" title="Loop start at the play position">⇤ here</button>
          <label class="le-l">end <input class="le-le" type="number" min="0" step="0.01" size="7"></label>
          <button class="le-set-le small" title="Loop end at the play position">here ⇥</button>
          <label class="le-l" title="Move a loop point to the nearest zero crossing (within 10 ms): a seam without a click"><input class="le-snap" type="checkbox" checked> snap</label>
          <button class="le-whole small" title="Loop the whole track">Whole track</button>
          <button class="le-fit small" title="Show the whole track (the mouse wheel zooms, dragging pans)">Fit</button>
        </div>`;
      this.q = (c) => el.querySelector(c);
      this.canvas = this.q('.le-canvas');
      this.q('.le-play').onclick = () => this.play(0);
      this.q('.le-seam').onclick = () => this.play(Math.max(this.looping ? this.ls : 0, this.le - 4));
      this.q('.le-stop').onclick = () => this.stop();
      this.q('.le-whole').onclick = () => { this.anchor(); this.ls = 0; this.le = this.dur(); this.changed(); };
      this.q('.le-fit').onclick = () => { this.v0 = 0; this.v1 = this.dur(); this.draw(); };
      this.q('.le-set-ls').onclick = () => this.setPoint('ls', this.pos());
      this.q('.le-set-le').onclick = () => this.setPoint('le', this.pos());
      for (const [cls, k] of [['.le-ls', 'ls'], ['.le-le', 'le']]) {
        this.q(cls).addEventListener('change', () => { const v = parseFloat(this.q(cls).value); if (isFinite(v)) this.setPoint(k, v, true); else this.changed(); });
      }
      this.canvas.addEventListener('pointerdown', (e) => this.down(e));
      this.canvas.addEventListener('pointermove', (e) => this.move(e));
      this.canvas.addEventListener('pointerup', (e) => this.up(e));
      this.canvas.addEventListener('pointercancel', () => { this.drag = null; });
      this.canvas.addEventListener('wheel', (e) => this.wheel(e), { passive: false });
      this.resize = () => { if (this.buf) this.draw(); };
      window.addEventListener('resize', this.resize);
      this.clear();
    }
    dur() { return this.buf ? this.buf.duration : 0; }
    msg(t, warn) { const m = this.q('.le-msg'); m.textContent = t || ''; m.classList.toggle('le-warn', !!warn); }
    clear() {
      if (this.abort) this.abort.abort();
      this.stop(); this.buf = null; this.peaks = null; this.st = null; this.cursor = 0; this.token++;
      this.kept = null; this.loading = false;
      this.el.classList.add('hidden');
    }
    async load(file, getDataUrl, opts = {}) {   // opts.soundfont: a MIDI file is rendered as its import will be;
      const token = ++this.token;                 // opts.keepLoop: the same music again (another SoundFont): its loop stays
      // (the loop to keep survives a reload still in progress or one that failed: [start, end, end-is-the-end])
      this.kept = opts.keepLoop ? (this.buf ? [this.ls, this.le, this.le >= this.dur() - 0.001] : this.kept || null) : null;
      const keep = this.kept;
      if (this.abort) this.abort.abort();   // (a server render still running for an older pick: not wanted any more)
      this.stop(); this.buf = null; this.st = null; this.peaks = null; this.cursor = 0; this.loading = true;
      this.el.classList.remove('hidden');
      this.msg(`Reading ${file.name}…`); this.changed();   // (no file yet: the loop boxes clear, the controls wait)
      let buf = null;
      try {
        this.ctx = audio().ctx;   // (inside: a failure ends in the "No preview" message, never a load that never ends)
        if (/\.midi?$/i.test(file.name)) throw new Error('MIDI');   // (the browser can't play MIDI)
        const secs = await mediaSeconds(file);   // (an hour of audio decoded whole would take gigabytes here)
        if (secs > LONGEST) {
          if (token === this.token) {
            this.loading = false;
            this.msg(`${file.name} plays for ${Math.round(secs / 60)} minutes: game music is at most 30 minutes, so it can't be imported. Shorten it first.`, true);
          }
          return false;
        }
        buf = await this.ctx.decodeAudioData(await file.arrayBuffer());
      } catch (e) {   // (MIDI, WMA, AC3, ...: the editor decodes a preview, at most 31 minutes)
        if (token !== this.token) return false;
        this.msg(`Decoding ${file.name} for the preview…`);
        try {
          this.abort = new AbortController();
          const r = await fetch('/api/musicpacks/source_preview', { method: 'POST', headers: { 'Content-Type': 'application/json' },
            signal: this.abort.signal,
            body: JSON.stringify({ filename: file.name, data: await getDataUrl(), soundfont: opts.soundfont || null }) });
          if (!r.ok) throw new Error(((await r.json().catch(() => ({}))).error) || r.statusText);
          buf = await this.ctx.decodeAudioData(await r.arrayBuffer());
        } catch (e2) {
          if (token === this.token) {
            this.loading = false;
            this.msg(`No preview: ${e2.message}. Importing may still work, if the importer can read the file (` + (keep && this.looping
              ? `with the loop set before, ${fmt(keep[0])} to ${keep[2] ? 'the end' : fmt(keep[1])})` : 'the whole track loops)'), true);
            this.changed();
          }
          return false;
        }
      }
      if (token !== this.token) return false;   // (another file was picked meanwhile)
      this.loading = false; this.kept = null;
      this.buf = buf; this.ls = 0; this.le = buf.duration; this.v0 = 0; this.v1 = buf.duration;
      if (opts.initLoop) {   // (a track already imported: its loop as it is now)
        const il = opts.initLoop;
        this.le = il.end == null ? buf.duration : Math.min(buf.duration, il.end);
        this.ls = Math.max(0, Math.min(il.start || 0, this.le - 0.05));
      }
      if (keep) {   // (the notes keep their times whichever SoundFont plays them; an end at the end stays at the end)
        this.le = keep[2] ? buf.duration : Math.min(buf.duration, keep[1]);
        this.ls = Math.max(0, Math.min(keep[0], this.le - 0.05));
      }
      this.peaks = this.mono(buf); this.st = stats(buf);
      this.msg(`${file.name}: ${fmt(buf.duration)}. Drag the green (loop start) and red (loop end) lines, or type the times; the music loops between them in the game.`);
      this.changed();
      return true;
    }
    mono(buf) {   // (one channel to draw and to find zero crossings in)
      const n = buf.length, a = new Float32Array(n);
      for (let c = 0; c < buf.numberOfChannels; c++) {
        const d = buf.getChannelData(c);
        for (let i = 0; i < n; i++) a[i] += d[i] / buf.numberOfChannels;
      }
      return a;
    }
    snap(t) {
      if (!this.q('.le-snap').checked || !this.peaks) return t;
      const sr = this.buf.sampleRate, p = this.peaks, i0 = Math.round(t * sr), w = Math.round(SNAP_S * sr);
      for (let d = 0; d <= w; d++) {
        for (const i of [i0 - d, i0 + d]) {
          if (i > 0 && i < p.length && (p[i - 1] <= 0) !== (p[i] <= 0)) return i / sr;
        }
      }
      return t;
    }
    anchor() {   // before loop points change during playback: the cursor follows from where the music really is
      if (this.src) { this.from = this.pos(); this.t0 = this.ctx.currentTime; }
    }
    setPoint(k, t, typed) {
      if (!this.buf) return;
      this.anchor();
      const d = this.dur(), min = 0.05;
      t = Math.max(0, Math.min(d, typed ? t : this.snap(t)));
      if (k === 'ls') this.ls = Math.min(t, this.le - min); else this.le = Math.max(t, this.ls + min);
      this.ls = Math.max(0, this.ls); this.le = Math.min(d, this.le);
      this.changed();
    }
    changed() {
      if (this.buf) {
        this.q('.le-ls').value = this.ls.toFixed(2); this.q('.le-le').value = this.le.toFixed(2);
        this.q('.le-ls').max = this.q('.le-le').max = this.dur().toFixed(2);
        if (this.src) {
          this.src.loopStart = this.ls; this.src.loopEnd = this.le;
          if (this.looping && this.from >= this.le) { this.from = this.ls; this.t0 = this.ctx.currentTime; }   // (Web Audio jumps back too)
        }
      } else {
        this.q('.le-ls').value = ''; this.q('.le-le').value = '';
      }
      for (const c of ['.le-ls', '.le-le', '.le-set-ls', '.le-set-le', '.le-snap', '.le-whole', '.le-seam']) this.q(c).disabled = !this.buf || !this.looping;
      for (const c of ['.le-play', '.le-stop', '.le-fit']) this.q(c).disabled = !this.buf;
      this.draw(); this.onChange(this.loop());
    }
    setLooping(on) { this.anchor(); this.looping = !!on; if (this.src) this.src.loop = this.looping; this.changed(); }
    setGain(db) {   // the import's volume gain (dB): heard here as it will be imported
      this.gainDb = isFinite(db) ? db : 0;
      if (this.gain) this.gain.gain.value = Math.pow(10, this.gainDb / 20);
    }
    stats() { return this.st; }   // {rms, peak} dBFS of the file as it is (before the gain), or null
    loop() {   // -> what the import sends (null start/end: the whole track, exactly)
      if (!this.looping) return { loop: false, loop_start: null, loop_end: null };
      if (!this.buf) {   // (a reload of the same music in progress, or failed: the loop set before still counts)
        const k = this.kept;
        return k ? { loop: true, loop_start: k[0] < 0.001 ? null : +k[0].toFixed(6), loop_end: k[2] ? null : +k[1].toFixed(6) }
          : { loop: true, loop_start: null, loop_end: null };
      }
      // (each end on its own: an end at the track's end is sent as "the end", never as a time the import's own
      // decode might find a few samples past its last one)
      const atStart = this.ls < 0.001, atEnd = this.le > this.dur() - 0.001;
      return { loop: true, loop_start: atStart ? null : +this.ls.toFixed(6), loop_end: atEnd ? null : +this.le.toFixed(6) };
    }
    play(from) {
      if (!this.buf) return;
      this.stop();
      const a = audio();
      if (!this.gain) { this.gain = a.ctx.createGain(); this.gain.connect(a.master); }
      this.gain.gain.value = Math.pow(10, this.gainDb / 20);
      LoopEditor.stopOthers(this);
      const s = this.ctx.createBufferSource();
      s.buffer = this.buf; s.loop = this.looping; s.loopStart = this.ls; s.loopEnd = this.le;
      s.connect(this.gain);
      const end = this.looping ? this.le : this.dur();
      from = Math.max(0, Math.min(from, end - 0.01));
      s.start(0, from);
      s.onended = () => { if (this.src === s) this.stop(); };   // (also when looping is turned off while it plays)
      this.src = s; this.t0 = this.ctx.currentTime; this.from = from;
      const tick = () => { if (this.src !== s) return; this.draw(); this.raf = requestAnimationFrame(tick); };
      tick();
    }
    stop() {   // (the cursor stays where the music stopped: the "here" buttons use it)
      if (this.src) { this.cursor = this.pos(); try { this.src.stop(); } catch (e) { /* (already ended) */ } this.src.disconnect(); }
      this.src = null; cancelAnimationFrame(this.raf); this.draw();
    }
    pos() {   // the play position in the track (seconds), following the loop as the game does
      if (!this.src) return this.cursor || 0;
      let p = this.from + (this.ctx.currentTime - this.t0);
      if (this.looping && p >= this.le && this.le > this.ls) p = this.ls + ((p - this.ls) % (this.le - this.ls));
      return Math.min(p, this.dur());
    }
    x2t(x) { return this.v0 + (x / this.canvas.clientWidth) * (this.v1 - this.v0); }
    t2x(t) { return ((t - this.v0) / (this.v1 - this.v0)) * this.canvas.clientWidth; }
    down(e) {
      if (!this.buf) return;
      const x = e.offsetX, near = (t) => Math.abs(this.t2x(t) - x) <= 6;
      this.canvas.setPointerCapture(e.pointerId);
      this.drag = this.looping && near(this.le) ? 'le' : this.looping && near(this.ls) ? 'ls' : { pan: x, v0: this.v0, v1: this.v1, moved: false };
    }
    move(e) {
      if (!this.buf) return;
      const x = e.offsetX;
      if (!this.drag) {
        const near = (t) => this.looping && Math.abs(this.t2x(t) - x) <= 6;
        this.canvas.style.cursor = near(this.ls) || near(this.le) ? 'ew-resize' : 'pointer';
        return;
      }
      if (this.drag === 'ls' || this.drag === 'le') { this.setPoint(this.drag, this.x2t(x)); return; }
      const dt = ((this.drag.pan - x) / this.canvas.clientWidth) * (this.drag.v1 - this.drag.v0);
      if (Math.abs(this.drag.pan - x) > 3) this.drag.moved = true;
      if (this.drag.moved) this.view(this.drag.v0 + dt, this.drag.v1 + dt);
    }
    up(e) {
      const d = this.drag;
      this.drag = null;
      if (d && typeof d === 'object' && !d.moved) {   // (a click: play from there)
        this.cursor = this.x2t(e.offsetX);
        if (this.src) this.play(this.cursor); else this.draw();
      }
    }
    wheel(e) {
      if (!this.buf) return;
      e.preventDefault();
      const t = this.x2t(e.offsetX), f = e.deltaY > 0 ? 1.25 : 0.8;
      this.view(t - (t - this.v0) * f, t + (this.v1 - t) * f);
    }
    view(a, b) {
      const d = this.dur(), w = Math.min(d, Math.max(0.05, b - a));
      a = Math.max(0, Math.min(d - w, a));
      this.v0 = a; this.v1 = a + w; this.draw();
    }
    draw() {
      const c = this.canvas, wpx = c.clientWidth || 600, hpx = CANVAS_H, dpr = window.devicePixelRatio || 1;
      if (c.width !== Math.round(wpx * dpr)) c.width = Math.round(wpx * dpr);
      if (c.height !== Math.round(hpx * dpr)) c.height = Math.round(hpx * dpr);   // (sharp on high-DPI screens too)
      c.style.height = hpx + 'px';
      const g = c.getContext('2d'), css = getComputedStyle(document.documentElement);
      const col = (n, d) => (css.getPropertyValue(n) || d).trim();
      g.setTransform(c.width / wpx, 0, 0, c.height / hpx, 0, 0);
      g.fillStyle = col('--void', '#121419'); g.fillRect(0, 0, wpx, hpx);
      this.q('.le-time').textContent = this.buf ? `${fmt(this.pos())} / ${fmt(this.dur())}` : '';
      if (!this.buf) return;
      const sr = this.buf.sampleRate, p = this.peaks, mid = hpx / 2;
      if (this.looping) {   // the loop region, and the cut-off part after it
        g.fillStyle = col('--accent-12', 'rgba(76,201,176,.12)');
        g.fillRect(this.t2x(this.ls), 0, this.t2x(this.le) - this.t2x(this.ls), hpx);
        g.fillStyle = 'rgba(0,0,0,.45)';
        g.fillRect(this.t2x(this.le), 0, wpx - this.t2x(this.le), hpx);
      }
      g.strokeStyle = col('--l-bg', '#5b8fd9'); g.beginPath();
      for (let x = 0; x < wpx; x++) {
        const i0 = Math.floor(this.x2t(x) * sr), i1 = Math.max(i0 + 1, Math.floor(this.x2t(x + 1) * sr));
        let lo = 0, hi = 0;
        for (let i = Math.max(0, i0); i < Math.min(p.length, i1); i += Math.max(1, ((i1 - i0) / 400) | 0)) {
          const v = p[i]; if (v < lo) lo = v; if (v > hi) hi = v;
        }
        g.moveTo(x + 0.5, mid - hi * mid); g.lineTo(x + 0.5, mid - lo * mid + 1);
      }
      g.stroke();
      const line = (t, color, label) => {
        const x = Math.round(this.t2x(t)) + 0.5;
        if (x < -2 || x > wpx + 2) return;
        g.strokeStyle = color; g.lineWidth = 2; g.beginPath(); g.moveTo(x, 0); g.lineTo(x, hpx); g.stroke(); g.lineWidth = 1;
        if (label) { g.fillStyle = color; g.font = '10px sans-serif'; g.fillText(label, Math.min(x + 3, wpx - 40), 11); }
      };
      if (this.looping) { line(this.ls, col('--l-player', '#5fd38a'), 'loop start'); line(this.le, col('--danger', '#e5566d'), 'loop end'); }
      if (this.src || this.cursor) line(this.pos(), col('--text', '#d9dee7'));
    }
  }
  // Only one thing plays at a time (the loop editor, the reference, the page's <audio>).
  const players = new Set();
  LoopEditor.stopOthers = (me) => {   // me: the loop editor, the reference player or the <audio> element that starts
    for (const p of players) if (p !== me) p.stop();
    document.querySelectorAll('audio').forEach((el) => { if (el !== me && !el.paused) el.pause(); });
  };
  LoopEditor.setMaster = setMaster;
  LoopEditor.master = () => A.level;
  LoopEditor.stats = stats;
  const realCtor = LoopEditor;

  // The game's own music (Chapter 1), played as the game plays it, to master imports against: its loop, and its cue
  // volume relative to an import's (imports use the stage music's cue settings).
  class RefPlayer {
    constructor(el, refs, opts = {}) {
      this.el = el; this.refs = refs || []; this.onStats = opts.onStats || (() => {});
      this.bufs = {}; this.st = {}; this.src = null;
      players.add(this);
      if (!this.refs.length) { el.innerHTML = '<span class="muted">The game\'s own music is not found here (no reference to master against).</span>'; return; }
      el.innerHTML = `<span class="muted">Reference:</span>
        <select class="rp-sel">${this.refs.map((r, i) => `<option value="${i}">${r.label.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</option>`).join('')}</select>
        <button class="rp-play small" title="Play the game's own track as the game plays it (its loop; louder or quieter as its in-game cue volume sets it)">▶ Play</button>
        <button class="rp-stop small">■</button>
        <span class="rp-info muted"></span>`;
      this.q = (c) => el.querySelector(c);
      this.q('.rp-play').onclick = () => this.play().catch((e) => this.info('No reference: ' + e.message, true));
      this.q('.rp-stop').onclick = () => this.stop();
      this.q('.rp-sel').onchange = () => { this.stop(); this.show(); this.onStats(this.current()); };
      this.show();
    }
    ref() { return this.refs[+this.q('.rp-sel').value || 0]; }
    info(t, warn) { const i = this.q('.rp-info'); i.textContent = t; i.classList.toggle('le-warn', !!warn); }
    show() {
      const r = this.ref(), s = this.st[r.cue];
      const vs = r.vs_import_db ? `; the game plays it ${Math.abs(r.vs_import_db).toFixed(1)} dB ${r.vs_import_db > 0 ? 'louder' : 'quieter'} than an import (its cue volume)` : '; same in-game cue volume as imports';
      this.info(`${r.codec} ${Math.round(r.rate / 1000)} kHz, ${r.seconds.toFixed(1)} s, loops ${r.loop_start_s.toFixed(2)}–${r.loop_end_s.toFixed(2)} s${vs}` +
        (s ? `. Loudness ${s.rms.toFixed(1)} dB RMS, peak ${s.peak.toFixed(1)} dB` : ''));
    }
    current() {   // {rms (as heard in the game, relative to an import), label} once decoded, else null
      if (!this.refs.length) return null;
      const r = this.ref(), s = this.st[r.cue];
      return s ? { rms: s.rms + (r.vs_import_db || 0), peak: s.peak, label: r.label } : null;
    }
    load(r) {   // (one decode per track, shared by Play and Match while it runs)
      if (!this.bufs[r.cue]) {
        this.info('Decoding ' + r.label + '…');
        this.bufs[r.cue] = (async () => {
          const resp = await fetch(r.url, { cache: 'no-store' });
          if (!resp.ok) throw new Error(((await resp.json().catch(() => ({}))).error) || resp.statusText);
          const buf = await audio().ctx.decodeAudioData(await resp.arrayBuffer());
          this.st[r.cue] = stats(buf);
          this.show(); this.onStats(this.current());
          return buf;
        })();
        this.bufs[r.cue].catch(() => { delete this.bufs[r.cue]; });   // (a failed decode can be tried again)
      }
      return this.bufs[r.cue];
    }
    async play() {
      const token = this.token = (this.token || 0) + 1;   // (■ or another Play during the first decode cancels this one)
      const r = this.ref(), buf = await this.load(r), a = audio();
      if (token !== this.token) return;
      this.stop(); LoopEditor.stopOthers(this);
      if (!this.gain) { this.gain = a.ctx.createGain(); this.gain.connect(a.master); }
      this.gain.gain.value = Math.pow(10, (r.vs_import_db || 0) / 20);
      const s = a.ctx.createBufferSource();
      s.buffer = buf; s.loop = r.loop; s.loopStart = r.loop_start_s; s.loopEnd = r.loop_end_s || buf.duration;
      s.connect(this.gain); s.start();
      this.src = s;
    }
    stop() {
      this.token = (this.token || 0) + 1;
      if (this.src) { try { this.src.stop(); } catch (e) { /* (ended) */ } this.src.disconnect(); this.src = null; }
    }
    async measure() { return this.refs.length ? this.load(this.ref()).then(() => this.current()) : null; }
  }
  window.LoopEditor = realCtor;
  window.RefPlayer = RefPlayer;
})();
