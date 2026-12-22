/**
 * The Endless Ring — Generative Leitmotif Engine
 *
 * Schedules 1–4 overlapping polyphonic Wagner leitmotifs with:
 * - Precision Web Audio lookahead clock
 * - Smart harmonic transposition & Wagnerian chromatic-mediant key drift
 * - Independent rubato (tempo breathing) & dynamic swells
 * - Smooth per-slot stereo panning and gain crossfading
 * - Interactive summoning, locking, and instrument switching
 */

import {
  INSTRUMENTS,
  createHallReverb,
  createRhinePedal,
  playOrchestralNote,
  playBridgeSwell,
} from './instruments.js';
import {
  computePivotKey,
  buildBridgeChord,
} from './transitions.js';

export const PITCH_NAMES = [
  'C', 'D♭', 'D', 'E♭', 'E', 'F',
  'G♭', 'G', 'A♭', 'A', 'B♭', 'B',
];

const PAN_POSITIONS = [-0.42, 0.42, -0.18, 0.22];

// Lookahead scheduling constants
const SCHEDULER_INTERVAL_MS = 40;
const LOOKAHEAD_SEC = 0.16;

/**
 * Nudges a midground motif by ±12 semitones when its transposed median pitch
 * sits within 5 semitones of an active foreground voice, keeping orchestral
 * registers clear while staying inside a comfortable MIDI range [40..80].
 */
export function computeOctaveSeparation(motif, baseShift, otherMedians = []) {
  if (!otherMedians || otherMedians.length === 0 || !motif?.pitchRange) {
    return baseShift;
  }
  const [minP, maxP] = motif.pitchRange;
  const median = (minP + maxP) / 2 + baseShift;
  const minDist = (val) => Math.min(...otherMedians.map((m) => Math.abs(val - m)));
  const curDist = minDist(median);
  if (curDist > 5) return baseShift;

  const downMedian = median - 12;
  const upMedian = median + 12;
  const downOk = downMedian >= 40;
  const upOk = upMedian <= 80;

  if (downOk && minDist(downMedian) > curDist + 2) {
    return baseShift - 12;
  }
  if (upOk && minDist(upMedian) > curDist + 2) {
    return baseShift + 12;
  }
  return baseShift;
}

export class RingEngine {
  constructor(motives, callbacks = {}, transitions = null) {
    this.motives = motives;
    this.motifById = new Map(motives.map((m) => [m.id, m]));
    this.transitions = transitions;
    this.onStateChange = callbacks.onStateChange || (() => {});
    this.onNoteEvent = callbacks.onNoteEvent || (() => {});
    this.onTransition = callbacks.onTransition || (() => {});

    // Audio graph
    this.ctx = null;
    this.masterGain = null;
    this.dryBus = null;
    this.wetBus = null;
    this.pedal = null;

    // Playback state
    this.isPlaying = false;
    this.schedulerTimer = null;
    this.elapsedSeconds = 0;
    this.lastTickTime = null;

    // Generative parameters (user-controllable)
    this.journeyMode = transitions ? 'markov' : 'free'; // 'markov' | 'rheingold' | 'walkure' | 'siegfried' | 'gotterdammerung' | 'free'
    this.transitionStyle = 'dovetail'; // 'dovetail' (pivot + phrase breath + bridge) | 'crossfade'
    this.mixMode = 'depth';            // 'depth' (Murch 3-layer sparse spotlight) | 'ensemble' (equal voices)
    this.soundPalette = 'bayreuth';    // 'bayreuth' | 'moog' | 'organ'
    this.qualityMode = 'auto';         // 'auto' | 'full' | 'eco'
    this.effectiveQuality = 'full';
    this.autoDowngraded = false;
    this.stallTimestamps = [];
    this.selectedFamilies = new Set(); // empty = all families
    this.selectedMotifIds = new Set(); // empty = no individual motif subset
    this.steeringStrength = 0.75;      // 0 = visual only, 0.5 = gentle bias, 1.0 = strict lock
    this.drama = 0.42;           // 0 = Pastoral Rhine, 0.5 = Heroic, 1 = Twilight/Doom
    this.targetDensity = 2;      // 1..4 simultaneous motif slots
    this.tempoMultiplier = 1.0;  // 0.55..1.45
    this.dwellSeconds = 24;      // 6..90s average stay before switching
    this.dwellVariance = 0.72;   // 0..1 heavy-tailed variation (some motifs linger 3x-4.5x)
    this.modulationMode = 'wagnerian'; // 'wagnerian' | 'fifths' | 'locked' | 'native'
    this.pedalEnabled = true;
    this.masterVolume = 0.78;

    // Evolving musical state
    this.targetPitch = 3; // E♭ — the primordial key of Das Rheingold
    this.baseBpm = 96;
    this.currentBpm = 96;
    this.dynamicLevel = 0.62; // 0.3..1.0
    this.driftPhaseTempo = Math.random() * Math.PI * 2;
    this.driftPhaseDyn = Math.random() * Math.PI * 2;
    this.nextModulationAt = 0;
    this.lastSpotlightEndedAt = -999;
    this.nextSlotId = 1;

    // Active motif slots & recent history
    this.slots = [];
    this.recentMotifIds = [];
    this.packOpeners = null;
  }

  ensureAudio() {
    if (this.ctx) return;
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    this.ctx = new AudioCtx();

    // Master limiter/compressor to prevent clipping during 4-voice Wagnerian swells
    const compressor = this.ctx.createDynamicsCompressor();
    compressor.threshold.value = -14;
    compressor.knee.value = 18;
    compressor.ratio.value = 4;
    compressor.attack.value = 0.015;
    compressor.release.value = 0.25;

    this.masterGain = this.ctx.createGain();
    this.masterGain.gain.value = this.masterVolume;

    this.dryBus = this.ctx.createGain();
    this.dryBus.gain.value = 0.64;

    this.wetBus = this.ctx.createGain();
    this.wetBus.gain.value = 0.52;

    const reverb = createHallReverb(this.ctx, 3.4, 2.5);

    this.dryBus.connect(compressor);
    this.wetBus.connect(reverb).connect(compressor);
    compressor.connect(this.masterGain).connect(this.ctx.destination);

    this.pedal = createRhinePedal(this.ctx, this.wetBus);
  }

