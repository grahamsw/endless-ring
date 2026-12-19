/**
 * Orchestral, Moog ("Switched-On Wagner"), and Cathedral Organ Web Audio synthesis.
 * Zero external audio dependencies — pure Web Audio API with Full & Eco (mobile) quality tiers.
 *
 * The Moog palette is modeled directly on the Minimoog/Memorymoog signal flow
 * from grahamsw/Synth (src/audio/MoogSynth.js):
 *   3 Detuned Oscillators (16'/8'/4') -> Pre-Filter Analog Drive -> 24dB/oct Ladder Filter -> VCA
 */

export const INSTRUMENTS = ['brass', 'strings', 'woodwinds', 'harp'];

export const PALETTES = ['bayreuth', 'moog', 'organ'];

export const INSTRUMENT_LABELS = {
  brass: 'Horns & Brass',
  strings: 'Strings',
  woodwinds: 'Woodwinds',
  harp: 'Harp & Celesta',
};

export const PALETTE_INSTRUMENT_LABELS = {
  bayreuth: INSTRUMENT_LABELS,
  moog: {
    brass: 'Moog Brass',
    strings: 'Moog Pad',
    woodwinds: 'Carlos Lead',
    harp: 'Moog Clav',
  },
  organ: {
    brass: 'Principal 16′',
    strings: 'Cathedral Choir',
    woodwinds: 'Flute Stop 4′',
    harp: 'Tubular Bells',
  },
};

export function getInstrumentLabel(instrument, palette = 'bayreuth') {
  return PALETTE_INSTRUMENT_LABELS[palette]?.[instrument] || INSTRUMENT_LABELS[instrument] || instrument;
}

export function midiToFreq(midi) {
  return 440 * Math.pow(2, (midi - 69) / 12);
}

// Cached soft-clipping tanh curves for pre-filter analog Moog drive
const saturationCurveCache = new Map();

function getSaturationCurve(drive = 0.25) {
  const key = Math.round(drive * 20);
  if (saturationCurveCache.has(key)) return saturationCurveCache.get(key);
  const samples = 512;
  const curve = new Float32Array(samples);
  const k = 1 + drive * 14;
  for (let i = 0; i < samples; i++) {
    const x = (i * 2) / samples - 1;
    curve[i] = Math.tanh(x * k) / Math.tanh(k);
  }
  saturationCurveCache.set(key, curve);
  return curve;
}

/**
 * Generates a warm, stereo concert-hall impulse response buffer
 * modeled after Bayreuth's covered orchestra pit (rich lows, smooth high roll-off).
 */
export function createHallReverb(ctx, duration = 3.4, decay = 2.6) {
  const sampleRate = ctx.sampleRate;
  const length = Math.floor(sampleRate * duration);
  const impulse = ctx.createBuffer(2, length, sampleRate);

  for (let ch = 0; ch < 2; ch++) {
    const data = impulse.getChannelData(ch);
    let lp = 0;
    const lpCoeff = 0.28;
    for (let i = 0; i < length; i++) {
      const t = i / length;
      const early = i < sampleRate * 0.04 ? i / (sampleRate * 0.04) : 1.0;
      const env = early * Math.pow(1 - t, decay);
      const white = Math.random() * 2 - 1;
      lp = lp + lpCoeff * (white - lp);
      data[i] = lp * env * 0.65;
    }
  }

  const convolver = ctx.createConvolver();
  convolver.buffer = impulse;
  return convolver;
}

/**
 * Creates a sustained, breathing contrabass & low-horn tonic/fifth pedal
 * inspired by the 136-bar E-flat opening of Das Rheingold.
 */
