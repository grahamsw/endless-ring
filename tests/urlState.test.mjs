import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { RingEngine } from '../src/engine/ringEngine.js';
import {
  SHAREABLE_SNAPSHOT_FIELDS,
  DEVICE_LOCAL_SNAPSHOT_FIELDS,
  TRANSIENT_SNAPSHOT_FIELDS,
  extractShareableState,
  encodeUrlState,
  decodeUrlState,
  buildShareUrl,
} from '../src/ui/urlState.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const motives = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/motives.json'), 'utf8'));
const transitions = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/transitions.json'), 'utf8'));

test('URL state parity: every RingEngine.getSnapshot() field is explicitly classified in urlState.js', () => {
  const engine = new RingEngine(motives, {}, transitions);
  const snap = engine.getSnapshot();
  const classified = new Set([
    ...SHAREABLE_SNAPSHOT_FIELDS,
    ...DEVICE_LOCAL_SNAPSHOT_FIELDS,
    ...TRANSIENT_SNAPSHOT_FIELDS,
  ]);

  for (const key of Object.keys(snap)) {
    assert.ok(
      classified.has(key),
      `RingEngine.getSnapshot() field "${key}" is not classified in src/ui/urlState.js — update URL encoding/decoding or mark it device-local/transient!`
    );
  }
});

test('URL state omits defaults completely so default state produces a clean root URL', async () => {
  const engine = new RingEngine(motives, {}, transitions);
  const payload = extractShareableState({
    packId: 'ring',
    snapshot: engine.getSnapshot(),
    packDefaults: {},
  });
  assert.deepEqual(payload, {});
  const token = await encodeUrlState(payload);
  assert.equal(token, '');
  assert.equal(buildShareUrl('https://endless-ring.com/?s=v1.old', token), 'https://endless-ring.com/');
});

test('URL state round-trips compact (v1.) and deflate-raw compressed (v1z.) states accurately', async () => {
  // 1. Compact v1. state
  const compactPayload = extractShareableState({
    packId: 'stravinsky',
    snapshot: {
      journeyMode: 'psalms',
      soundPalette: 'organ',
      mixMode: 'depth',
      transitionStyle: 'dovetail',
      modulationMode: 'native',
      pedalEnabled: false,
      drama: 0.65,
      targetDensity: 3,
      tempoMultiplier: 1.15,
      dwellSeconds: 42,
      dwellVariance: 0.5,
      steeringStrength: 0.9,
      selectedFamilies: ['psalms', 'rite'],
      selectedMotifIds: ['strav-psalms-chord', 'strav-psalms-laudate'],
      slots: [
        { motifId: 'strav-psalms-chord', instrument: 'brass', locked: true, fadingOut: false },
        { motifId: 'strav-psalms-laudate', instrument: 'harp', locked: false, fadingOut: false },
      ],
    },
    packDefaults: { palette: 'bayreuth', pedalEnabled: false, modulationMode: 'native' },
  });

  const compactToken = await encodeUrlState(compactPayload);
  assert.ok(compactToken.startsWith('v1.') || compactToken.startsWith('v1z.'));
  const decoded = await decodeUrlState(compactToken);
  assert.equal(decoded.packId, 'stravinsky');
  assert.equal(decoded.journeyMode, 'psalms');
  assert.equal(decoded.soundPalette, 'organ');
  assert.equal(decoded.drama, 0.65);
  assert.equal(decoded.targetDensity, 3);
  assert.equal(decoded.tempoMultiplier, 1.15);
  assert.equal(decoded.dwellSeconds, 42);
  assert.equal(decoded.dwellVariance, 0.5);
  assert.equal(decoded.steeringStrength, 0.9);
  assert.deepEqual(decoded.selectedFamilies, ['psalms', 'rite']);
  assert.deepEqual(decoded.selectedMotifIds, ['strav-psalms-chord', 'strav-psalms-laudate']);
  assert.deepEqual(decoded.pinned, [{ motifId: 'strav-psalms-chord', instrument: 'brass' }]);

  // 2. Large custom Focus pool (50 motifs) -> automatically compresses with v1z.
  const manyMotifs = motives.slice(0, 50).map((m) => m.id);
  const bigPayload = extractShareableState({
    packId: 'ring',
    snapshot: {
      journeyMode: 'markov',
      soundPalette: 'moog',
      mixMode: 'depth',
      transitionStyle: 'dovetail',
      modulationMode: 'wagnerian',
      pedalEnabled: true,
      drama: 0.42,
      targetDensity: 2,
      tempoMultiplier: 1.0,
      dwellSeconds: 24,
      dwellVariance: 0.72,
      steeringStrength: 1.0,
      selectedFamilies: [],
      selectedMotifIds: manyMotifs,
      slots: [],
    },
  });
  const bigToken = await encodeUrlState(bigPayload);
  assert.ok(bigToken.startsWith('v1z.'), `expected compressed v1z. token for 50 motifs, got ${bigToken.slice(0, 8)}`);
  assert.ok(bigToken.length < 500, `expected compressed 50-motif token < 500 chars, got ${bigToken.length}`);
  const bigDecoded = await decodeUrlState(bigToken);
  assert.equal(bigDecoded.soundPalette, 'moog');
  assert.equal(bigDecoded.steeringStrength, 1.0);
  assert.equal(bigDecoded.selectedMotifIds.length, 50);
});

test('decodeUrlState safely ignores unknown keys, clamps out-of-range values, and rejects corrupt tokens', async () => {
  const futurePayload = { p: 'bach', v: 99, dr: -50, tp: 5.0, futureSetting: 'hello' };
  const token = `v1.${Buffer.from(JSON.stringify(futurePayload)).toString('base64url')}`;
  const decoded = await decodeUrlState(token);
  assert.equal(decoded.packId, 'bach');
  assert.equal(decoded.targetDensity, 4);
  assert.equal(decoded.drama, 0);
  assert.equal(decoded.tempoMultiplier, 1.45);
  assert.equal(decoded.futureSetting, undefined);

  assert.equal(await decodeUrlState(''), null);
  assert.equal(await decodeUrlState('v99.garbage'), null);
  assert.equal(await decodeUrlState('v1.!!!not-base64!!!'), null);
  assert.equal(await decodeUrlState('v1z.AAAA'), null);
});