  async start() {
    this.ensureAudio();
    if (this.ctx.state === 'suspended') {
      await this.ctx.resume();
    }
    if (this.isPlaying) return;

    this.isPlaying = true;
    this.lastTickTime = performance.now();
    this.nextModulationAt = this.ctx.currentTime + 28 + Math.random() * 18;

    if (this.pedal) {
      this.pedal.start(this.targetPitch);
      this.pedal.setEnabled(this.pedalEnabled, true);
    }

    // Seed initial slots if empty
    if (this.slots.length === 0) {
      const validPins = (this.pendingPins || []).filter((p) => this.motifById.has(p.motifId));
      this.pendingPins = [];
      if (validPins.length > 0) {
        validPins.slice(0, this.targetDensity).forEach((pin, idx) => {
          const motif = this.motifById.get(pin.motifId);
          const slot = this.spawnSlot(motif, {
            delaySec: idx === 0 ? 0.08 : 1.6 * idx,
            fadeInSec: 2.0,
            instrumentOverride: pin.instrument || null,
            forceForeground: idx === 0,
          });
          slot.locked = true;
        });
      } else {
        // Open with Nature or The Rhine if drama is low/medium, or Hunding/Erda if high
        const opener = this.pickNextMotif(null, true);
        this.spawnSlot(opener, { fadeInSec: 2.2 });
        if (this.targetDensity >= 2) {
          const second = this.pickNextMotif(opener, false, 'layer');
          this.spawnSlot(second, {
            delaySec: 2.8,
            fadeInSec: 3.4,
          });
        }
      }
    } else {
      // Restore paused slot gains
      const now = this.ctx.currentTime;
      for (const slot of this.slots) {
        slot.lastScheduledBeat = slot.currentBeat;
        slot.nextBeatTime = now + 0.08;
        if (!slot.fadingOut) {
          slot.gainNode.gain.setTargetAtTime(slot.targetGain, now, 0.5);
        }
      }
    }

    this.schedulerTimer = window.setInterval(() => this.tick(), SCHEDULER_INTERVAL_MS);
    this.emitState();
  }

  pause() {
    if (!this.isPlaying) return;
    this.isPlaying = false;
    if (this.schedulerTimer) {
      clearInterval(this.schedulerTimer);
      this.schedulerTimer = null;
    }
    if (this.ctx) {
      const now = this.ctx.currentTime;
      for (const slot of this.slots) {
        slot.gainNode.gain.setTargetAtTime(0.0001, now, 0.18);
      }
      if (this.pedal) {
        this.pedal.stop();
      }
    }
    this.emitState();
  }

  toggle() {
    if (this.isPlaying) {
      this.pause();
    } else {
      this.start();
    }
  }

  setVolume(v) {
    this.masterVolume = Math.max(0, Math.min(1, v));
    if (this.masterGain && this.ctx) {
      this.masterGain.gain.setTargetAtTime(this.masterVolume, this.ctx.currentTime, 0.06);
    }
  }

  setDrama(d) {
    this.drama = Math.max(0, Math.min(1, d));
    this.emitState();
  }

  setDensity(n) {
    this.targetDensity = Math.max(1, Math.min(4, Math.round(n)));
    if (this.isPlaying) {
      this.reconcileDensity();
    }
    this.emitState();
  }

  setTempoMultiplier(m) {
    this.tempoMultiplier = Math.max(0.55, Math.min(1.45, m));
    this.emitState();
  }

  setDwellSeconds(sec) {
    this.dwellSeconds = Math.max(6, Math.min(120, Number(sec) || 24));
    // Re-roll remaining cycles for unlocked active slots so changes feel responsive
    for (const slot of this.slots) {
      if (!slot.fadingOut && !slot.locked) {
        const nextTotal = this.sampleSlotCycles(slot.motif);
        slot.cyclesTotal = Math.max(slot.cycleCount + 1, nextTotal);
        slot.cyclesRemaining = Math.max(1, slot.cyclesTotal - slot.cycleCount);
      }
    }
    this.emitState();
  }

  setDwellVariance(v) {
    this.dwellVariance = Math.max(0, Math.min(1, Number(v) || 0));
    this.emitState();
  }

  /**
   * Samples how many cycles a motif should linger using a right-skewed
   * log-normal distribution so occasional motifs settle in for a long,
   * hypnotic stretch while others pass through more briefly.
   */
  sampleSlotCycles(motif) {
    const secPerBeatGlobal = 60 / Math.max(40, this.currentBpm);
    const motifTempoRatio = motif.bpm / 120;
    const blendedRatio = 0.55 + 0.45 * Math.min(1.4, Math.max(0.65, motifTempoRatio));
    const cycleSec = Math.max(2.0, motif.totalBeats * (secPerBeatGlobal / blendedRatio));

    let factor = 1.0;
    if (this.dwellVariance > 0.01) {
      // Box-Muller normal sample -> right-skewed log-normal multiplier
      const u1 = Math.max(1e-6, Math.random());
      const u2 = Math.random();
      const z = Math.sqrt(-2.0 * Math.log(u1)) * Math.cos(2.0 * Math.PI * u2);
      const sigma = this.dwellVariance * 0.92;
      factor = Math.exp(z * sigma);
      // Allow occasional very long lingers (up to 4.5x) when variance is high
      factor = Math.max(0.32, Math.min(4.5, factor));
    }

    const targetSec = this.dwellSeconds * factor;
    return Math.max(1, Math.min(24, Math.round(targetSec / cycleSec)));
  }

  sampleCrossfadeSec() {
    const base = 1.8 + Math.min(4.2, this.dwellSeconds / 18);
    const jitter = 1 + (Math.random() - 0.5) * 0.5 * this.dwellVariance;
    return Math.max(1.2, Math.min(7.5, base * jitter));
  }

  getSlotKeyLabel(motif) {
    if (this.modulationMode === 'native') {
      return motif.key;
    }
    return `${PITCH_NAMES[this.targetPitch]} ${motif.key.includes('minor') ? 'minor' : 'major'}`;
  }

