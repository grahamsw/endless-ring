/**
 * Orchestral Web Audio synthesis & Bayreuth Festspielhaus hall acoustics.
 * Zero external audio dependencies — pure, warm, polyphonic Web Audio API.
 */

export const INSTRUMENTS = ['brass', 'strings', 'woodwinds', 'harp'];

export const INSTRUMENT_LABELS = {
  brass: 'Horns & Brass',
  strings: 'Strings',
  woodwinds: 'Woodwinds',
  harp: 'Harp & Celesta',
};

export function midiToFreq(midi) {
  return 440 * Math.pow(2, (midi - 69) / 12);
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
    const lpCoeff = 0.28; // gentle low-pass smoothing for warm hall air
    for (let i = 0; i < length; i++) {
      const t = i / length;
      // Slight pre-delay & early reflection swell
      const early = i < sampleRate * 0.04 ? (i / (sampleRate * 0.04)) : 1.0;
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

  // Root (octave 2), Fifth (octave 2), and warm Sub-root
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

  // Slow breathing LFO on the filter cutoff
  const lfo = ctx.createOscillator();
  const lfoGain = ctx.createGain();
  lfo.frequency.value = 0.075; // ~13s breath cycle
  lfoGain.gain.value = 55;
  lfo.connect(lfoGain);
  lfoGain.connect(filter.frequency);

  oscRoot.connect(gRoot).connect(filter);
  oscFifth.connect(gFifth).connect(filter);
  oscSub.connect(gSub).connect(filter);
  filter.connect(outGain).connect(destination);

  let started = false;
  let enabled = true;
  let currentPitchClass = 3; // E-flat

  function setPitchClass(pitchClass, now) {
    currentPitchClass = ((pitchClass % 12) + 12) % 12;
    // Place root between MIDI 36 (C2) and 47 (B2)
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
 * Triggers a single orchestral note or chord at an exact Web Audio timestamp.
 */
export function playOrchestralNote(ctx, destination, {
  instrument = 'strings',
  midiNotes = [60],
  startTime,
  duration = 0.5,
  velocity = 0.65,
  brightness = 0.5,
}) {
  const safeDur = Math.max(0.08, Math.min(duration, 10.0));
  const chordScale = 1 / Math.sqrt(Math.max(1, midiNotes.length));
  const amp = Math.min(0.42, velocity * chordScale * 0.34);

  for (const midi of midiNotes) {
    const freq = midiToFreq(midi);
    switch (instrument) {
      case 'brass':
        triggerBrass(ctx, destination, freq, startTime, safeDur, amp, brightness);
        break;
      case 'woodwinds':
        triggerWoodwind(ctx, destination, freq, startTime, safeDur, amp, brightness);
        break;
      case 'harp':
        triggerHarp(ctx, destination, freq, startTime, safeDur, amp, brightness);
        break;
      case 'strings':
      default:
        triggerStrings(ctx, destination, freq, startTime, safeDur, amp, brightness);
        break;
    }
  }
}

function triggerBrass(ctx, dest, freq, start, dur, amp, brightness) {
  const osc1 = ctx.createOscillator();
  const osc2 = ctx.createOscillator();
  osc1.type = 'sawtooth';
  osc2.type = 'triangle';
  osc1.frequency.setValueAtTime(freq, start);
  osc2.frequency.setValueAtTime(freq * 1.0018, start);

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

  const mix2 = ctx.createGain();
  mix2.gain.value = 0.55;

  osc1.connect(filter);
  osc2.connect(mix2).connect(filter);
  filter.connect(env).connect(dest);

  const stopAt = start + dur + release + 0.04;
  osc1.start(start);
  osc2.start(start);
  osc1.stop(stopAt);
  osc2.stop(stopAt);
}

function triggerStrings(ctx, dest, freq, start, dur, amp, brightness) {
  const detunes = [-5.5, 0, 5.5];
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

  // Subtle vibrato on longer bowed notes
  let vib = null;
  let vibGain = null;
  if (dur > 0.35) {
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
    osc.type = i === 1 ? 'triangle' : 'sawtooth';
    osc.frequency.setValueAtTime(freq, start);
    osc.detune.setValueAtTime(detunes[i], start);
    if (vibGain) {
      vibGain.connect(osc.frequency);
    }
    const g = ctx.createGain();
    g.gain.value = i === 1 ? 0.45 : 0.28;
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

function triggerWoodwind(ctx, dest, freq, start, dur, amp, brightness) {
  const osc1 = ctx.createOscillator();
  const osc2 = ctx.createOscillator();
  osc1.type = 'sine';
  osc2.type = 'triangle';
  osc1.frequency.setValueAtTime(freq, start);
  osc2.frequency.setValueAtTime(freq * 2, start); // airy 2nd harmonic

  const g2 = ctx.createGain();
  g2.gain.value = 0.14 + brightness * 0.14;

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

  // Expressive woodwind vibrato
  const vib = ctx.createOscillator();
  const vibGain = ctx.createGain();
  vib.frequency.value = 5.6;
  vibGain.gain.setValueAtTime(0, start);
  vibGain.gain.linearRampToValueAtTime(freq * 0.0055, start + Math.min(0.25, dur * 0.45));
  vib.connect(vibGain);
  vibGain.connect(osc1.frequency);

  osc1.connect(filter);
  osc2.connect(g2).connect(filter);
  filter.connect(env).connect(dest);

  const stopAt = start + dur + release + 0.04;
  osc1.start(start);
  osc2.start(start);
  vib.start(start);
  osc1.stop(stopAt);
  osc2.stop(stopAt);
  vib.stop(stopAt);
}

function triggerHarp(ctx, dest, freq, start, dur, amp, brightness) {
  const osc1 = ctx.createOscillator();
  const osc2 = ctx.createOscillator();
  const osc3 = ctx.createOscillator();
  osc1.type = 'triangle';
  osc2.type = 'sine';
  osc3.type = 'sine';
  osc1.frequency.setValueAtTime(freq, start);
  osc2.frequency.setValueAtTime(freq * 2, start);
  osc3.frequency.setValueAtTime(freq * 3, start);

  const ringTime = Math.min(3.2, Math.max(0.7, dur * 1.8));
  const env1 = ctx.createGain();
  env1.gain.setValueAtTime(0.0001, start);
  env1.gain.linearRampToValueAtTime(amp * 1.15, start + 0.012);
  env1.gain.exponentialRampToValueAtTime(0.0001, start + ringTime);

  const env2 = ctx.createGain();
  env2.gain.setValueAtTime(0.0001, start);
  env2.gain.linearRampToValueAtTime(amp * (0.35 + brightness * 0.2), start + 0.008);
  env2.gain.exponentialRampToValueAtTime(0.0001, start + ringTime * 0.48);

  const env3 = ctx.createGain();
  env3.gain.setValueAtTime(0.0001, start);
  env3.gain.linearRampToValueAtTime(amp * 0.14, start + 0.006);
  env3.gain.exponentialRampToValueAtTime(0.0001, start + ringTime * 0.22);

  osc1.connect(env1).connect(dest);
  osc2.connect(env2).connect(dest);
  osc3.connect(env3).connect(dest);

  const stopAt = start + ringTime + 0.05;
  osc1.start(start);
  osc2.start(start);
  osc3.start(start);
  osc1.stop(stopAt);
  osc2.stop(stopAt);
  osc3.stop(stopAt);
}

/**
 * Plays a soft, hair-pin orchestral bridge chord (muted low strings + warm horn pad)
 * spanning the musical breath between an outgoing motif and an incoming motif.
 */
export function playBridgeSwell(ctx, destination, {
  midiNotes = [48, 55, 60],
  startTime,
  duration = 2.2,
  velocity = 0.5,
}) {
  if (!midiNotes || midiNotes.length === 0) return;
  const safeDur = Math.max(0.6, Math.min(duration, 5.0));
  const chordScale = 1 / Math.sqrt(midiNotes.length);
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
  for (const midi of midiNotes) {
    const freq = midiToFreq(midi);
    const oscA = ctx.createOscillator();
    const oscB = ctx.createOscillator();
    oscA.type = 'triangle';
    oscB.type = 'sawtooth';
    oscA.frequency.setValueAtTime(freq, startTime);
    oscB.frequency.setValueAtTime(freq, startTime);
    oscB.detune.setValueAtTime(4.5, startTime);

    const gB = ctx.createGain();
    gB.gain.value = 0.35;

    oscA.connect(filter);
    oscB.connect(gB).connect(filter);
    oscA.start(startTime);
    oscB.start(startTime);
    oscA.stop(stopAt);
    oscB.stop(stopAt);
  }
}

