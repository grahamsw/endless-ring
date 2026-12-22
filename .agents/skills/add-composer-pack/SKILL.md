---
name: add-composer-pack
description: >-
  Use this skill when adding or expanding a composer motif pack in The Endless Ring
  (public/data/packs/<id>/), including authoring motifs, building meter-matched
  transition graphs, registering the pack manifest, and adding regression tests.
---

# Adding or Expanding a Composer Pack

Follow these steps to add a new public-domain composer pack or expand an existing one cleanly.

## 1. Verify Public-Domain Status
- Confirm all included works are in the US public domain (pre-1931 publications as of 2026, or composers deceased > 95 years ago). Note any copyright boundaries before transcribing.

## 2. Author Motifs via a Readable Python Builder Script
- Create or update `scripts/build_<pack>_pack.py` (or a Humdrum `**kern` corpus importer like `scripts/import_bach_corpus.py` when open-source GitHub corpora exist).
- Author notes using human-readable pitch tokens (`'C4'`, `'Eb3'`, chords `['E2', 'B2', 'G4']`) and beat durations rather than raw MIDI integers so scores stay debuggable and easy to audit.
- Enforce MIDI pitch bounds `[21..108]`, positive durations `<= 64` beats, and `totalBeats >= 1`.
- Target **50–60+ motifs** for a rich, non-repetitive listening experience, split into a dual-ring Constellation:
  - `ring: "inner"` for ~20–25 signature, instantly recognizable themes
  - `ring: "outer"` for deeper cuts and companion movements

## 3. Build a Meter-Matched Transition & Co-Occurrence Graph
- Compute `meterGroup` (`duple`, `triple`, `compound`) and `rhythmicDensity` (`events / totalBeats`) for every motif.
- **`cooccurrence` (simultaneous layering):** Strictly match `meterGroup` (100% of edges) so 2/4 and 3/4 never collide simultaneously, and reward contrasting rhythmic density (species counterpoint) plus distinct default instruments.
- **`full` transitions:** Combine curated work/movement arcs with strong same-meter affinity and sparse cross-meter gateways (handled via clean phrase-end breaths in `RingEngine.handoffSlot`).
- Build per-journey subgraphs in `transitions.operas` matching the `journeys` list in `pack.json`.

## 4. Configure `pack.json` Defaults & Register in `index.json`
- Set musical defaults tailored to the composer:
  - `palette`: `'bayreuth'` (orchestral/Romantic/Impressionist) or `'organ'` / `'moog'` (Baroque)
  - `mixMode`: `'depth'` (Walter Murch sparse spotlight for orchestral/ballet/impressionist) or `'ensemble'` (equal voices for strict counterpoint)
  - `modulationMode`: `'wagnerian'` (3rds), `'fifths'` (Baroque), or `'native'` (polytonal/atonal)
  - `pedalEnabled` and a composer-appropriate `pedalLabel` (e.g., `Naturlaut Pedal`, `Organ Pedal`, `Sea & Bell Pedal`)
- Register or update the pack entry in `public/data/packs/index.json`.

## 5. Validate with Regression Tests & Build
- Add pack assertions in `tests/data.test.mjs` verifying:
  - Pack is listed in `public/data/packs/index.json`
  - Expected motif count, signature theme IDs, valid MIDI ranges, zero dangling transition refs/self-loops
  - 100% of `cooccurrence` edges match `meterGroup`
- Run `npm test && npm run build` and verify all tests pass with zero warnings.