export function createRhinePedal(ctx, destination) {
  const outGain = ctx.createGain();
  outGain.gain.value = 0.0001;

  const filter = ctx.createBiquadFilter();
  filter.type = 'lowpass';
  filter.frequency.value = 210;
  filter.Q.value = 0.9;

  const oscRoot = ctx.createOscillator();
  const oscFifth = ctx.createOscillator();
  const oscSub = ctx.createOscillator();

  oscRoot.type = 'sawtooth';
  oscFifth.type = 'triangle';
  oscSub.type = 'sine';

  const gRoot = ctx.createGain();
  const gFifth = ctx.createGain();
  const gSub = ctx.createGain();
  gRoot.gain.value = 0.34;
  gFifth.gain.value = 0.22;
  gSub.gain.value = 0.44;

  const lfo = ctx.createOscillator();
  const lfoGain = ctx.createGain();
  lfo.frequency.value = 0.075;
  lfoGain.gain.value = 55;
  lfo.connect(lfoGain);
  lfoGain.connect(filter.frequency);

  oscRoot.connect(gRoot).connect(filter);
  oscFifth.connect(gFifth).connect(filter);
  oscSub.connect(gSub).connect(filter);
  filter.connect(outGain).connect(destination);

  let started = false;
  let enabled = true;
  let currentPitchClass = 3;

  function setPitchClass(pitchClass, now) {
    currentPitchClass = ((pitchClass % 12) + 12) % 12;
    const rootMidi = 36 + currentPitchClass;
    const fifthMidi = rootMidi + 7;
    const subMidi = rootMidi - 12;
    const t = now ?? ctx.currentTime;
    const glide = 1.8;
    oscRoot.frequency.setTargetAtTime(midiToFreq(rootMidi), t, glide);
    oscFifth.frequency.setTargetAtTime(midiToFreq(fifthMidi), t, glide);
    oscSub.frequency.setTargetAtTime(midiToFreq(subMidi), t, glide);
  }

  function start(pitchClass) {
    if (!started) {
      started = true;
      const now = ctx.currentTime;
      const rootMidi = 36 + ((pitchClass % 12) + 12) % 12;
      oscRoot.frequency.setValueAtTime(midiToFreq(rootMidi), now);
      oscFifth.frequency.setValueAtTime(midiToFreq(rootMidi + 7), now);
      oscSub.frequency.setValueAtTime(midiToFreq(rootMidi - 12), now);
      oscRoot.start(now);
      oscFifth.start(now);
      oscSub.start(now);
      lfo.start(now);
    }
    setPitchClass(pitchClass, ctx.currentTime);
    setLevel(enabled ? 0.14 : 0.0001);
  }

  function setLevel(target, tc = 1.2) {
    const now = ctx.currentTime;
    outGain.gain.setTargetAtTime(Math.max(0.0001, target), now, tc);
  }

  function setEnabled(isOn, isPlaying) {
    enabled = isOn;
    if (started) {
      setLevel(enabled && isPlaying ? 0.14 : 0.0001, 0.8);
    }
  }

  function stop() {
    if (started) {
      setLevel(0.0001, 0.4);
    }
  }

  return {
    start,
    stop,
    setPitchClass,
    setEnabled,
    get pitchClass() {
      return currentPitchClass;
    },
  };
}

/**
 * Thins dense chords to at most 3 notes (bass + middle + top melody) in Eco mode
 * to keep mobile CPU load smooth without losing harmonic identity.
 */
function thinChordForQuality(midiNotes, quality) {
  if (quality !== 'eco' || midiNotes.length <= 3) return midiNotes;
  const sorted = [...midiNotes].sort((a, b) => a - b);
  return [sorted[0], sorted[Math.floor(sorted.length / 2)], sorted[sorted.length - 1]];
}

/**
 * Triggers a single note or chord at an exact Web Audio timestamp
 * using the active Sound Palette ('bayreuth' | 'moog' | 'organ') and Quality ('full' | 'eco').
 */
export function playOrchestralNote(ctx, destination, {
  instrument = 'strings',
  palette = 'bayreuth',
  quality = 'full',
  midiNotes = [60],
  startTime,
  duration = 0.5,
  velocity = 0.65,
  brightness = 0.5,
}) {
  const safeDur = Math.max(0.08, Math.min(duration, 10.0));
  const voicedNotes = thinChordForQuality(midiNotes, quality);
  const chordScale = 1 / Math.sqrt(Math.max(1, voicedNotes.length));
  const amp = Math.min(0.42, velocity * chordScale * 0.34);

  for (const midi of voicedNotes) {
    const freq = midiToFreq(midi);
    if (palette === 'moog') {
      triggerMoogVoice(ctx, destination, instrument, freq, startTime, safeDur, amp, brightness, quality);
    } else if (palette === 'organ') {
      triggerOrganVoice(ctx, destination, instrument, freq, startTime, safeDur, amp, brightness, quality);
    } else {
      switch (instrument) {
        case 'brass':
          triggerBrass(ctx, destination, freq, startTime, safeDur, amp, brightness, quality);
          break;
        case 'woodwinds':
          triggerWoodwind(ctx, destination, freq, startTime, safeDur, amp, brightness, quality);
          break;
        case 'harp':
          triggerHarp(ctx, destination, freq, startTime, safeDur, amp, brightness, quality);
          break;
        case 'strings':
        default:
          triggerStrings(ctx, destination, freq, startTime, safeDur, amp, brightness, quality);
          break;
      }
    }
  }
}