  /**
   * Hot-swaps the active motif & transition pack without tearing down the Web Audio graph.
   */
  loadPack(motives, transitions = null, packConfig = {}) {
    if (this.ctx) {
      for (const slot of this.slots) {
        slot.locked = false;
        slot.stopScheduling = true;
        this.fadeOutSlot(slot, 1.4);
      }
    } else {
      this.slots = [];
    }

    this.motives = motives;
    this.motifById = new Map(motives.map((m) => [m.id, m]));
    this.transitions = transitions;
    this.packOpeners = packConfig.openers || null;
    this.recentMotifIds = [];
    this.selectedFamilies.clear();
    this.selectedMotifIds.clear();

    if (Number.isInteger(packConfig.initialPitch)) {
      this.targetPitch = ((packConfig.initialPitch % 12) + 12) % 12;
    }

    const defaults = packConfig.defaults || {};
    if (defaults.palette) this.soundPalette = defaults.palette;
    if (typeof defaults.pedalEnabled === 'boolean') this.pedalEnabled = defaults.pedalEnabled;
    if (defaults.modulationMode) this.modulationMode = defaults.modulationMode;
    if (defaults.transitionStyle) this.transitionStyle = defaults.transitionStyle;
    if (defaults.mixMode) this.mixMode = defaults.mixMode === 'ensemble' ? 'ensemble' : 'depth';
    this.lastSpotlightEndedAt = -999;
    if (defaults.journeyMode) {
      this.journeyMode = defaults.journeyMode;
    } else {
      this.journeyMode = transitions ? 'markov' : 'free';
    }

    if (this.pedal && this.ctx) {
      this.pedal.setPitchClass(this.targetPitch, this.ctx.currentTime);
      this.pedal.setEnabled(this.pedalEnabled, this.isPlaying);
    }

    if (this.isPlaying && this.ctx && this.motives.length > 0) {
      const opener = this.pickNextMotif(null, true);
      this.spawnSlot(opener, { fadeInSec: 1.6 });
      if (this.targetDensity >= 2) {
        const second = this.pickNextMotif(opener, false, 'layer');
        this.spawnSlot(second, { delaySec: 2.0, fadeInSec: 2.4 });
      }
    }

    this.emitState();
  }

  setModulationMode(mode) {
    this.modulationMode = mode;
    for (const slot of this.slots) {
      if (!slot.fadingOut && !slot.stopScheduling) {
        slot.semitoneShift = this.computeTransposition(slot.motif, this.targetPitch);
        slot.keyLabel = this.getSlotKeyLabel(slot.motif);
      }
    }
    this.emitState();
  }

  setPedalEnabled(on) {
    this.pedalEnabled = !!on;
    if (this.pedal) {
      this.pedal.setEnabled(this.pedalEnabled, this.isPlaying);
    }
    this.emitState();
  }

  /**
   * Summons a specific motif immediately into the orchestra.
   */
  async summonMotif(motifId) {
    const motif = this.motifById.get(motifId);
    if (!motif) return;

    if (!this.isPlaying) {
      this.ensureAudio();
      if (this.ctx.state === 'suspended') {
        await this.ctx.resume();
      }
      this.isPlaying = true;
      this.lastTickTime = performance.now();
      this.nextModulationAt = this.ctx.currentTime + 28 + Math.random() * 18;
      if (this.pedal) {
        this.pedal.start(this.targetPitch);
        this.pedal.setEnabled(this.pedalEnabled, true);
      }
      this.schedulerTimer = window.setInterval(() => this.tick(), SCHEDULER_INTERVAL_MS);
    }

    // If motif is already active and not fading out, just boost/refresh its cycles
    const existing = this.slots.find((s) => s.motif.id === motifId && !s.fadingOut);
    if (existing) {
      existing.cyclesRemaining = Math.max(existing.cyclesRemaining, 2);
      this.emitState();
      return;
    }

    const active = this.slots.filter((s) => !s.fadingOut);
    let sourceMotifId = null;
    if (active.length >= this.targetDensity) {
      // Fade out the oldest unlocked slot
      const victim = active.find((s) => !s.locked) || active[0];
      if (victim) {
        sourceMotifId = victim.motif.id;
        this.fadeOutSlot(victim, 2.4);
      }
    } else if (active.length > 0) {
      sourceMotifId = active[active.length - 1].motif.id;
    }

    this.spawnSlot(motif, { fadeInSec: 1.6, forceForeground: true });
    if (sourceMotifId) {
      this.onTransition({ fromId: sourceMotifId, toId: motif.id });
    }
    this.emitState();
  }

  dismissSlot(slotId) {
    const slot = this.slots.find((s) => s.id === slotId && !s.fadingOut);
    if (!slot) return;
    slot.locked = false;
    this.fadeOutSlot(slot, 1.4);
    this.updateMixDepths(1.2);
    this.emitState();
  }

  toggleLockSlot(slotId) {
    const slot = this.slots.find((s) => s.id === slotId);
    if (!slot) return;
    slot.locked = !slot.locked;
    this.emitState();
  }

  cycleSlotInstrument(slotId) {
    const slot = this.slots.find((s) => s.id === slotId);
    if (!slot) return;
    const idx = INSTRUMENTS.indexOf(slot.instrument);
    slot.instrument = INSTRUMENTS[(idx + 1) % INSTRUMENTS.length];
    this.emitState();
  }

  setTransitionStyle(style) {
    this.transitionStyle = style === 'crossfade' ? 'crossfade' : 'dovetail';
    this.emitState();
  }

  setMixMode(mode) {
    this.mixMode = mode === 'ensemble' ? 'ensemble' : 'depth';
    const active = this.slots.filter((s) => !s.fadingOut);
    if (this.mixMode === 'ensemble') {
      for (const s of active) {
        s.depthRole = 'equal';
        s.spotlightCyclesLeft = 0;
      }
    } else {
      let hasFg = false;
      for (const s of active) {
        if (s.depthRole === 'foreground' && !hasFg) {
          hasFg = true;
        } else {
          s.depthRole = 'midground';
          s.spotlightCyclesLeft = 0;
        }
      }
    }
    this.updateMixDepths(1.4);
    this.emitState();
  }

