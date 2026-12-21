import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { RingEngine, computeOctaveSeparation } from '../src/engine/ringEngine.js';
import { INSTRUMENTS, PALETTES, playOrchestralNote, playBridgeSwell } from '../src/engine/instruments.js';
import {
  getFinalPitches,
  getOpeningPitches,
  computePivotKey,
  buildBridgeChord,
} from '../src/engine/transitions.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const motives = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/motives.json'), 'utf8'));
const transitions = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/transitions.json'), 'utf8'));

/**
 * Strict mock Web Audio API that enforces real browser AudioParam constraints
 * (finite values, strictly positive exponential ramps, stop > start) to catch
 * silent drop-outs and Web Audio exceptions in headless tests.
 */
function createStrictMockAudioContext() {
  let now = 0.5;
  const scheduledOscs = [];

  function makeParam(initial = 0) {
    return {
      value: initial,
      setValueAtTime(v, t) {
        assert.ok(Number.isFinite(v), `setValueAtTime non-finite value: ${v}`);
        assert.ok(Number.isFinite(t) && t >= 0, `setValueAtTime invalid time: ${t}`);
        this.value = v;
      },
      linearRampToValueAtTime(v, t) {
        assert.ok(Number.isFinite(v), `linearRamp non-finite value: ${v}`);
        assert.ok(Number.isFinite(t) && t >= 0, `linearRamp invalid time: ${t}`);
        this.value = v;
      },
      exponentialRampToValueAtTime(v, t) {
        assert.ok(Number.isFinite(v) && v > 0, `exponentialRamp requires value > 0, got ${v}`);
        assert.ok(Number.isFinite(t) && t >= 0, `exponentialRamp invalid time: ${t}`);
        this.value = v;
      },
      setTargetAtTime(v, t, tc) {
        assert.ok(Number.isFinite(v), `setTargetAtTime non-finite value: ${v}`);
        assert.ok(Number.isFinite(t) && t >= 0, `setTargetAtTime invalid time: ${t}`);
        assert.ok(Number.isFinite(tc) && tc > 0, `setTargetAtTime invalid timeConstant: ${tc}`);
        this.value = v;
      },
      cancelScheduledValues(t) {
        assert.ok(Number.isFinite(t) && t >= 0, `cancelScheduledValues invalid time: ${t}`);
      },
    };
  }

  function makeNode(extra = {}) {
    return {
      connect(dest) {
        return dest;
      },
      disconnect() {},
      ...extra,
    };
  }

  const ctx = {
    sampleRate: 44100,
    state: 'running',
    destination: makeNode(),
    get currentTime() {
      return now;
    },
    advance(sec) {
      now += sec;
    },
    async resume() {
      this.state = 'running';
    },
    createGain() {
      return makeNode({ gain: makeParam(1) });
    },
    createStereoPanner() {
      return makeNode({ pan: makeParam(0) });
    },
    createBiquadFilter() {
      return makeNode({ type: 'lowpass', frequency: makeParam(350), Q: makeParam(1) });
    },
    createWaveShaper() {
      return makeNode({ curve: null, oversample: 'none' });
    },
    createDynamicsCompressor() {
      return makeNode({
        threshold: makeParam(-24),
        knee: makeParam(30),
        ratio: makeParam(12),
        attack: makeParam(0.003),
        release: makeParam(0.25),
      });
    },
    createBuffer(channels, length, sampleRate) {
      const chans = Array.from({ length: channels }, () => new Float32Array(length));
      return {
        sampleRate,
        length,
        getChannelData(c) {
          return chans[c];
        },
      };
    },
    createConvolver() {
      return makeNode({ buffer: null });
    },
    createOscillator() {
      const rec = { startedAt: null, stoppedAt: null };
      scheduledOscs.push(rec);
      return makeNode({
        type: 'sine',
        frequency: makeParam(440),
        detune: makeParam(0),
        start(t = now) {
          assert.ok(Number.isFinite(t) && t >= 0, `osc.start invalid time: ${t}`);
          rec.startedAt = t;
        },
        stop(t) {
          assert.ok(Number.isFinite(t) && t > rec.startedAt, `osc.stop(${t}) must be > start(${rec.startedAt})`);
          rec.stoppedAt = t;
        },
      });
    },
    _scheduledOscs: scheduledOscs,
  };

  return ctx;
}

