// Plays recorded sounds in one shared place, with Web Audio and nothing else. Copy into the game.
//
//   const sound = new SoundScene(manifest, (file) => url);
//   await sound.start();                       // from a click or a key: browsers ask for one
//   sound.play('step', { at: player.position });
//   sound.loop('building', 0.5);               // later: sound.loop('building', 0.1, 0.3)
//   sound.listen(camera.position, forward);    // every frame
//
// manifest: { "room": { "file": "room.wav", "gain": 0.09 },     from audio-sfx sfx_room.py make
//             "sounds": { "step": { "files": ["step_01.ogg", "step_02.ogg"], "gain": 0.5 } } }
// Files are dry (sfx_kit.py build --dry). A placed sound falls with distance and its echo does not,
// so near things are clear and far things are washed: that is what makes them one place.
export class SoundScene {
  constructor(manifest, url = (file) => file) {
    Object.assign(this, { manifest, url, ctx: null, takes: {}, last: {}, loops: {}, missing: [] });
  }

  start() {
    if (this.ctx) { this.ctx.resume(); return this.ready; }
    const ctx = new AudioContext();
    this.ctx = ctx;
    const limiter = new DynamicsCompressorNode(ctx, { threshold: -6, knee: 6, ratio: 12, attack: 0.002, release: 0.2 });
    // The browser's compressor raises its own output (3.3 dB at these settings): take that back.
    limiter.connect(new GainNode(ctx, { gain: 0.66 })).connect(ctx.destination);
    this.out = new GainNode(ctx, { gain: this.manifest.gain ?? 1 });
    this.out.connect(limiter);
    this.beds = new GainNode(ctx);
    this.beds.connect(this.out);
    this.echo = new ConvolverNode(ctx, { disableNormalization: true });
    this.echo.connect(new GainNode(ctx, { gain: this.manifest.room?.gain ?? 0 })).connect(this.out);
    document.addEventListener('visibilitychange', () => (document.hidden || this.paused ? ctx.suspend() : ctx.resume()));
    this.ready = this.load();
    return this.ready;
  }

  async load() {
    const read = async (file) => {
      try {
        const reply = await fetch(this.url(file));
        if (!reply.ok) throw new Error(reply.status);
        return await this.ctx.decodeAudioData(await reply.arrayBuffer());
      } catch (error) {
        this.missing.push(file);
        console.warn(`sound not loaded: ${file} (${error.message})`);
        return null;
      }
    };
    const { room, sounds } = this.manifest;
    const jobs = Object.entries(sounds).map(async ([name, { files }]) => {
      this.takes[name] = (await Promise.all(files.map(read))).filter(Boolean);
      if (this.loops[name]) this.loop(name, this.loops[name].wanted, 1);
    });
    if (room) jobs.push(read(room.file).then((buffer) => { if (buffer) this.echo.buffer = buffer; }));
    await Promise.all(jobs);
  }

  // One take, never the same twice running. `at` places it; without it the sound is in the head.
  play(name, { at = null, gain = 1, rate = 1, vary = 0.04, delay = 0, from = 0, echo = 1 } = {}) {
    const takes = this.takes[name];
    if (!this.ctx || !takes?.length) return null;
    const pool = takes.length > 1 ? takes.filter((t) => t !== this.last[name]) : takes;
    const buffer = pool[Math.floor(Math.random() * pool.length)];
    this.last[name] = buffer;
    const { ctx } = this;
    const source = new AudioBufferSourceNode(ctx, { buffer, playbackRate: rate * (1 + (Math.random() * 2 - 1) * vary) });
    const level = new GainNode(ctx, { gain: (this.manifest.sounds[name].gain ?? 1) * gain * (0.9 + Math.random() * 0.2) });
    source.connect(level);
    if (at) {
      const place = new PannerNode(ctx, { panningModel: 'HRTF', distanceModel: 'inverse', refDistance: 1, positionX: at.x, positionY: at.y, positionZ: at.z });
      level.connect(place).connect(this.out);
      if (echo) level.connect(new GainNode(ctx, { gain: echo })).connect(this.echo);
    } else {
      level.connect(this.out);
    }
    source.start(ctx.currentTime + delay, from);
    return { stop: (seconds = 0.05) => { level.gain.setTargetAtTime(0, ctx.currentTime, seconds / 3); source.stop(ctx.currentTime + seconds * 2); } };
  }

  // Stops every sound where it is, and goes on from there.
  pause(paused) {
    this.paused = paused;
    if (this.ctx) (paused ? this.ctx.suspend() : this.ctx.resume());
  }

  // Start a bed, or move the one that plays to another level.
  loop(name, gain, seconds = 2) {
    const loop = (this.loops[name] ??= { wanted: 0 });
    loop.wanted = gain;
    const buffer = this.takes[name]?.[0];
    if (!this.ctx || !buffer) return;
    if (!loop.level) {
      loop.level = new GainNode(this.ctx, { gain: 0 });
      const source = new AudioBufferSourceNode(this.ctx, { buffer, loop: true });
      source.connect(loop.level).connect(this.beds);
      source.start(0, Math.random() * buffer.duration);
    }
    loop.level.gain.cancelScheduledValues(this.ctx.currentTime);
    loop.level.gain.setTargetAtTime(gain * (this.manifest.sounds[name].gain ?? 1), this.ctx.currentTime, seconds / 3);
  }

  // Lower every bed so something can be heard, and bring them back later.
  hush(level = 1, seconds = 0.2) {
    if (this.ctx) this.beds.gain.setTargetAtTime(level, this.ctx.currentTime, seconds / 3);
  }

  listen(position, forward) {
    if (!this.ctx) return;
    const { listener } = this.ctx;
    if (!listener.positionX) { // Firefox
      listener.setPosition(position.x, position.y, position.z);
      listener.setOrientation(forward.x, forward.y, forward.z, 0, 1, 0);
      return;
    }
    const now = this.ctx.currentTime;
    for (const [name, value] of [['positionX', position.x], ['positionY', position.y], ['positionZ', position.z],
      ['forwardX', forward.x], ['forwardY', forward.y], ['forwardZ', forward.z]]) {
      listener[name].setTargetAtTime(value, now, 0.02);
    }
  }
}
