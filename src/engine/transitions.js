/**
 * Pure musical transition helpers for The Endless Ring:
 * - Common-tone / pivot-note modulation between outgoing and incoming motifs
 * - Wagnerian bridge chord voicing (chromatic mediant / passing swell)
 *
 * Kept pure and side-effect-free for clarity and direct unit testing.
 */

/**
 * Returns the sounding MIDI pitches of the final event in a motif (shifted by semitoneShift).
 */
export function getFinalPitches(motif, semitoneShift = 0) {
  let latestBeat = -1;
  let pitches = [];

  for (const part of motif.parts || []) {
    for (const ev of part.events || []) {
      const endBeat = ev.beat + ev.dur;
      if (endBeat > latestBeat) {
        latestBeat = endBeat;
        pitches = ev.midi.map((m) => m + semitoneShift);
      } else if (Math.abs(endBeat - latestBeat) < 0.05) {
        pitches = pitches.concat(ev.midi.map((m) => m + semitoneShift));
      }
    }
  }

  return [...new Set(pitches)].sort((a, b) => a - b);
}

/**
 * Returns the raw (unshifted) MIDI pitches of the opening event in a motif.
 */
export function getOpeningPitches(motif) {
  let earliestBeat = Infinity;
  let pitches = [];

  for (const part of motif.parts || []) {
    for (const ev of part.events || []) {
      if (ev.beat < earliestBeat) {
        earliestBeat = ev.beat;
        pitches = [...ev.midi];
      } else if (Math.abs(ev.beat - earliestBeat) < 0.05) {
        pitches = pitches.concat(ev.midi);
      }
    }
  }

  return [...new Set(pitches)].sort((a, b) => a - b);
}

/**
 * Computes a musically smooth targetPitch (0..11) for `nextMotif` that pivots on
 * a common tone (or smooth Wagnerian 3rd/5th) with `outgoingMotif`'s final harmony.
 *
 * Returns { targetPitch, pivotPitchClass, interval, isPivotModulation }.
 */
export function computePivotKey({
  outgoingMotif,
  outgoingShift = 0,
  nextMotif,
  currentTargetPitch = 3,
  modulationMode = 'wagnerian',
  preferModulate = false,
}) {
  const outPitches = outgoingMotif ? getFinalPitches(outgoingMotif, outgoingShift) : [];
  const inPitches = nextMotif ? getOpeningPitches(nextMotif) : [];

  if (modulationMode === 'locked' || modulationMode === 'native' || outPitches.length === 0 || inPitches.length === 0) {
    return {
      targetPitch: currentTargetPitch,
      pivotPitchClass: outPitches.length ? ((outPitches[0] % 12) + 12) % 12 : currentTargetPitch,
      interval: 0,
      isPivotModulation: false,
    };
  }

  const outClasses = new Set(outPitches.map((p) => ((p % 12) + 12) % 12));
  const inAnchor = inPitches[inPitches.length - 1]; // melody / top opening pitch
  const inAnchorClass = ((inAnchor % 12) + 12) % 12;

  // Allowed key steps from currentTargetPitch depending on modulation mode
  const wagnerianSteps = new Set([0, 3, 4, 5, 7, 8, 9]);
  const fifthsSteps = new Set([0, 5, 7]);
  const allowedSteps = modulationMode === 'fifths' ? fifthsSteps : wagnerianSteps;

  let best = null;
  let bestScore = -Infinity;

  for (let candPitch = 0; candPitch < 12; candPitch++) {
    const keyStep = ((candPitch - currentTargetPitch) % 12 + 12) % 12;
    if (!allowedSteps.has(keyStep)) continue;

    // Where does the incoming motif's opening pitch land under candPitch?
    const shift = ((candPitch - nextMotif.transpose) % 12 + 12) % 12;
    const landedClass = (inAnchorClass + shift) % 12;

    // Measure closest interval to any outgoing final pitch class
    let bestInterval = 6;
    let matchedClass = landedClass;
    for (const oc of outClasses) {
      const diff = Math.abs(landedClass - oc);
      const dist = Math.min(diff, 12 - diff);
      if (dist < bestInterval) {
        bestInterval = dist;
        matchedClass = oc;
      }
    }

    // Score: strongly reward exact common-tone (dist=0), then 3rds/5ths (3,4,5)
    let score = 0;
    if (bestInterval === 0) score += 10;
    else if (bestInterval === 3 || bestInterval === 4) score += 6;
    else if (bestInterval === 5) score += 5;
    else if (bestInterval === 2) score += 2;
    else score -= 2;

    // Favor gentle modulation when preferModulate is true; otherwise favor stability
    if (preferModulate) {
      if (keyStep !== 0) score += 3.5;
      // Chromatic mediants (+3, +4, -3, -4) are signature Wagner
      if (keyStep === 3 || keyStep === 4 || keyStep === 8 || keyStep === 9) score += 1.5;
    } else if (keyStep === 0) {
      score += 2.5;
    }

    if (score > bestScore) {
      bestScore = score;
      best = {
        targetPitch: candPitch,
        pivotPitchClass: matchedClass,
        interval: bestInterval,
        isPivotModulation: candPitch !== currentTargetPitch,
      };
    }
  }

  return (
    best || {
      targetPitch: currentTargetPitch,
      pivotPitchClass: currentTargetPitch,
      interval: 0,
      isPivotModulation: false,
    }
  );
}

/**
 * Builds a lush 4-note orchestral bridge chord voiced in warm mid-low register
 * (MIDI 43..67) connecting the pivot pitch into the incoming tonal center.
 */
export function buildBridgeChord(pivotPitchClass, targetPitch, drama = 0.45) {
  const root = 48 + ((targetPitch % 12) + 12) % 12; // C3..B3
  const bass = root - 12; // C2..B2
  // Minor/half-diminished color when drama is high, warm major/add9 when pastoral
  const third = drama > 0.6 ? root + 3 : root + 4;
  const fifth = drama > 0.78 ? root + 6 : root + 7; // subtle Tristan tritone tension at high doom
  const pivotVoice = 60 + ((pivotPitchClass % 12) + 12) % 12;

  return [...new Set([bass, root, third, fifth, pivotVoice])]
    .map((m) => Math.max(36, Math.min(72, m)))
    .sort((a, b) => a - b);
}