function attachMockEnv(mockCtx) {
  globalThis.window = {
    AudioContext: function () {
      return mockCtx;
    },
    setInterval() {
      return 1;
    },
    clearInterval() {},
  };
}

test('playOrchestralNote schedules valid Web Audio nodes across all 4 instruments without crashing', () => {
  const ctx = createStrictMockAudioContext();
  const dest = ctx.createGain();

  for (const instrument of INSTRUMENTS) {
    playOrchestralNote(ctx, dest, {
      instrument,
      midiNotes: [48, 55, 60, 64, 67],
      startTime: ctx.currentTime + 0.05,
      duration: 0.6,
      velocity: 0.75,
      brightness: 0.6,
    });
    // Also test very short notes (common in fast 16th-note runs)
    playOrchestralNote(ctx, dest, {
      instrument,
      midiNotes: [72],
      startTime: ctx.currentTime + 0.1,
      duration: 0.02,
      velocity: 0.4,
      brightness: 0.3,
    });
  }

  assert.ok(ctx._scheduledOscs.length > 20, 'expected oscillators to be scheduled');
  for (const o of ctx._scheduledOscs) {
    assert.ok(o.startedAt !== null && o.stoppedAt !== null, 'every oscillator must have start and stop');
  }
});

test('computeTransposition keeps every motif in a sane orchestral register across all 12 keys', () => {
  const engine = new RingEngine(motives, {}, transitions);
  for (const m of motives) {
    for (let pitch = 0; pitch < 12; pitch++) {
      const shift = engine.computeTransposition(m, pitch);
      assert.ok(Number.isInteger(shift) && shift >= -18 && shift <= 18, `${m.id}: extreme shift ${shift}`);
      const [minP, maxP] = m.pitchRange;
      const median = (minP + maxP) / 2 + shift;
      assert.ok(median >= 32 && median <= 90, `${m.id}: transposed median ${median} out of bounds for pitch ${pitch}`);
    }
  }
});

test('sampleSlotCycles stays bounded [1..24] and produces variety when dwellVariance > 0', () => {
  const engine = new RingEngine(motives, {}, transitions);
  const rhine = motives.find((m) => m.id === 'ex-7');

  engine.setDwellSeconds(24);
  engine.setDwellVariance(0);
  const steadySamples = Array.from({ length: 15 }, () => engine.sampleSlotCycles(rhine));
  assert.equal(new Set(steadySamples).size, 1, 'zero variance should produce steady cycle count');

  engine.setDwellVariance(0.85);
  const variedSamples = Array.from({ length: 80 }, () => engine.sampleSlotCycles(rhine));
  for (const c of variedSamples) {
    assert.ok(Number.isInteger(c) && c >= 1 && c <= 24, `invalid sampled cycles: ${c}`);
  }
  assert.ok(new Set(variedSamples).size >= 3, 'high variance should produce varied stay lengths');
});

test('per-opera Journey modes stay inside their opera motif pool', () => {
  const engine = new RingEngine(motives, {}, transitions);
  for (const operaKey of ['rheingold', 'walkure', 'siegfried', 'gotterdammerung']) {
    engine.setJourneyMode(operaKey);
    const allowed = new Set(transitions.operas[operaKey].motifs);
    let prev = null;
    for (let i = 0; i < 40; i++) {
      const picked = engine.pickNextMotif(prev, i === 0, i % 2 === 0 ? 'transition' : 'layer');
      assert.ok(allowed.has(picked.id), `${operaKey} picked motif ${picked.id} outside its opera pool`);
      prev = picked;
    }
  }
});

