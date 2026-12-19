import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { RingEngine } from '../src/engine/ringEngine.js';
import { INSTRUMENTS, playOrchestralNote } from '../src/engine/instruments.js';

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