  /**
   * Smoothly updates every active slot's dry/wet depth sends, stereo width,
   * and level according to its Murch depth role (foreground / midground / equal).
   */
  updateMixDepths(rampSec = 1.6) {
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    const tc = Math.max(0.15, rampSec / 3);
    const active = this.slots.filter((s) => !s.fadingOut);
    const hasForeground = this.mixMode === 'depth' && active.some((s) => s.depthRole === 'foreground');
    const baseTarget = 0.85 / Math.sqrt(Math.max(1, this.targetDensity));

    for (const s of active) {
      let dry = 0.85;
      let wet = 0.85;
      let gainMult = 1.0;
      let pan = s.basePan ?? 0;

      if (this.mixMode === 'depth') {
        if (s.depthRole === 'foreground') {
          dry = 1.0;
          wet = 0.52;
          gainMult = 1.18;
          pan = (s.basePan ?? 0) * 0.22; // centered spotlight
        } else {
          dry = 0.56;
          wet = 1.08;
          gainMult = hasForeground ? 0.72 : 0.90;
          pan = Math.max(-0.68, Math.min(0.68, (s.basePan ?? 0) * 1.35)); // wider midground
        }
      }

      s.targetGain = baseTarget * gainMult;
      if (s.drySend) s.drySend.gain.setTargetAtTime(dry, now, tc);
      if (s.wetSend) s.wetSend.gain.setTargetAtTime(wet, now, tc);
      if (s.panner) s.panner.pan.setTargetAtTime(pan, now, tc);
      if (s.gainNode) s.gainNode.gain.setTargetAtTime(s.targetGain, now, tc);
    }
  }

  setSoundPalette(palette) {
    this.soundPalette = ['bayreuth', 'moog', 'organ'].includes(palette) ? palette : 'bayreuth';
    this.emitState();
  }

  setQualityMode(mode) {
    this.qualityMode = ['auto', 'full', 'eco'].includes(mode) ? mode : 'auto';
    this.stallTimestamps = [];
    if (this.qualityMode === 'eco') {
      this.effectiveQuality = 'eco';
      this.autoDowngraded = false;
    } else if (this.qualityMode === 'full') {
      this.effectiveQuality = 'full';
      this.autoDowngraded = false;
    } else {
      // Auto starts in full and steps down automatically if stalls occur
      this.effectiveQuality = 'full';
      this.autoDowngraded = false;
    }
    this.syncQualityAudioSettings();
    this.emitState();
  }

  syncQualityAudioSettings() {
    if (this.wetBus && this.ctx) {
      const targetWet = this.effectiveQuality === 'eco' ? 0.34 : 0.52;
      this.wetBus.gain.setTargetAtTime(targetWet, this.ctx.currentTime, 0.3);
    }
  }

  /**
   * Monitors main-thread / scheduler jitter in Auto mode.
   * If >= 3 stalls (> 105ms between 40ms ticks) happen within 12 seconds,
   * automatically steps down to Eco quality to prevent audio drop-outs on mobile.
   */
  recordTickTiming(dtMs, nowMs = performance.now()) {
    if (this.qualityMode !== 'auto' || this.effectiveQuality === 'eco') return;
    if (dtMs > SCHEDULER_INTERVAL_MS + 65) {
      this.stallTimestamps.push(nowMs);
      const cutoff = nowMs - 12000;
      this.stallTimestamps = this.stallTimestamps.filter((t) => t >= cutoff);
      if (this.stallTimestamps.length >= 3) {
        this.effectiveQuality = 'eco';
        this.autoDowngraded = true;
        this.syncQualityAudioSettings();
        this.emitState();
      }
    }
  }

  /**
   * Transitions cleanly from an outgoing slot to `nextMotif`.
   * - In 'dovetail' mode: stops scheduling new notes on the outgoing slot so its
   *   final harmony rings into the hall reverb, computes a common-tone / pivot-note
   *   key alignment, optionally plays an orchestral bridge swell across contrasting
   *   families/keys, and brings `nextMotif` in cleanly after a musical breath.
   * - In 'crossfade' mode: classic ambient volume overlap.
   */
  handoffSlot(outgoingSlot, nextMotif, { isManual = false } = {}) {
    if (!nextMotif) return;
    const now = this.ctx.currentTime;

    if (this.transitionStyle === 'crossfade' || !outgoingSlot) {
      const xfade = isManual ? 2.4 : this.sampleCrossfadeSec();
      if (outgoingSlot) {
        this.fadeOutSlot(outgoingSlot, xfade);
      }
      this.spawnSlot(nextMotif, { fadeInSec: xfade * 0.9 });
      if (outgoingSlot) {
        this.onTransition({ fromId: outgoingSlot.motif.id, toId: nextMotif.id, style: 'crossfade' });
      }
      return;
    }

    // 1. Phrase-end dovetailing: stop scheduling new notes on outgoing slot, let final chord ring
    outgoingSlot.stopScheduling = true;
    this.fadeOutSlot(outgoingSlot, isManual ? 1.8 : 2.2);

    // 2. Common-tone / pivot-note modulation
    const dueToModulate = now >= this.nextModulationAt - 12;
    const pivot = computePivotKey({
      outgoingMotif: outgoingSlot.motif,
      outgoingShift: outgoingSlot.semitoneShift,
      nextMotif,
      currentTargetPitch: this.targetPitch,
      modulationMode: this.modulationMode,
      preferModulate: dueToModulate || Math.random() < 0.35,
    });

    if (pivot.isPivotModulation && this.modulationMode !== 'locked' && this.modulationMode !== 'native') {
      this.targetPitch = pivot.targetPitch;
      this.nextModulationAt = now + 28 + Math.random() * 20;
      if (this.pedal) {
        this.pedal.setPitchClass(this.targetPitch, now);
      }
      for (const s of this.slots) {
        if (!s.fadingOut && !s.stopScheduling) {
          s.semitoneShift = this.computeTransposition(s.motif, this.targetPitch);
          s.keyLabel = this.getSlotKeyLabel(s.motif);
        }
      }
    }

    // 3. Musical breath & optional orchestral bridge swell on contrasting or cross-meter transitions
    const secPerBeat = 60 / Math.max(40, this.currentBpm);
    const isMeterChange = outgoingSlot.motif.meterGroup !== nextMotif.meterGroup;
    const isContrasting = outgoingSlot.motif.family !== nextMotif.family || pivot.isPivotModulation || isMeterChange;
    const useBridge = !isManual && isContrasting && Math.random() < (isMeterChange ? 0.65 : 0.45);
    const breathBeats = isMeterChange
      ? Math.max(1.5, useBridge ? 2.0 : 1.5)
      : useBridge ? 1.75 : isManual ? 0.5 : 0.75;
    const breathSec = Math.max(0.25, Math.min(2.6, breathBeats * secPerBeat));

    if (useBridge && this.wetBus) {
      const bridgeNotes = buildBridgeChord(pivot.pivotPitchClass, this.targetPitch, this.drama);
      playBridgeSwell(this.ctx, this.wetBus, {
        midiNotes: bridgeNotes,
        quality: this.effectiveQuality,
        startTime: now + 0.05,
        duration: breathSec * 1.45,
        velocity: this.dynamicLevel * 0.72,
      });
    }

    this.spawnSlot(nextMotif, {
      delaySec: breathSec,
      fadeInSec: Math.min(1.4, Math.max(0.65, breathSec * 0.9)),
    });

    this.onTransition({
      fromId: outgoingSlot.motif.id,
      toId: nextMotif.id,
      style: useBridge ? 'bridge' : 'dovetail',
      pivot,
    });
  }