test('slot lifecycle prevents voice drop-outs and prunes expired faded-out slots over simulated playback', async () => {
  const mockCtx = createStrictMockAudioContext();
  attachMockEnv(mockCtx);

  let noteEvents = 0;
  const engine = new RingEngine(
    motives,
    {
      onNoteEvent() {
        noteEvents++;
      },
    },
    transitions
  );

  engine.setDensity(2);
  engine.setDwellSeconds(6);
  engine.setDwellVariance(0.2);

  await engine.start();
  assert.equal(engine.slots.filter((s) => !s.fadingOut).length, 2, 'should start with 2 active slots');

  // Simulate 40 seconds of playback in 0.1s ticks
  for (let i = 0; i < 400; i++) {
    mockCtx.advance(0.1);
    engine.tick();
    const active = engine.slots.filter((s) => !s.fadingOut);
    assert.ok(active.length >= 1, `voice drop-out detected at t=${mockCtx.currentTime.toFixed(1)}s`);
    assert.ok(engine.slots.length <= 6, `leaked faded-out slots detected (${engine.slots.length})`);
  }

  assert.ok(noteEvents > 20, `expected > 20 scheduled note events, got ${noteEvents}`);

  // Dismissing a slot should recover density cleanly on next tick
  const firstId = engine.slots.find((s) => !s.fadingOut).id;
  engine.dismissSlot(firstId);
  mockCtx.advance(0.1);
  engine.tick();
  assert.equal(engine.slots.filter((s) => !s.fadingOut).length, 2, 'density should recover after dismiss');

  engine.pause();
  assert.equal(engine.isPlaying, false);
});

test('computePivotKey respects locked/fifths/wagnerian modes and finds valid pivot keys', () => {
  const rhine = motives.find((m) => m.id === 'ex-7');
  const valhalla = motives.find((m) => m.id === 'pjb-d63');
  const sword = motives.find((m) => m.id === 'ex-21');

  assert.ok(getFinalPitches(rhine, 0).length > 0, 'rhine should have final pitches');
  assert.ok(getOpeningPitches(valhalla).length > 0, 'valhalla should have opening pitches');

  // Locked mode never modulates
  const locked = computePivotKey({
    outgoingMotif: rhine,
    outgoingShift: 0,
    nextMotif: valhalla,
    currentTargetPitch: 3,
    modulationMode: 'locked',
    preferModulate: true,
  });
  assert.equal(locked.targetPitch, 3);
  assert.equal(locked.isPivotModulation, false);

  // Fifths mode only steps by 0, 5, or 7 semitones
  for (let startPitch = 0; startPitch < 12; startPitch++) {
    const res = computePivotKey({
      outgoingMotif: rhine,
      outgoingShift: 0,
      nextMotif: sword,
      currentTargetPitch: startPitch,
      modulationMode: 'fifths',
      preferModulate: true,
    });
    const step = ((res.targetPitch - startPitch) % 12 + 12) % 12;
    assert.ok([0, 5, 7].includes(step), `fifths mode produced illegal step ${step}`);
  }

  // Wagnerian mode produces valid pitch classes [0..11]
  const wag = computePivotKey({
    outgoingMotif: rhine,
    outgoingShift: 0,
    nextMotif: valhalla,
    currentTargetPitch: 3,
    modulationMode: 'wagnerian',
    preferModulate: true,
  });
  assert.ok(Number.isInteger(wag.targetPitch) && wag.targetPitch >= 0 && wag.targetPitch < 12);
});

test('buildBridgeChord and playBridgeSwell satisfy strict Web Audio safety invariants', () => {
  const ctx = createStrictMockAudioContext();
  const dest = ctx.createGain();

  for (const drama of [0.1, 0.5, 0.9]) {
    const chord = buildBridgeChord(3, 7, drama);
    assert.ok(chord.length >= 3 && chord.length <= 5, `unexpected bridge chord size ${chord.length}`);
    for (const midi of chord) {
      assert.ok(midi >= 36 && midi <= 72, `bridge midi ${midi} out of warm orchestral range`);
    }
    playBridgeSwell(ctx, dest, {
      midiNotes: chord,
      startTime: ctx.currentTime + 0.05,
      duration: 2.0,
      velocity: 0.6,
    });
  }

  assert.ok(ctx._scheduledOscs.length >= 18, 'expected bridge swell oscillators to be scheduled');
});