/* ==================== BAYREUTH PIT (ORCHESTRAL) ==================== */

function triggerBrass(ctx, dest, freq, start, dur, amp, brightness, quality) {
  const osc1 = ctx.createOscillator();
  osc1.type = 'sawtooth';
  osc1.frequency.setValueAtTime(freq, start);

  const filter = ctx.createBiquadFilter();
  filter.type = 'lowpass';
  filter.Q.value = 1.6;
  const peakCutoff = Math.min(3400, freq * (2.8 + brightness * 2.4));
  const sustainCutoff = Math.min(2200, freq * (1.8 + brightness * 1.4));
  filter.frequency.setValueAtTime(Math.max(220, freq * 1.1), start);
  filter.frequency.exponentialRampToValueAtTime(Math.max(300, peakCutoff), start + Math.min(0.14, dur * 0.35));
  filter.frequency.exponentialRampToValueAtTime(Math.max(260, sustainCutoff), start + Math.min(0.45, dur * 0.85));

  const env = ctx.createGain();
  const attack = Math.min(0.09, dur * 0.25);
  const release = Math.min(0.38, Math.max(0.16, dur * 0.35));
  env.gain.setValueAtTime(0.0001, start);
  env.gain.linearRampToValueAtTime(amp * 1.15, start + attack);
  env.gain.exponentialRampToValueAtTime(Math.max(0.001, amp * 0.85), start + Math.max(attack + 0.05, dur));
  env.gain.exponentialRampToValueAtTime(0.0001, start + dur + release);

  const stopAt = start + dur + release + 0.04;
  osc1.connect(filter);
  osc1.start(start);
  osc1.stop(stopAt);

  if (quality !== 'eco') {
    const osc2 = ctx.createOscillator();
    osc2.type = 'triangle';
    osc2.frequency.setValueAtTime(freq * 1.0018, start);
    const mix2 = ctx.createGain();
    mix2.gain.value = 0.55;
    osc2.connect(mix2).connect(filter);
    osc2.start(start);
    osc2.stop(stopAt);
  }

  filter.connect(env).connect(dest);
}

function triggerStrings(ctx, dest, freq, start, dur, amp, brightness, quality) {
  const detunes = quality === 'eco' ? [0] : [-5.5, 0, 5.5];
  const filter = ctx.createBiquadFilter();
  filter.type = 'lowpass';
  filter.frequency.setValueAtTime(Math.min(4200, freq * (3.2 + brightness * 2.2)), start);
  filter.Q.value = 0.6;

  const env = ctx.createGain();
  const attack = Math.min(0.22, Math.max(0.05, dur * 0.32));
  const release = Math.min(0.65, Math.max(0.22, dur * 0.45));
  env.gain.setValueAtTime(0.0001, start);
  env.gain.linearRampToValueAtTime(amp * 0.9, start + attack);
  env.gain.setValueAtTime(amp * 0.82, start + Math.max(attack, dur * 0.92));
  env.gain.exponentialRampToValueAtTime(0.0001, start + dur + release);

  let vib = null;
  let vibGain = null;
  if (quality !== 'eco' && dur > 0.35) {
    vib = ctx.createOscillator();
    vibGain = ctx.createGain();
    vib.frequency.value = 5.1;
    vibGain.gain.setValueAtTime(0.0, start);
    vibGain.gain.linearRampToValueAtTime(freq * 0.0045, start + Math.min(0.35, dur * 0.5));
    vib.connect(vibGain);
  }

  const stopAt = start + dur + release + 0.05;
  for (let i = 0; i < detunes.length; i++) {
    const osc = ctx.createOscillator();
    osc.type = detunes.length === 1 ? 'sawtooth' : i === 1 ? 'triangle' : 'sawtooth';
    osc.frequency.setValueAtTime(freq, start);
    osc.detune.setValueAtTime(detunes[i], start);
    if (vibGain) vibGain.connect(osc.frequency);
    const g = ctx.createGain();
    g.gain.value = detunes.length === 1 ? 0.72 : i === 1 ? 0.45 : 0.28;
    osc.connect(g).connect(filter);
    osc.start(start);
    osc.stop(stopAt);
  }

  if (vib) {
    vib.start(start);
    vib.stop(stopAt);
  }

  filter.connect(env).connect(dest);
}