  triggerCrossfade() {
    if (!this.isPlaying) {
      this.start();
      return;
    }
    const active = this.slots.filter((s) => !s.fadingOut);
    const victim = active.find((s) => !s.locked) || active[0];
    const next = this.pickNextMotif(victim ? victim.motif : null, false);
    this.handoffSlot(victim, next, { isManual: true });
    this.emitState();
  }

  modulateNow() {
    if (this.modulationMode === 'native') {
      // In Polytonal/Native mode each motif keeps its original written pitch
      return;
    }
    if (!this.ctx) {
      this.targetPitch = (this.targetPitch + 4) % 12;
      this.emitState();
      return;
    }
    const steps = this.modulationMode === 'fifths'
      ? [7, 5]
      : [3, 4, 8, 9, 7, 5]; // chromatic mediants + fifths
    const delta = steps[Math.floor(Math.random() * steps.length)];
    this.targetPitch = (this.targetPitch + delta) % 12;
    this.nextModulationAt = this.ctx.currentTime + 26 + Math.random() * 20;

    if (this.pedal) {
      this.pedal.setPitchClass(this.targetPitch, this.ctx.currentTime);
    }
    // Gently update active unlocked slots' transposition on their next note
    for (const slot of this.slots) {
      slot.semitoneShift = this.computeTransposition(slot.motif, this.targetPitch);
      slot.keyLabel = this.getSlotKeyLabel(slot.motif);
    }
    this.emitState();
  }

  computeTransposition(motif, targetPitch) {
    if (this.modulationMode === 'native') {
      return 0;
    }
    let shift = ((targetPitch - motif.transpose) % 12 + 12) % 12;
    if (shift > 5) shift -= 12; // keep within [-6, +5]

    // Keep median pitch in a comfortable orchestral sweet spot (MIDI 46..76)
    const [minP, maxP] = motif.pitchRange;
    const median = (minP + maxP) / 2 + shift;
    if (median < 44) shift += 12;
    if (median > 78) shift -= 12;
    return shift;
  }

  setJourneyMode(mode) {
    this.journeyMode = mode;
    this.emitState();
  }

  getActiveTransitionMap() {
    if (!this.transitions || this.journeyMode === 'free') return null;
    if (this.journeyMode === 'markov') return this.transitions.full || null;
    return this.transitions.operas?.[this.journeyMode]?.transitions || this.transitions.full || null;
  }

  getActivePool() {
    if (this.transitions && this.transitions.operas?.[this.journeyMode]) {
      const ids = new Set(this.transitions.operas[this.journeyMode].motifs || []);
      const subset = this.motives.filter((m) => ids.has(m.id));
      if (subset.length > 0) return subset;
    }
    return this.motives;
  }

  /**
   * Returns the top probable Wagnerian successor motifs for a given motif ID,
   * used by the Constellation to render faint preview threads.
   */
  getTopNextMotifs(motifId, limit = 5) {
    const map = this.getActiveTransitionMap();
    if (!map || !map[motifId]) return [];
    return Object.entries(map[motifId])
      .filter(([id]) => this.motifById.has(id))
      .sort((a, b) => b[1] - a[1])
      .slice(0, limit)
      .map(([id, weight]) => ({ id, weight }));
  }

  setSelectedFamilies(families) {
    this.selectedFamilies = new Set(families || []);
    this.emitState();
  }

  setSelectedMotifIds(ids) {
    this.selectedMotifIds = new Set(ids || []);
    this.emitState();
  }

  setSteeringStrength(strength) {
    this.steeringStrength = Math.max(0, Math.min(1, Number(strength) || 0));
    this.emitState();
  }

  hasActiveSelection() {
    return this.selectedFamilies.size > 0 || this.selectedMotifIds.size > 0;
  }

  isMotifSelected(motif) {
    if (!this.hasActiveSelection()) return true;
    if (this.selectedMotifIds.size > 0 && this.selectedMotifIds.has(motif.id)) return true;
    if (this.selectedFamilies.size > 0 && this.selectedFamilies.has(motif.family)) return true;
    return false;
  }

  steeringWeight(motif) {
    if (!this.hasActiveSelection() || this.steeringStrength <= 0.001) return 1.0;
    const match = this.isMotifSelected(motif);
    if (this.steeringStrength >= 0.99) {
      return match ? 1.0 : 0.0;
    }
    return match
      ? 1 + this.steeringStrength * 9
      : Math.max(0.02, Math.pow(1 - this.steeringStrength, 2.2));
  }