test('dovetail transitions stop scheduling on retired slots and maintain active voices', async () => {
  const mockCtx = createStrictMockAudioContext();
  attachMockEnv(mockCtx);

  const transitionsSeen = [];
  const engine = new RingEngine(
    motives,
    {
      onTransition(info) {
        transitionsSeen.push(info);
      },
    },
    transitions
  );

  engine.setTransitionStyle('dovetail');
  engine.setDensity(2);
  engine.setDwellSeconds(6);
  engine.setDwellVariance(0.1);

  await engine.start();
  // Trigger manual dovetail + run 25s of playback
  engine.triggerCrossfade();
  assert.ok(engine.slots.some((s) => s.stopScheduling), 'outgoing slot should have stopScheduling=true');

  for (let i = 0; i < 250; i++) {
    mockCtx.advance(0.1);
    engine.tick();
    assert.ok(engine.slots.filter((s) => !s.fadingOut).length >= 1, 'no voice drop-out during dovetail');
  }

  assert.ok(transitionsSeen.length >= 2, `expected >= 2 dovetail transitions, got ${transitionsSeen.length}`);
  engine.pause();
});

test('strict (100%) multi-family steering never picks outside selected families', () => {
  const engine = new RingEngine(motives, {}, transitions);
  engine.setSelectedFamilies(['nature', 'forest']);
  engine.setSteeringStrength(1.0);

  let prev = null;
  for (let i = 0; i < 60; i++) {
    const picked = engine.pickNextMotif(prev, i === 0, i % 2 === 0 ? 'transition' : 'layer');
    assert.ok(
      picked.family === 'nature' || picked.family === 'forest',
      `strict steering picked ${picked.id} (${picked.family}) outside [nature, forest]`
    );
    prev = picked;
  }
});

test('strict (100%) custom motif pool stays within selected motifs with zero drop-outs', async () => {
  const mockCtx = createStrictMockAudioContext();
  attachMockEnv(mockCtx);

  const customIds = ['ex-7', 'pjb-d63', 'ex-21'];
  const allowed = new Set(customIds);
  const engine = new RingEngine(motives, {}, transitions);
  engine.setSelectedMotifIds(customIds);
  engine.setSteeringStrength(1.0);
  engine.setDensity(2);
  engine.setDwellSeconds(6);
  engine.setDwellVariance(0);

  await engine.start();
  for (let i = 0; i < 180; i++) {
    mockCtx.advance(0.1);
    engine.tick();
    const active = engine.slots.filter((s) => !s.fadingOut);
    assert.ok(active.length >= 1, 'no drop-out with small custom Focus pool');
    for (const s of active) {
      assert.ok(allowed.has(s.motif.id), `custom pool played unexpected motif ${s.motif.id}`);
    }
  }
  engine.pause();
});