function triggerWoodwind(ctx, dest, freq, start, dur, amp, brightness, quality) {
  const osc1 = ctx.createOscillator();
  osc1.type = 'sine';
  osc1.frequency.setValueAtTime(freq, start);

  const filter = ctx.createBiquadFilter();
  filter.type = 'lowpass';
  filter.frequency.setValueAtTime(Math.min(4800, freq * 4.0), start);

  const env = ctx.createGain();
  const attack = Math.min(0.08, dur * 0.22);
  const release = Math.min(0.32, Math.max(0.12, dur * 0.3));
  env.gain.setValueAtTime(0.0001, start);
  env.gain.linearRampToValueAtTime(amp * 1.05, start + attack);
  env.gain.exponentialRampToValueAtTime(Math.max(0.001, amp * 0.8), start + Math.max(attack + 0.03, dur));
  env.gain.exponentialRampToValueAtTime(0.0001, start + dur + release);

  const stopAt = start + dur + release + 0.04;
  osc1.connect(filter);
  osc1.start(start);
  osc1.stop(stopAt);

  if (quality !== 'eco') {
    const osc2 = ctx.createOscillator();
    osc2.type = 'triangle';
    osc2.frequency.setValueAtTime(freq * 2, start);
    const g2 = ctx.createGain();
    g2.gain.value = 0.14 + brightness * 0.14;
    osc2.connect(g2).connect(filter);
    osc2.start(start);
    osc2.stop(stopAt);

    const vib = ctx.createOscillator();
    const vibGain = ctx.createGain();
    vib.frequency.value = 5.6;
    vibGain.gain.setValueAtTime(0, start);
    vibGain.gain.linearRampToValueAtTime(freq * 0.0055, start + Math.min(0.25, dur * 0.45));
    vib.connect(vibGain);
    vibGain.connect(osc1.frequency);
    vib.start(start);
    vib.stop(stopAt);
  }

  filter.connect(env).connect(dest);
}

function triggerHarp(ctx, dest, freq, start, dur, amp, brightness, quality) {
  const osc1 = ctx.createOscillator();
  osc1.type = 'triangle';
  osc1.frequency.setValueAtTime(freq, start);

  const ringTime = Math.min(3.2, Math.max(0.7, dur * 1.8));
  const env1 = ctx.createGain();
  env1.gain.setValueAtTime(0.0001, start);
  env1.gain.linearRampToValueAtTime(amp * 1.15, start + 0.012);
  env1.gain.exponentialRampToValueAtTime(0.0001, start + ringTime);

  const stopAt = start + ringTime + 0.05;
  osc1.connect(env1).connect(dest);
  osc1.start(start);
  osc1.stop(stopAt);

  if (quality !== 'eco') {
    const osc2 = ctx.createOscillator();
    const osc3 = ctx.createOscillator();
    osc2.type = 'sine';
    osc3.type = 'sine';
    osc2.frequency.setValueAtTime(freq * 2, start);
    osc3.frequency.setValueAtTime(freq * 3, start);

    const env2 = ctx.createGain();
    env2.gain.setValueAtTime(0.0001, start);
    env2.gain.linearRampToValueAtTime(amp * (0.35 + brightness * 0.2), start + 0.008);
    env2.gain.exponentialRampToValueAtTime(0.0001, start + ringTime * 0.48);

    const env3 = ctx.createGain();
    env3.gain.setValueAtTime(0.0001, start);
    env3.gain.linearRampToValueAtTime(amp * 0.14, start + 0.006);
    env3.gain.exponentialRampToValueAtTime(0.0001, start + ringTime * 0.22);

    osc2.connect(env2).connect(dest);
    osc3.connect(env3).connect(dest);
    osc2.start(start);
    osc3.start(start);
    osc2.stop(stopAt);
    osc3.stop(stopAt);
  }
}