  pickNextMotif(referenceMotif, isOpener = false, role = 'transition') {
    const activeSlots = this.slots.filter((s) => !s.fadingOut);
    const activeIds = new Set(activeSlots.map((s) => s.motif.id));
    let operaPool = this.getActivePool();

    // If steering is strict (100%) and a selection is active, restrict the pool strictly
    const isStrict = this.hasActiveSelection() && this.steeringStrength >= 0.99;
    if (isStrict) {
      const strictInOpera = operaPool.filter((m) => this.isMotifSelected(m));
      if (strictInOpera.length > 0) {
        operaPool = strictInOpera;
      } else {
        // Fallback to global matching motifs if opera subset has zero overlap
        const strictGlobal = this.motives.filter((m) => this.isMotifSelected(m));
        if (strictGlobal.length > 0) operaPool = strictGlobal;
      }
    }

    if (isOpener) {
      const defaultRingOpeners = {
        rheingold: ['ex-6', 'ex-7', 'ex-22', 'ex-17'],
        walkure: ['pjb-d74', 'pjb-d35', 'pjb-d36', 'ex-1'],
        siegfried: ['pjb-d9', 'pjb-d50', 'pjb-d48', 'ex-16'],
        gotterdammerung: ['pjb-d24', 'ex-8', 'ex-10', 'pjb-d84'],
        default: ['ex-5', 'ex-6', 'ex-7', 'ex-14', 'ex-17'],
      };
      const openersMap = this.packOpeners || defaultRingOpeners;
      const poolIds = new Set(operaPool.map((m) => m.id));
      const preferred = openersMap[this.journeyMode] || (this.drama < 0.6 ? (openersMap.default || []) : []);
      const validOpeners = preferred.filter(
        (id) => poolIds.has(id) && (!this.hasActiveSelection() || this.steeringStrength < 0.5 || this.isMotifSelected(this.motifById.get(id)))
      );
      if (validOpeners.length > 0) {
        return this.motifById.get(validOpeners[Math.floor(Math.random() * validOpeners.length)]);
      }
    }

    const candidates = operaPool.filter((m) => !activeIds.has(m.id));
    const pool = candidates.length > 0 ? candidates : operaPool;

    // 1. Wagnerian Markov transition when handing off from a finishing motif
    const transMap = this.getActiveTransitionMap();
    if (role === 'transition' && transMap && referenceMotif && transMap[referenceMotif.id]) {
      const edges = transMap[referenceMotif.id];
      const markovCandidates = pool.filter((m) => edges[m.id] > 0);
      // 88% follow Wagner's actual transitions; 12% allow exploratory leap
      if (markovCandidates.length > 0 && Math.random() < 0.88) {
        return this.sampleWeighted(markovCandidates, (m) => {
          const edgeW = edges[m.id] || 1;
          const moodDist = Math.abs(m.mood - this.drama);
          let w = Math.pow(edgeW, 0.85) * (0.45 + 0.55 * Math.exp(-moodDist * 2.2));
          if (m.meterGroup === referenceMotif.meterGroup) w *= 1.25;
          w *= this.steeringWeight(m);
          w *= this.recencyFactor(m.id);
          return w;
        });
      }
    }

    // 2. Scene co-occurrence bias when layering simultaneous voices or exploring
    const coMap = this.journeyMode !== 'free' ? this.transitions?.cooccurrence : null;
    return this.sampleWeighted(pool, (m) => {
      const moodDist = Math.abs(m.mood - this.drama);
      let w = Math.exp(-moodDist * 3.0) + 0.14;

      if (referenceMotif) {
        if (m.meterGroup === referenceMotif.meterGroup) {
          const sameTs =
            m.timeSignature?.[0] === referenceMotif.timeSignature?.[0] &&
            m.timeSignature?.[1] === referenceMotif.timeSignature?.[1];
          w *= role === 'layer' ? (sameTs ? 4.2 : 2.8) : 1.65;
        } else if (role === 'layer') {
          // Strongly avoid simultaneous 2/4 vs. 3/4 meter collisions
          w *= 0.06;
        }
      }

      if (coMap && activeSlots.length > 0) {
        let coScore = 0;
        for (const s of activeSlots) {
          coScore += coMap[s.motif.id]?.[m.id] || 0;
        }
        if (coScore > 0) {
          w *= 1 + Math.min(4.5, coScore * 0.9);
        }
      }

      w *= this.steeringWeight(m);
      w *= this.recencyFactor(m.id);
      return w;
    });
  }

  recencyFactor(motifId) {
    const recentIdx = this.recentMotifIds.indexOf(motifId);
    if (recentIdx === -1) return 1.0;
    return 0.22 + (recentIdx / Math.max(1, this.recentMotifIds.length)) * 0.45;
  }

  sampleWeighted(pool, weightFn) {
    let totalWeight = 0;
    const weighted = pool.map((m) => {
      const weight = Math.max(0.0001, weightFn(m));
      totalWeight += weight;
      return { motif: m, weight };
    });
    let r = Math.random() * totalWeight;
    for (const item of weighted) {
      r -= item.weight;
      if (r <= 0) return item.motif;
    }
    return weighted[weighted.length - 1].motif;
  }