test('all sound palettes (bayreuth, moog, organ) schedule valid Web Audio nodes and Eco reduces oscillator load', () => {
  for (const palette of PALETTES) {
    const fullCtx = createStrictMockAudioContext();
    const ecoCtx = createStrictMockAudioContext();
    const fullDest = fullCtx.createGain();
    const ecoDest = ecoCtx.createGain();

    for (const instrument of INSTRUMENTS) {
      const opts = {
        instrument,
        palette,
        midiNotes: [43, 50, 55, 59, 62, 67],
        startTime: 0.6,
        duration: 0.8,
        velocity: 0.72,
        brightness: 0.65,
      };
      playOrchestralNote(fullCtx, fullDest, { ...opts, quality: 'full' });
      playOrchestralNote(ecoCtx, ecoDest, { ...opts, quality: 'eco' });
    }

    assert.ok(fullCtx._scheduledOscs.length > 0, `${palette}: expected oscillators in full quality`);
    assert.ok(ecoCtx._scheduledOscs.length > 0, `${palette}: expected oscillators in eco quality`);
    assert.ok(
      ecoCtx._scheduledOscs.length < fullCtx._scheduledOscs.length,
      `${palette}: eco (${ecoCtx._scheduledOscs.length}) should schedule fewer oscillators than full (${fullCtx._scheduledOscs.length})`
    );
    for (const o of [...fullCtx._scheduledOscs, ...ecoCtx._scheduledOscs]) {
      assert.ok(o.startedAt !== null && o.stoppedAt !== null, `${palette}: oscillator missing start/stop`);
    }
  }
});

test('Auto quality monitors scheduler stalls and automatically steps down to Eco on overload', () => {
  const engine = new RingEngine(motives, {}, transitions);
  assert.equal(engine.qualityMode, 'auto');
  assert.equal(engine.effectiveQuality, 'full');
  assert.equal(engine.autoDowngraded, false);

  // Normal ~40ms ticks never trigger downgrade
  for (let i = 1; i <= 10; i++) {
    engine.recordTickTiming(42, i * 42);
  }
  assert.equal(engine.effectiveQuality, 'full');
  assert.equal(engine.autoDowngraded, false);

  // 3 stalls (> 105ms) within 12s trigger Auto -> Eco downgrade
  engine.recordTickTiming(140, 2000);
  engine.recordTickTiming(130, 4000);
  assert.equal(engine.effectiveQuality, 'full', 'two stalls alone should not downgrade yet');
  engine.recordTickTiming(150, 6000);
  assert.equal(engine.effectiveQuality, 'eco');
  assert.equal(engine.autoDowngraded, true);

  // Manually switching to full or re-arming auto resets autoDowngraded
  engine.setQualityMode('full');
  assert.equal(engine.effectiveQuality, 'full');
  assert.equal(engine.autoDowngraded, false);

  engine.setQualityMode('auto');
  assert.equal(engine.effectiveQuality, 'full');
  assert.equal(engine.autoDowngraded, false);
});

test('RingEngine hot-swaps across Bach, Mahler, and Stravinsky packs and preserves native pitches in Polytonal mode', async () => {
  const mockCtx = createStrictMockAudioContext();
  attachMockEnv(mockCtx);

  const engine = new RingEngine(motives, {}, transitions);
  await engine.start();

  for (const packId of ['bach', 'mahler', 'stravinsky']) {
    const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, `public/data/packs/${packId}/pack.json`), 'utf8'));
    const packMotives = JSON.parse(fs.readFileSync(path.join(ROOT, `public/data/packs/${packId}/motives.json`), 'utf8'));
    const packTrans = JSON.parse(fs.readFileSync(path.join(ROOT, `public/data/packs/${packId}/transitions.json`), 'utf8'));
    const validIds = new Set(packMotives.map((m) => m.id));

    engine.loadPack(packMotives, packTrans, manifest);

    if (packId === 'bach') {
      assert.equal(engine.soundPalette, 'organ');
    } else if (packId === 'stravinsky') {
      assert.equal(engine.modulationMode, 'native');
      assert.equal(engine.pedalEnabled, false);
      assert.equal(engine.getSnapshot().keyName, 'Polytonal');
      for (const m of packMotives) {
        assert.equal(engine.computeTransposition(m, 3), 0, `native mode should not transpose ${m.id}`);
      }
    }

    for (let i = 0; i < 60; i++) {
      mockCtx.advance(0.1);
      engine.tick();
      const active = engine.slots.filter((s) => !s.fadingOut);
      assert.ok(active.length >= 1, `${packId}: voice drop-out after pack hot-swap`);
      for (const s of active) {
        assert.ok(validIds.has(s.motif.id), `${packId}: active slot ${s.motif.id} not in current pack`);
      }
    }
  }

  engine.pause();
});

