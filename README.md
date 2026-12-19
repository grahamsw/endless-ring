# The Endless Ring

*If you love the Ring Cycle but just wish it was longer*

**Listen live:** [endless-ring.cloud.run](https://endless-ring.cloud.run)

---

**The Endless Ring** is an infinite, generative Web Audio orchestra built from **148 leitmotifs** of Richard Wagner’s *Der Ring des Nibelungen* (*Das Rheingold*, *Die Walküre*, *Siegfried*, and *Götterdämmerung*).

A full staging of the Ring Cycle takes roughly 15 hours. The Endless Ring weaves Wagner’s motifs into a continuous, ever-evolving symphonic fabric—transposing, layering, crossfading, modulating, and breathing forever in your browser with zero audio sample downloads.

## Features

- **148 Ring Cycle Leitmotifs** (`public/data/motives.json`):
  - **23 core motifs** transcribed from Deryck Cooke’s *An Introduction to Der Ring des Nibelungen* (`Ex. 1`–`Ex. 24`)
  - **125 additional motifs** covering the full tetralogy (*Valhalla*, *Walküren*, *The Ring*, *The Curse*, *Tarnhelm*, *Siegfried’s Horn*, *Wotan’s Spear*, *Magic Sleep*, *Loge*, *Hagen*, *Siegmund*, *Sieglinde*, *Brünnhilde*, and more)
- **Pure Web Audio Orchestral Synthesis** (`src/engine/instruments.js`):
  - Handcrafted polyphonic voices for **Horns & Brass**, **Strings**, **Woodwinds**, and **Harp & Celesta**
  - Procedural stereo **Bayreuth-inspired concert hall convolution reverb**
  - Optional breathing **Rhine Pedal** (a deep tonic/fifth contrabass drone inspired by the opening of *Das Rheingold*)
- **Generative Wagnerian Engine** (`src/engine/ringEngine.js`):
  - **Wagnerian Markov Chain & Scene Co-Occurrence** (`public/data/transitions.json`): trained on all 37 scenes (673 motif steps, 557 unique directed transitions) across the four operas—choose **Full Ring Markov**, an individual opera (*Das Rheingold*, *Die Walküre*, *Siegfried*, *Götterdämmerung*), or **Free Atmosphere** mode; simultaneous counter-voices bias toward motifs that share a scene in Wagner’s score
  - Lookahead Web Audio clock running **1–4 overlapping motif voices** simultaneously
  - Automatic harmonic transposition into a shared tonal center with **Wagnerian chromatic-mediant key drift** (major/minor thirds), Circle of Fifths, or Locked Key modes
  - Independent organic **rubato** (tempo breathing) and **dynamic swells** (*pp* → *ff*)
  - **Persistence & heavy-tailed Variation**: control how long motifs linger on average (`6s`–`90s`) and how widely stay-times vary—allowing occasional motifs to settle in for long, hypnotic stretches while others flit past briefly
- **Interactive Leitmotif Constellation** (`src/ui/constellation.js`):
  - Dual-ring astrolabe displaying all 148 motifs grouped by thematic family (*Nature & Rhine*, *Forest & Bird*, *Gold & Gods*, *Heroic*, *Twilight & Doom*)
  - Live playback progress arcs, note ripples, and curved harmonic/crossfade threads
  - **Click any node** (or search the **148 Motifs** drawer) to summon a motif into the orchestra, swap its orchestral section live, or pin (`★`) it in the mix

## Keyboard Shortcuts

| Key | Action |
| --- | --- |
| `Space` | Play / Pause |
| `C` | Trigger a crossfade to a new motif |
| `M` | Modulate to a new key |
| `Esc` | Close the motif index drawer |

## Running Locally

Requires **Node.js 22+**.

```bash
npm install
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
├── public/data/motives.json     # 148 normalized polyphonic Ring leitmotifs
├── src/
│   ├── main.js                  # UI controller, catalog search, and telemetry
│   ├── engine/
│   │   ├── instruments.js       # Web Audio orchestral voices, hall reverb, Rhine pedal
│   │   └── ringEngine.js        # Generative scheduler, transposition, drift, crossfading
│   ├── ui/
│   │   └── constellation.js     # Interactive dual-ring HTML5 Canvas astrolabe
│   └── styles/
│       └── main.css             # Bayreuth burnished gold & obsidian design system
├── scripts/
│   ├── convert_motives.py       # SuperCollider (.scd) -> JSON converter
│   └── import_billam_motives.py # Muscript archive -> JSON importer & merger
└── server.mjs                   # Zero-dependency Node.js static file server
```

## Credits & Sources

- **Richard Wagner** — *Der Ring des Nibelungen* (1848–1874, public domain)
- **Deryck Cooke** — Leitmotif numbering and taxonomy (*An Introduction to Der Ring des Nibelungen*) for the 23 hand-transcribed core motifs
- **Peter Billam** — Public `muscript` transcriptions and Ring leitmotif cross-references from [The Leitmotifs of Wagner’s Ring](https://peterbillam.gitlab.io/pjb_compositions/wagner/index.html)
