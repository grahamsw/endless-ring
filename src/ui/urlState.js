/**
 * Versioned, compact, optionally deflate-raw compressed URL state codec for The Endless Ring.
 *
 * Token formats (stored in `?s=<token>`):
 * - `v1.<base64url(utf8(json))>`             — compact JSON for short states (< 180 chars)
 * - `v1z.<base64url(deflate-raw(json))>`     — native CompressionStream for large Focus pools
 *
 * Parity contract: every controllable snapshot field in RingEngine.getSnapshot()
 * must appear in either SHAREABLE_SNAPSHOT_FIELDS, DEVICE_LOCAL_SNAPSHOT_FIELDS,
 * or TRANSIENT_SNAPSHOT_FIELDS (verified by tests/urlState.test.mjs).
 */

import { INSTRUMENTS, PALETTES } from '../engine/instruments.js';

export const SHAREABLE_SNAPSHOT_FIELDS = [
  'journeyMode',
  'transitionStyle',
  'mixMode',
  'soundPalette',
  'selectedFamilies',
  'selectedMotifIds',
  'steeringStrength',
  'drama',
  'targetDensity',
  'tempoMultiplier',
  'dwellSeconds',
  'dwellVariance',
  'modulationMode',
  'pedalEnabled',
];

// Intentionally omitted from shared URLs so a link shared from a phone still plays at desktop quality/volume
export const DEVICE_LOCAL_SNAPSHOT_FIELDS = [
  'qualityMode',
  'effectiveQuality',
  'autoDowngraded',
];

// Live runtime telemetry / ephemeral playback state (pinned slots are encoded via `pin`)
export const TRANSIENT_SNAPSHOT_FIELDS = [
  'isPlaying',
  'elapsedSeconds',
  'targetPitch',
  'keyName',
  'currentBpm',
  'dynamicMark',
  'dynamicLevel',
  'slots',
];

const ENGINE_DEFAULTS = {
  packId: 'ring',
  journeyMode: 'markov',
  transitionStyle: 'dovetail',
  mixMode: 'depth',
  soundPalette: 'bayreuth',
  modulationMode: 'wagnerian',
  pedalEnabled: true,
  drama: 0.42,
  targetDensity: 2,
  tempoMultiplier: 1.0,
  dwellSeconds: 24,
  dwellVariance: 0.72,
  steeringStrength: 0.75,
};

const VALID_TRANSITIONS = new Set(['dovetail', 'crossfade']);
const VALID_MIX_MODES = new Set(['depth', 'ensemble']);
const VALID_MOD_MODES = new Set(['wagnerian', 'fifths', 'locked', 'native']);
const VALID_PALETTES = new Set(PALETTES);
const VALID_INSTRUMENTS = new Set(INSTRUMENTS);

const COMPRESS_THRESHOLD = 180;

function clamp(v, min, max) {
  return Math.max(min, Math.min(max, v));
}