/* ==================== SWITCHED-ON WAGNER (MOOG) ==================== */

// Adapted directly from grahamsw/Synth/src/audio/MoogSynth.js presets
const MOOG_VOICE_PATCHES = {
  brass: {
    // Poly Brass
    oscs: [
      { type: 'sawtooth', oct: 0, detune: 0, level: 0.42 },
      { type: 'sawtooth', oct: 0, detune: 14, level: 0.40 },
      { type: 'sawtooth', oct: -1, detune: -10, level: 0.24 },
    ],
    drive: 0.22,
    cutoff: 420,
    resonance: 2.6,
    contourOctaves: 3.0,
    filterAttack: 0.10,
    filterDecay: 0.55,
    filterSustain: 0.52,
    ampAttack: 0.07,
    ampRelease: 0.42,
  },
  strings: {
    // Warm Pad
    oscs: [
      { type: 'sawtooth', oct: 0, detune: 0, level: 0.38 },
      { type: 'triangle', oct: 0, detune: 16, level: 0.36 },
      { type: 'sawtooth', oct: -1, detune: -14, level: 0.22 },
    ],
    drive: 0.15,
    cutoff: 500,
    resonance: 2.1,
    contourOctaves: 2.2,
    filterAttack: 0.32,
    filterDecay: 0.85,
    filterSustain: 0.58,
    ampAttack: 0.26,
    ampRelease: 0.90,
  },
  woodwinds: {
    // Carlos Lead (adapted from Funky Lead)
    oscs: [
      { type: 'sawtooth', oct: 0, detune: 0, level: 0.44 },
      { type: 'square', oct: 0, detune: 12, level: 0.32 },
      { type: 'triangle', oct: 1, detune: -8, level: 0.16 },
    ],
    drive: 0.35,
    cutoff: 640,
    resonance: 5.8,
    contourOctaves: 3.3,
    filterAttack: 0.012,
    filterDecay: 0.22,
    filterSustain: 0.22,
    ampAttack: 0.012,
    ampRelease: 0.20,
  },
  harp: {
    // Plucked Wendy Carlos Clav / Harpsichord
    oscs: [
      { type: 'square', oct: 0, detune: 0, level: 0.45 },
      { type: 'sawtooth', oct: 1, detune: 7, level: 0.26 },
    ],
    drive: 0.26,
    cutoff: 520,
    resonance: 4.8,
    contourOctaves: 3.6,
    filterAttack: 0.006,
    filterDecay: 0.24,
    filterSustain: 0.08,
    ampAttack: 0.006,
    ampRelease: 0.45,
  },
};

