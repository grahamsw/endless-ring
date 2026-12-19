# The Endless Ring

*If you love the Ring Cycle but just wish it was longer*

**Listen live:** [endless-ring.com](https://endless-ring.com)

---

**The Endless Ring** is an infinite, generative Web Audio orchestra built from **148 leitmotifs** of Richard Wagner’s *Der Ring des Nibelungen* (*Das Rheingold*, *Die Walküre*, *Siegfried*, and *Götterdämmerung*).

A full staging of the Ring Cycle takes roughly 15 hours. The Endless Ring weaves Wagner’s motifs into a continuous, ever-evolving symphonic fabric—transposing, layering, pivoting, modulating, and breathing forever in your browser with zero audio sample downloads.

## Features

- **148 Ring Cycle Leitmotifs** (`public/data/motives.json`):
  - **23 core motifs** transcribed from Deryck Cooke’s *An Introduction to Der Ring des Nibelungen* (`Ex. 1`–`Ex. 24`)
  - **125 additional motifs** covering the full tetralogy (*Valhalla*, *Walküren*, *The Ring*, *The Curse*, *Tarnhelm*, *Siegfried’s Horn*, *Wotan’s Spear*, *Magic Sleep*, *Loge*, *Hagen*, *Siegmund*, *Sieglinde*, *Brünnhilde*, and more)
- **Three Live-Switchable Sound Palettes & Adaptive CPU Quality** (`src/engine/instruments.js`):
  - **Bayreuth Pit:** Polyphonic Web Audio orchestral voices for **Horns & Brass**, **Strings**, **Woodwinds**, and **Harp & Celesta**
  - **Switched-On Wagner (Moog):** Wendy Carlos–inspired analog synth architecture — 3 detuned oscillators (`16' / 8' / 4'`) → pre-filter `WaveShaper` tanh drive → cascaded 24dB/oct resonant lowpass ladder filter with octave contour envelope
  - **Cathedral Organ:** Additive drawbar harmonics (`16' / 8' / 4' / 2⅔'`) plus Tubular Bells
  - **Adaptive Quality (`Auto` / `Full` / `Eco (Mobile)`):** Monitors scheduler tick jitter and automatically steps down to `Eco` (trimmed oscillators, single-stage filter, thinned chords) on strained mobile devices
  - Procedural stereo **Bayreuth-inspired concert hall convolution reverb** and optional breathing **Rhine Pedal** drone
- **Generative Wagnerian Engine** (`src/engine/ringEngine.js`, `src/engine/transitions.js`):
  - **Wagnerian Markov Chain & Scene Co-Occurrence** (`public/data/transitions.json`): trained on all 37 scenes (673 motif steps, 557 unique directed transitions) across the four operas—choose **Full Ring Markov**, an individual opera (*Das Rheingold*, *Die Walküre*, *Siegfried*, *Götterdämmerung*), or **Free Atmosphere** mode
  - **Musical Transitions:** Choose **Wagnerian Pivot** (common-tone pivot modulation, phrase-end dovetailing & breath, and orchestral bridge swells) or classic **Crossfade**
  - **Multi-Family & Custom Motif Focus:** Multi-select thematic families or build a custom Focus pool (`Shift+Click` on the constellation or `+` in the catalog) with a continuous **Focus** tightness slider (`Visual` → `Gentle` → `Focused` → `Strict`)
  - Lookahead Web Audio clock running **1–4 overlapping motif voices** simultaneously with independent organic **rubato** (tempo breathing) and **dynamic swells** (*pp* → *ff*)
  - **Persistence & heavy-tailed Variation:** Control how long motifs linger on average (`6s`–`90s`) and how widely stay-times vary—allowing occasional motifs to settle in for long, hypnotic stretches while others flit past briefly
- **Interactive Leitmotif Constellation** (`src/ui/constellation.js`):
  - Dual-ring astrolabe displaying all 148 motifs grouped by thematic family (*Nature & Rhine*, *Forest & Bird*, *Gold & Gods*, *Heroic*, *Twilight & Doom*)
  - Live playback progress arcs, note ripples, hover Markov preview threads, and curved harmonic transition arcs
  - **Click any node** (or search the **148 Motifs** drawer) to summon a motif into the orchestra, swap its section live, or pin (`★`) it in the mix

## Keyboard Shortcuts

| Key | Action |
| --- | --- |
| `Space` | Play / Pause |
| `C` | Trigger a pivot / crossfade to a new motif |
| `M` | Modulate to a new key |
| `Esc` | Close the motif index drawer |

## Running Locally

Requires **Node.js 22+**.

```bash
npm install
npm test
npm run dev
```

To build and serve the production bundle locally:

```bash
npm run build
npm start
```

## Project Structure

```text
├── index.html                   # App shell and conducting console
├── public/data/
│   ├── motives.json             # 148 normalized polyphonic Ring leitmotifs
│   └── transitions.json         # 37-scene Wagnerian Markov graph & co-occurrence matrix
├── src/
│   ├── main.js                  # UI controller, catalog search, and telemetry
│   ├── engine/
│   │   ├── instruments.js       # Web Audio palettes (Bayreuth, Moog, Organ), reverb, Rhine pedal
│   │   ├── transitions.js       # Common-tone pivot modulation, dovetailing, bridge chords
│   │   └── ringEngine.js        # Generative scheduler, Markov/Focus selection, adaptive quality
│   ├── ui/
│   │   └── constellation.js     # Interactive dual-ring HTML5 Canvas astrolabe
│   └── styles/
│       └── main.css             # Bayreuth burnished gold & obsidian design system
├── tests/
│   ├── data.test.mjs            # Motif & transition graph integrity tests
│   └── engine.test.mjs          # Strict MockAudioContext, palette, pivot & stall-monitor tests
├── scripts/
│   ├── convert_motives.py       # SuperCollider (.scd) -> JSON converter
│   ├── import_billam_motives.py # Muscript archive -> JSON importer & merger
│   └── build_transitions.py     # 37-scene Markov & co-occurrence builder
├── docs/CONTINUATION.md         # Architecture & roadmap guide for contributors
└── server.mjs                   # Zero-dependency Node.js static file server
```

## Credits & Sources

- **Richard Wagner** — *Der Ring des Nibelungen* (1848–1874, public domain)
- **Deryck Cooke** — Leitmotif numbering and taxonomy (*An Introduction to Der Ring des Nibelungen*) for the 23 hand-transcribed core motifs
- **Peter Billam** — Public `muscript` transcriptions and Ring leitmotif cross-references from [The Leitmotifs of Wagner’s Ring](https://peterbillam.gitlab.io/pjb_compositions/wagner/index.html)