function toBase64Url(bytes) {
  let binary = '';
  for (let i = 0; i < bytes.length; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function fromBase64Url(str) {
  const padded = str.replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((str.length + 3) % 4);
  const binary = atob(padded);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes;
}

async function compressDeflateRaw(bytes) {
  if (typeof CompressionStream !== 'function') return null;
  const stream = new Blob([bytes]).stream().pipeThrough(new CompressionStream('deflate-raw'));
  const buf = await new Response(stream).arrayBuffer();
  return new Uint8Array(buf);
}

async function decompressDeflateRaw(bytes) {
  if (typeof DecompressionStream !== 'function') return null;
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
  const buf = await new Response(stream).arrayBuffer();
  return new Uint8Array(buf);
}

/**
 * Extracts a minimal, default-omitted payload from the active pack + engine snapshot.
 */
export function extractShareableState({ packId = 'ring', snapshot, packDefaults = {} } = {}) {
  if (!snapshot) return {};
  const defaults = {
    ...ENGINE_DEFAULTS,
    journeyMode: packDefaults.journeyMode || ENGINE_DEFAULTS.journeyMode,
    transitionStyle: packDefaults.transitionStyle || ENGINE_DEFAULTS.transitionStyle,
    mixMode: packDefaults.mixMode || ENGINE_DEFAULTS.mixMode,
    soundPalette: packDefaults.palette || ENGINE_DEFAULTS.soundPalette,
    modulationMode: packDefaults.modulationMode || ENGINE_DEFAULTS.modulationMode,
    pedalEnabled: typeof packDefaults.pedalEnabled === 'boolean' ? packDefaults.pedalEnabled : ENGINE_DEFAULTS.pedalEnabled,
  };

  const out = {};
  if (packId && packId !== 'ring') out.p = packId;
  if (snapshot.journeyMode && snapshot.journeyMode !== defaults.journeyMode) out.j = snapshot.journeyMode;
  if (snapshot.soundPalette && snapshot.soundPalette !== defaults.soundPalette) out.pal = snapshot.soundPalette;
  if (snapshot.mixMode && snapshot.mixMode !== defaults.mixMode) out.mix = snapshot.mixMode;
  if (snapshot.transitionStyle && snapshot.transitionStyle !== defaults.transitionStyle) out.tr = snapshot.transitionStyle;
  if (snapshot.modulationMode && snapshot.modulationMode !== defaults.modulationMode) out.mod = snapshot.modulationMode;
  if (typeof snapshot.pedalEnabled === 'boolean' && snapshot.pedalEnabled !== defaults.pedalEnabled) {
    out.ped = snapshot.pedalEnabled ? 1 : 0;
  }

  const dramaPct = Math.round((snapshot.drama ?? defaults.drama) * 100);
  if (dramaPct !== Math.round(defaults.drama * 100)) out.dr = dramaPct;

  const voices = Math.round(snapshot.targetDensity ?? defaults.targetDensity);
  if (voices !== defaults.targetDensity) out.v = voices;

  const tempo = Number((snapshot.tempoMultiplier ?? defaults.tempoMultiplier).toFixed(2));
  if (Math.abs(tempo - defaults.tempoMultiplier) >= 0.01) out.tp = tempo;

  const dwell = Math.round(snapshot.dwellSeconds ?? defaults.dwellSeconds);
  if (dwell !== defaults.dwellSeconds) out.dw = dwell;

  const varPct = Math.round((snapshot.dwellVariance ?? defaults.dwellVariance) * 100);
  if (varPct !== Math.round(defaults.dwellVariance * 100)) out.va = varPct;

  const steerPct = Math.round((snapshot.steeringStrength ?? defaults.steeringStrength) * 100);
  if (steerPct !== Math.round(defaults.steeringStrength * 100)) out.st = steerPct;

  const families = [...(snapshot.selectedFamilies || [])].sort();
  if (families.length > 0) out.f = families;

  const motifIds = [...(snapshot.selectedMotifIds || [])].sort();
  if (motifIds.length > 0) out.m = motifIds;

  const pinned = (snapshot.slots || [])
    .filter((s) => s.locked && !s.fadingOut && s.motifId)
    .map((s) => [s.motifId, s.instrument]);
  if (pinned.length > 0) out.pin = pinned;

  return out;
}

/**
 * Encodes a compact state object into a URL-safe token (`v1.` or `v1z.`).
 * Returns empty string if state is completely default.
 */
export async function encodeUrlState(payload) {
  if (!payload || Object.keys(payload).length === 0) return '';
  const json = JSON.stringify(payload);
  const rawBytes = new TextEncoder().encode(json);
  const plainToken = `v1.${toBase64Url(rawBytes)}`;

  if (json.length >= COMPRESS_THRESHOLD) {
    try {
      const compressed = await compressDeflateRaw(rawBytes);
      if (compressed && compressed.length < rawBytes.length) {
        const compToken = `v1z.${toBase64Url(compressed)}`;
        if (compToken.length < plainToken.length) {
          return compToken;
        }
      }
    } catch {
      // Fall back to uncompressed v1 token
    }
  }
  return plainToken;
}

/**
 * Decodes and validates a `v1.` or `v1z.` token into a normalized partial state object.
 * Unknown keys are ignored and out-of-range values are clamped; returns null on invalid input.
 */
export async function decodeUrlState(token) {
  if (!token || typeof token !== 'string') return null;
  let bytes;
  try {
    if (token.startsWith('v1.')) {
      bytes = fromBase64Url(token.slice(3));
    } else if (token.startsWith('v1z.')) {
      const compressed = fromBase64Url(token.slice(4));
      bytes = await decompressDeflateRaw(compressed);
      if (!bytes) return null;
    } else {
      return null;
    }
    const raw = JSON.parse(new TextDecoder().decode(bytes));
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return null;

    const state = {};
    if (typeof raw.p === 'string' && /^[a-z0-9_-]{1,32}$/i.test(raw.p)) state.packId = raw.p;
    if (typeof raw.j === 'string' && /^[a-z0-9_-]{1,32}$/i.test(raw.j)) state.journeyMode = raw.j;
    if (typeof raw.pal === 'string' && VALID_PALETTES.has(raw.pal)) state.soundPalette = raw.pal;
    if (typeof raw.mix === 'string' && VALID_MIX_MODES.has(raw.mix)) state.mixMode = raw.mix;
    if (typeof raw.tr === 'string' && VALID_TRANSITIONS.has(raw.tr)) state.transitionStyle = raw.tr;
    if (typeof raw.mod === 'string' && VALID_MOD_MODES.has(raw.mod)) state.modulationMode = raw.mod;
    if (raw.ped === 0 || raw.ped === 1 || typeof raw.ped === 'boolean') state.pedalEnabled = Boolean(raw.ped);

    if (Number.isFinite(raw.dr)) state.drama = clamp(raw.dr, 0, 100) / 100;
    if (Number.isFinite(raw.v)) state.targetDensity = Math.round(clamp(raw.v, 1, 4));
    if (Number.isFinite(raw.tp)) state.tempoMultiplier = Number(clamp(raw.tp, 0.55, 1.45).toFixed(2));
    if (Number.isFinite(raw.dw)) state.dwellSeconds = Math.round(clamp(raw.dw, 6, 90));
    if (Number.isFinite(raw.va)) state.dwellVariance = clamp(raw.va, 0, 100) / 100;
    if (Number.isFinite(raw.st)) state.steeringStrength = clamp(raw.st, 0, 100) / 100;

    if (Array.isArray(raw.f)) {
      state.selectedFamilies = raw.f.filter((x) => typeof x === 'string' && x.length <= 40);
    }
    if (Array.isArray(raw.m)) {
      state.selectedMotifIds = raw.m.filter((x) => typeof x === 'string' && x.length <= 64);
    }
    if (Array.isArray(raw.pin)) {
      state.pinned = raw.pin
        .filter((item) => Array.isArray(item) && typeof item[0] === 'string')
        .map(([motifId, inst]) => ({
          motifId,
          instrument: VALID_INSTRUMENTS.has(inst) ? inst : null,
        }))
        .slice(0, 4);
    }

    return state;
  } catch {
    return null;
  }
}

export function getUrlStateToken(search = globalThis.window?.location?.search || '') {
  try {
    const params = new URLSearchParams(search);
    return params.get('s') || '';
  } catch {
    return '';
  }
}

export function buildShareUrl(baseHref, token) {
  const url = new URL(baseHref);
  if (token) {
    url.searchParams.set('s', token);
  } else {
    url.searchParams.delete('s');
  }
  return url.toString();
}