function triggerMoogVoice(ctx, dest, instrument, freq, start, dur, amp, brightness, quality) {
  const patch = MOOG_VOICE_PATCHES[instrument] || MOOG_VOICE_PATCHES.strings;
  const activeOscs = quality === 'eco' ? patch.oscs.slice(0, 1) : patch.oscs;

  // Mixer sum -> optional analog soft-clip WaveShaper -> 24dB/oct Ladder Filter -> VCA
  const mixer = ctx.createGain();
  mixer.gain.value = 1.0;

  let preFilterNode = mixer;
  if (quality !== 'eco' && typeof ctx.createWaveShaper === 'function') {
    const shaper = ctx.createWaveShaper();
    shaper.curve = getSaturationCurve(patch.drive);
    shaper.oversample = 'none';
    mixer.connect(shaper);
    preFilterNode = shaper;
  }

  // Ladder filter cutoff with brightness scaling and octave contour envelope
  const baseCutoff = Math.max(80, Math.min(8000, patch.cutoff * (0.75 + brightness * 0.65)));
  const peakCutoff = Math.min(12000, baseCutoff * Math.pow(2, patch.contourOctaves));
  const sustainCutoff = Math.max(baseCutoff, baseCutoff + (peakCutoff - baseCutoff) * patch.filterSustain);
  const fAttack = Math.min(patch.filterAttack, dur * 0.4);
  const fDecay = Math.min(patch.filterDecay, Math.max(0.08, dur * 0.75));

  const filter1 = ctx.createBiquadFilter();
  filter1.type = 'lowpass';
  filter1.Q.value = quality === 'eco' ? Math.min(8, patch.resonance * 1.15) : Math.min(9, patch.resonance * 0.72);
  filter1.frequency.setValueAtTime(baseCutoff, start);
  filter1.frequency.exponentialRampToValueAtTime(Math.max(baseCutoff + 20, peakCutoff), start + Math.max(0.005, fAttack));
  filter1.frequency.exponentialRampToValueAtTime(Math.max(80, sustainCutoff), start + Math.max(0.02, fAttack + fDecay));

  let postFilterNode = filter1;
  preFilterNode.connect(filter1);

  // Second cascaded 12dB stage = authentic 24dB/oct Moog ladder rolloff in Full mode
  if (quality !== 'eco') {
    const filter2 = ctx.createBiquadFilter();
    filter2.type = 'lowpass';
    filter2.Q.value = Math.min(7, patch.resonance * 0.55);
    filter2.frequency.setValueAtTime(baseCutoff, start);
    filter2.frequency.exponentialRampToValueAtTime(Math.max(baseCutoff + 20, peakCutoff), start + Math.max(0.005, fAttack));
    filter2.frequency.exponentialRampToValueAtTime(Math.max(80, sustainCutoff), start + Math.max(0.02, fAttack + fDecay));
    filter1.connect(filter2);
    postFilterNode = filter2;
  }

  const env = ctx.createGain();
  const attack = Math.min(patch.ampAttack, dur * 0.35);
  const release = Math.min(patch.ampRelease, Math.max(0.14, dur * 0.5));
  env.gain.setValueAtTime(0.0001, start);
  env.gain.linearRampToValueAtTime(amp * 1.05, start + Math.max(0.005, attack));
  env.gain.exponentialRampToValueAtTime(Math.max(0.001, amp * 0.78), start + Math.max(attack + 0.04, dur));
  env.gain.exponentialRampToValueAtTime(0.0001, start + dur + release);

  postFilterNode.connect(env).connect(dest);

  const stopAt = start + dur + release + 0.05;
  for (const cfg of activeOscs) {
    const osc = ctx.createOscillator();
    osc.type = cfg.type;
    const oscFreq = freq * Math.pow(2, cfg.oct);
    osc.frequency.setValueAtTime(Math.max(28, Math.min(10000, oscFreq)), start);
    if (cfg.detune) osc.detune.setValueAtTime(cfg.detune, start);

    const g = ctx.createGain();
    g.gain.value = activeOscs.length === 1 ? 0.78 : cfg.level;
    osc.connect(g).connect(mixer);
    osc.start(start);
    osc.stop(stopAt);
  }
}

/* ==================== CATHEDRAL ORGAN & BELLS ==================== */