  spawnSlot(
    motif,
    { delaySec = 0.08, fadeInSec = 2.4, pitchOffset = 0, instrumentOverride = null, forceForeground = false } = {}
  ) {
    const now = this.ctx.currentTime;
    const slotIndex = this.slots.length % PAN_POSITIONS.length;
    const basePan = PAN_POSITIONS[slotIndex] + (Math.random() * 0.14 - 0.07);

    // Choose dynamic Murch depth role (foreground spotlight is sparse; default is lush midground)
    const activeSlots = this.slots.filter((s) => !s.fadingOut);
    let depthRole = 'equal';
    let spotlightCyclesLeft = 0;

    if (this.mixMode === 'depth') {
      const existingFg = activeSlots.find((s) => s.depthRole === 'foreground');
      if (forceForeground) {
        if (existingFg) {
          existingFg.depthRole = 'midground';
          existingFg.spotlightCyclesLeft = 0;
        }
        depthRole = 'foreground';
        spotlightCyclesLeft = motif.totalBeats <= 6 ? 2 : 1;
      } else if (!existingFg && now - this.lastSpotlightEndedAt >= 10 && Math.random() < 0.45) {
        depthRole = 'foreground';
        spotlightCyclesLeft = motif.totalBeats <= 6 ? 2 : 1;
      } else {
        depthRole = 'midground';
      }
    }

    const gainNode = this.ctx.createGain();
    gainNode.gain.setValueAtTime(0.0001, now);

    const panner = this.ctx.createStereoPanner();
    const initialPan =
      depthRole === 'foreground'
        ? basePan * 0.22
        : depthRole === 'midground'
          ? Math.max(-0.68, Math.min(0.68, basePan * 1.35))
          : basePan;
    panner.pan.setValueAtTime(initialPan, now);

    const drySend = this.ctx.createGain();
    const wetSend = this.ctx.createGain();
    drySend.gain.setValueAtTime(depthRole === 'foreground' ? 1.0 : depthRole === 'midground' ? 0.56 : 0.85, now);
    wetSend.gain.setValueAtTime(depthRole === 'foreground' ? 0.52 : depthRole === 'midground' ? 1.08 : 0.85, now);

    gainNode.connect(panner);
    panner.connect(drySend);
    panner.connect(wetSend);
    drySend.connect(this.dryBus);
    wetSend.connect(this.wetBus);

    const hasForeground = this.mixMode === 'depth' && (depthRole === 'foreground' || activeSlots.some((s) => s.depthRole === 'foreground'));
    const baseTarget = 0.85 / Math.sqrt(Math.max(1, this.targetDensity));
    const gainMult =
      depthRole === 'foreground'
        ? 1.18
        : depthRole === 'midground'
          ? (hasForeground ? 0.72 : 0.90)
          : 1.0;
    const targetGain = baseTarget * gainMult;
    gainNode.gain.setValueAtTime(0.0001, now + delaySec);
    gainNode.gain.linearRampToValueAtTime(targetGain, now + delaySec + fadeInSec);

    // Sample how many cycles this motif lingers using Persistence & heavy-tailed Variation
    const cycles = this.sampleSlotCycles(motif);

    const effectivePitch = (this.targetPitch + pitchOffset + 120) % 12;
    let baseShift = this.computeTransposition(motif, effectivePitch);

    // Gentle octave separation: keep midground voices clear of an active foreground voice's register
    if (this.mixMode === 'depth' && depthRole === 'midground' && this.modulationMode !== 'native') {
      const fgMedians = activeSlots
        .filter((s) => s.depthRole === 'foreground' && s.motif?.pitchRange)
        .map((s) => (s.motif.pitchRange[0] + s.motif.pitchRange[1]) / 2 + s.semitoneShift);
      if (fgMedians.length > 0) {
        baseShift = computeOctaveSeparation(motif, baseShift, fgMedians);
      }
    }

    const semitoneShift = this.modulationMode === 'native' ? pitchOffset : baseShift;
    const keyLabel =
      pitchOffset === 7
        ? `${PITCH_NAMES[effectivePitch]} (5th Answer)`
        : this.getSlotKeyLabel(motif);

    const slot = {
      id: this.nextSlotId++,
      motif,
      instrument: instrumentOverride || motif.defaultInstrument || 'strings',
      pitchOffset,
      semitoneShift,
      keyLabel,
      depthRole,
      spotlightCyclesLeft,
      basePan,
      gainNode,
      panner,
      drySend,
      wetSend,
      targetGain,
      locked: false,
      fadingOut: false,
      fadeOutEndTime: null,
      // Scheduling cursor in motif-local beats
      currentBeat: 0,
      lastScheduledBeat: -0.0001,
      nextBeatTime: now + delaySec,
      cyclesTotal: cycles,
      cyclesRemaining: cycles,
      cycleCount: 0,
      progress: 0,
    };

    this.slots.push(slot);

    // Rebalance other active voices' depth/ducking if a foreground spotlight just entered
    if (depthRole === 'foreground') {
      this.updateMixDepths(1.6);
    }

    // Track recency
    this.recentMotifIds = [motif.id, ...this.recentMotifIds.filter((id) => id !== motif.id)].slice(0, 24);
    return slot;
  }

  fadeOutSlot(slot, fadeSec = 2.6) {
    if (slot.fadingOut) return;
    const wasForeground = slot.depthRole === 'foreground';
    slot.fadingOut = true;
    slot.depthRole = this.mixMode === 'depth' ? 'midground' : 'equal';
    slot.spotlightCyclesLeft = 0;
    const now = this.ctx.currentTime;
    slot.gainNode.gain.cancelScheduledValues(now);
    slot.gainNode.gain.setValueAtTime(Math.max(0.001, slot.gainNode.gain.value), now);
    slot.gainNode.gain.linearRampToValueAtTime(0.0001, now + fadeSec);
    slot.fadeOutEndTime = now + fadeSec + 0.15;
    if (wasForeground) {
      this.lastSpotlightEndedAt = now;
      this.updateMixDepths(1.6);
    }
  }

  reconcileDensity() {
    const active = this.slots.filter((s) => !s.fadingOut);
    if (active.length < this.targetDensity) {
      const refSlot = active[active.length - 1] || null;
      const ref = refSlot?.motif || null;
      // In Fugue Stretto mode, answer an active subject at the dominant (+7 semitones)
      const canStretto =
        this.journeyMode === 'stretto' &&
        refSlot &&
        !active.some((s) => s.motif.id === ref.id && s.pitchOffset === 7);

      if (canStretto) {
        const instIdx = INSTRUMENTS.indexOf(refSlot.instrument);
        const answerInst = INSTRUMENTS[(instIdx + 1) % INSTRUMENTS.length];
        const secPerBeat = 60 / Math.max(40, this.currentBpm);
        this.spawnSlot(ref, {
          delaySec: Math.min(2.6, Math.max(0.8, 2 * secPerBeat)),
          fadeInSec: 1.4,
          pitchOffset: 7,
          instrumentOverride: answerInst,
        });
      } else {
        const next = this.pickNextMotif(ref, false, 'layer');
        this.spawnSlot(next, { fadeInSec: 2.8 });
      }
    } else if (active.length > this.targetDensity) {
      const excess = active.length - this.targetDensity;
      const unlocked = active.filter((s) => !s.locked);
      for (let i = 0; i < Math.min(excess, unlocked.length); i++) {
        this.fadeOutSlot(unlocked[i], 2.2);
      }
    }
    this.updateMixDepths(1.6);
  }

  getDynamicMark() {
    const d = this.dynamicLevel;
    if (d < 0.42) return 'pp';
    if (d < 0.56) return 'p';
    if (d < 0.68) return 'mp';
    if (d < 0.80) return 'mf';
    if (d < 0.90) return 'f';
    return 'ff';
  }