test('Fugue Stretto journey answers active Bach subject at the 5th (+7 semitones)', async () => {
  const mockCtx = createStrictMockAudioContext();
  attachMockEnv(mockCtx);

  const bachManifest = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/packs/bach/pack.json'), 'utf8'));
  const bachMotives = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/packs/bach/motives.json'), 'utf8'));
  const bachTrans = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/packs/bach/transitions.json'), 'utf8'));

  const engine = new RingEngine(bachMotives, {}, bachTrans);
  engine.loadPack(bachMotives, bachTrans, bachManifest);
  engine.setJourneyMode('stretto');
  engine.setDensity(1);
  await engine.start();

  // Increase density to 2 -> should trigger a +7 semitone 5th Answer of the active subject
  engine.setDensity(2);
  const active = engine.slots.filter((s) => !s.fadingOut);
  assert.equal(active.length, 2);
  const answer = active.find((s) => s.pitchOffset === 7);
  assert.ok(answer, 'expected a +7 semitone 5th Answer slot in stretto mode');
  assert.equal(answer.motif.id, active[0].motif.id, 'stretto Answer should imitate the active subject');
  assert.ok(answer.keyLabel.includes('5th Answer'), `unexpected Answer label: ${answer.keyLabel}`);

  engine.pause();
});

test('computeOctaveSeparation nudges overlapping midground voices by ±12 within [40..80]', () => {
  const midMotif = { pitchRange: [58, 66] }; // median 62
  // Foreground at median 60 -> within 5 semitones -> should drop an octave to 50
  assert.equal(computeOctaveSeparation(midMotif, 0, [60]), -12);
  // Foreground far away at median 44 -> no nudge needed
  assert.equal(computeOctaveSeparation(midMotif, 0, [44]), 0);
  // Low motif (median 44) overlapping foreground at 46 -> cannot go down (32 < 40), goes up +12 to 56
  const lowMotif = { pitchRange: [40, 48] };
  assert.equal(computeOctaveSeparation(lowMotif, 0, [46]), 12);
});

test('Murch Depth Mix enforces at most one foreground spotlight, recedes smoothly, and switches cleanly to Ensemble', async () => {
  const mockCtx = createStrictMockAudioContext();
  attachMockEnv(mockCtx);

  const engine = new RingEngine(motives, {}, transitions);
  engine.setMixMode('depth');
  engine.setDensity(3);
  await engine.start();

  // Summon two motifs in succession -> only the most recent should hold foreground
  await engine.summonMotif('ex-7');
  await engine.summonMotif('pjb-d63');
  const active = engine.slots.filter((s) => !s.fadingOut);
  const fgSlots = active.filter((s) => s.depthRole === 'foreground');
  assert.equal(fgSlots.length, 1, 'Depth Mix must allow at most 1 foreground spotlight at a time');
  assert.equal(fgSlots[0].motif.id, 'pjb-d63');

  // Midground voices should be warmer/recessed compared to foreground
  const midSlot = active.find((s) => s.depthRole === 'midground');
  assert.ok(midSlot, 'expected at least one midground voice alongside foreground');
  assert.ok(midSlot.targetGain < fgSlots[0].targetGain, 'midground voice should duck below foreground');

  // Advance playback enough for spotlight cycles to finish -> foreground recedes to midground
  for (let i = 0; i < 200; i++) {
    mockCtx.advance(0.1);
    engine.tick();
    const curFg = engine.slots.filter((s) => !s.fadingOut && s.depthRole === 'foreground');
    assert.ok(curFg.length <= 1, 'never more than 1 simultaneous foreground spotlight');
  }

  // Switching to Ensemble sets all active voices to 'equal'
  engine.setMixMode('ensemble');
  for (const s of engine.slots.filter((sl) => !sl.fadingOut)) {
    assert.equal(s.depthRole, 'equal');
  }

  engine.pause();
});