function triggerOrganVoice(ctx, dest, instrument, freq, start, dur, amp, brightness, quality) {
  if (instrument === 'harp') {
    // Shimmering cathedral tubular bells / celesta
    const ratios = quality === 'eco' ? [1, 2] : [1, 2, 2.756];
    const gains = [1.0, 0.38, 0.22];
    const ringTime = Math.min(3.6, Math.max(0.9, dur * 2.1));
    const stopAt = start + ringTime + 0.05;

    for (let i = 0; i < ratios.length; i++) {
      const osc = ctx.createOscillator();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(Math.min(12000, freq * ratios[i]), start);
      const env = ctx.createGain();
      env.gain.setValueAtTime(0.0001, start);
      env.gain.linearRampToValueAtTime(amp * gains[i], start + 0.008);
      env.gain.exponentialRampToValueAtTime(0.0001, start + ringTime / (i + 1));
      osc.connect(env).connect(dest);
      osc.start(start);
      osc.stop(stopAt);
    }
    return;
  }

  // Pipe organ drawbar harmonics (16', 8', 4', 2 2/3')
  const stopMap = {
    brass: [
      { mult: 0.5, gain: 0.42 },
      { mult: 1.0, gain: 0.50 },
      { mult: 2.0, gain: 0.30 },
      { mult: 3.0, gain: 0.16 },
    ],
    strings: [
      { mult: 1.0, gain: 0.52 },
      { mult: 2.0, gain: 0.26 },
      { mult: 3.0, gain: 0.12 },
    ],
    woodwinds: [
      { mult: 1.0, gain: 0.48 },
      { mult: 2.0, gain: 0.36 },
      { mult: 4.0, gain: 0.14 },
    ],
  };

  const partials = stopMap[instrument] || stopMap.strings;
  const activePartials = quality === 'eco' ? partials.slice(0, 2) : partials;

  const filter = ctx.createBiquadFilter();
  filter.type = 'lowpass';
  filter.frequency.setValueAtTime(Math.min(5200, freq * (4.0 + brightness * 2.5)), start);

  const env = ctx.createGain();
  const attack = 0.035;
  const release = Math.min(0.45, Math.max(0.18, dur * 0.35));
  env.gain.setValueAtTime(0.0001, start);
  env.gain.linearRampToValueAtTime(amp * 0.95, start + attack);
  env.gain.setValueAtTime(amp * 0.90, start + Math.max(attack, dur * 0.95));
  env.gain.exponentialRampToValueAtTime(0.0001, start + dur + release);

  filter.connect(env).connect(dest);
  const stopAt = start + dur + release + 0.05;

  for (const p of activePartials) {
    const osc = ctx.createOscillator();
    osc.type = p.mult === 1.0 ? 'triangle' : 'sine';
    osc.frequency.setValueAtTime(Math.max(32, Math.min(10000, freq * p.mult)), start);
    const g = ctx.createGain();
    g.gain.value = p.gain;
    osc.connect(g).connect(filter);
    osc.start(start);
    osc.stop(stopAt);
  }
}

/* ==================== ORCHESTRAL BRIDGE SWELL ==================== */

/**
 * Plays a soft, hair-pin orchestral bridge chord spanning the musical breath
 * between an outgoing motif and an incoming motif.
 */
export function playBridgeSwell(ctx, destination, {
  midiNotes = [48, 55, 60],
  quality = 'full',
  startTime,
  duration = 2.2,
  velocity = 0.5,
}) {
  if (!midiNotes || midiNotes.length === 0) return;
  const voiced = thinChordForQuality(midiNotes, quality);
  const safeDur = Math.max(0.6, Math.min(duration, 5.0));
  const chordScale = 1 / Math.sqrt(voiced.length);
  const peakAmp = Math.min(0.22, velocity * chordScale * 0.22);

  const filter = ctx.createBiquadFilter();
  filter.type = 'lowpass';
  filter.frequency.setValueAtTime(340, startTime);
  filter.frequency.exponentialRampToValueAtTime(980, startTime + safeDur * 0.45);
  filter.frequency.exponentialRampToValueAtTime(380, startTime + safeDur);
  filter.Q.value = 0.7;

  const env = ctx.createGain();
  env.gain.setValueAtTime(0.0001, startTime);
  env.gain.linearRampToValueAtTime(peakAmp, startTime + safeDur * 0.42);
  env.gain.exponentialRampToValueAtTime(0.0001, startTime + safeDur + 0.4);

  filter.connect(env).connect(destination);

  const stopAt = startTime + safeDur + 0.46;
  for (const midi of voiced) {
    const freq = midiToFreq(midi);
    const oscA = ctx.createOscillator();
    oscA.type = 'triangle';
    oscA.frequency.setValueAtTime(freq, startTime);
    oscA.connect(filter);
    oscA.start(startTime);
    oscA.stop(stopAt);

    if (quality !== 'eco') {
      const oscB = ctx.createOscillator();
      oscB.type = 'sawtooth';
      oscB.frequency.setValueAtTime(freq, startTime);
      oscB.detune.setValueAtTime(4.5, startTime);
      const gB = ctx.createGain();
      gB.gain.value = 0.35;
      oscB.connect(gB).connect(filter);
      oscB.start(startTime);
      oscB.stop(stopAt);
    }
  }
}