  tick() {
    if (!this.isPlaying || !this.ctx) return;

    const nowPerf = performance.now();
    const rawDtMs = this.lastTickTime ? nowPerf - this.lastTickTime : SCHEDULER_INTERVAL_MS;
    const dtSec = Math.min(0.25, rawDtMs / 1000);
    this.lastTickTime = nowPerf;
    this.elapsedSeconds += dtSec;

    // Monitor for main-thread / audio-scheduling stalls in Auto quality mode
    this.recordTickTiming(rawDtMs, nowPerf);

    // Independent organic rubato & dynamic swells
    this.driftPhaseTempo += dtSec * 0.085;
    this.driftPhaseDyn += dtSec * 0.055;
    const rubatoFactor = 1 + Math.sin(this.driftPhaseTempo) * 0.09 + Math.sin(this.driftPhaseTempo * 0.43) * 0.04;
    this.currentBpm = Math.round(this.baseBpm * this.tempoMultiplier * rubatoFactor);

    const dynBase = 0.52 + this.drama * 0.24;
    this.dynamicLevel = Math.max(
      0.34,
      Math.min(0.98, dynBase + Math.sin(this.driftPhaseDyn) * 0.16 + Math.cos(this.driftPhaseDyn * 0.61) * 0.07)
    );

    const now = this.ctx.currentTime;
    const horizon = now + LOOKAHEAD_SEC;

    // Periodic Wagnerian key modulation
    if (this.modulationMode !== 'locked' && this.modulationMode !== 'native' && now >= this.nextModulationAt) {
      this.modulateNow();
    }

    // Remove finished faded-out slots
    const beforeLen = this.slots.length;
    this.slots = this.slots.filter((slot) => {
      if (slot.fadingOut && slot.fadeOutEndTime && now >= slot.fadeOutEndTime) {
        try {
          slot.gainNode.disconnect();
          slot.panner.disconnect();
          if (slot.drySend) slot.drySend.disconnect();
          if (slot.wetSend) slot.wetSend.disconnect();
        } catch (_) {}
        return false;
      }
      return true;
    });

    // Ensure density is maintained
    const activeCount = this.slots.filter((s) => !s.fadingOut).length;
    if (activeCount < this.targetDensity) {
      this.reconcileDensity();
    }

    // Schedule upcoming events for every slot
    const secPerBeatGlobal = 60 / Math.max(40, this.currentBpm);
    let stateDirty = this.slots.length !== beforeLen;

    for (const slot of this.slots) {
      if (slot.stopScheduling) continue;

      // Scale motif tempo gently toward global tempo so disparate motifs blend naturally
      const motifTempoRatio = slot.motif.bpm / 120;
      const blendedRatio = 0.55 + 0.45 * Math.min(1.4, Math.max(0.65, motifTempoRatio));
      const secPerBeat = secPerBeatGlobal / blendedRatio;

      while (slot.nextBeatTime < horizon) {
        const stepBeats = 0.125; // 32nd-note scheduling resolution
        const windowStart = slot.lastScheduledBeat;
        const windowEnd = slot.currentBeat + stepBeats;

        const depthBrightOffset =
          slot.depthRole === 'foreground' ? 0.16 : slot.depthRole === 'midground' ? -0.18 : 0;
        const noteBrightness = Math.max(0.15, Math.min(0.95, 0.35 + this.drama * 0.55 + depthBrightOffset));

        for (const part of slot.motif.parts) {
          for (const ev of part.events) {
            if (ev.beat > windowStart && ev.beat <= windowEnd) {
              const offsetBeats = Math.max(0, ev.beat - slot.currentBeat);
              const eventTime = slot.nextBeatTime + offsetBeats * secPerBeat;
              const eventDur = ev.dur * secPerBeat * 0.96;
              const transposed = ev.midi.map((m) => m + slot.semitoneShift);

              playOrchestralNote(this.ctx, slot.gainNode, {
                instrument: slot.instrument,
                palette: this.soundPalette,
                quality: this.effectiveQuality,
                midiNotes: transposed,
                startTime: eventTime,
                duration: eventDur,
                velocity: this.dynamicLevel,
                brightness: noteBrightness,
              });

              this.onNoteEvent({
                motifId: slot.motif.id,
                slotId: slot.id,
                instrument: slot.instrument,
                midi: transposed,
                velocity: this.dynamicLevel,
              });
            }
          }
        }

        slot.lastScheduledBeat = windowEnd;
        slot.currentBeat = windowEnd;
        slot.nextBeatTime += stepBeats * secPerBeat;
        slot.progress = Math.min(1, slot.currentBeat / Math.max(1, slot.motif.totalBeats));

        // End of motif cycle
        if (slot.currentBeat >= slot.motif.totalBeats) {
          slot.currentBeat = 0;
          slot.lastScheduledBeat = -0.0001;
          slot.cycleCount += 1;
          stateDirty = true;

          // Sparse Murch spotlight: step back smoothly into midground after spotlight cycles finish
          if (this.mixMode === 'depth' && slot.depthRole === 'foreground' && !slot.fadingOut) {
            slot.spotlightCyclesLeft -= 1;
            if (slot.spotlightCyclesLeft <= 0) {
              slot.depthRole = 'midground';
              this.lastSpotlightEndedAt = now;
              this.updateMixDepths(2.0);
            }
          }

          if (!slot.locked && !slot.fadingOut) {
            slot.cyclesRemaining -= 1;
            if (slot.cyclesRemaining <= 0) {
              const nextMotif = this.pickNextMotif(slot.motif, false);
              this.handoffSlot(slot, nextMotif, { isManual: false });
              break;
            }
          }
        }
      }
    }

    if (stateDirty) {
      this.emitState();
    }
  }

  getSnapshot() {
    return {
      isPlaying: this.isPlaying,
      elapsedSeconds: this.elapsedSeconds,
      targetPitch: this.targetPitch,
      keyName: this.modulationMode === 'native' ? 'Polytonal' : `${PITCH_NAMES[this.targetPitch]} major`,
      currentBpm: this.currentBpm,
      dynamicMark: this.getDynamicMark(),
      dynamicLevel: this.dynamicLevel,
      journeyMode: this.journeyMode,
      transitionStyle: this.transitionStyle,
      mixMode: this.mixMode,
      soundPalette: this.soundPalette,
      qualityMode: this.qualityMode,
      effectiveQuality: this.effectiveQuality,
      autoDowngraded: this.autoDowngraded,
      selectedFamilies: [...this.selectedFamilies],
      selectedMotifIds: [...this.selectedMotifIds],
      steeringStrength: this.steeringStrength,
      drama: this.drama,
      targetDensity: this.targetDensity,
      tempoMultiplier: this.tempoMultiplier,
      dwellSeconds: this.dwellSeconds,
      dwellVariance: this.dwellVariance,
      modulationMode: this.modulationMode,
      pedalEnabled: this.pedalEnabled,
      slots: this.slots.map((s) => ({
        id: s.id,
        motifId: s.motif.id,
        exNumber: s.motif.exNumber,
        name: s.motif.name,
        family: s.motif.family,
        instrument: s.instrument,
        keyLabel: s.keyLabel,
        depthRole: s.depthRole || 'equal',
        locked: s.locked,
        fadingOut: s.fadingOut,
        progress: s.progress,
        cycleCount: s.cycleCount,
        cyclesTotal: s.cyclesTotal,
      })),
    };
  }

  emitState() {
    this.onStateChange(this.getSnapshot());
  }
}
