# The Endless Ring — Continuation & Context Guide

> **For new sessions / contributors:** Read this file first to pick up seamlessly where the previous session left off.

## 1. Project Overview

**The Endless Ring** (*If you love the Ring Cycle but just wish it was longer*) is a public, zero-dependency-audio generative Web Audio orchestra built from **148 leitmotifs** of Richard Wagner’s *Der Ring des Nibelungen*.

* **Repository:** `https://github.com/grahamsw/endless-ring` (public)
* **Primary Live Site (Firebase Hosting, auto-deployed on merge to `main`):** `https://endless-ring.com` (also reachable at `https://endless-ring.web.app`)
* **Original Cloud Run preview:** `https://endless-ring.cloud.run`

---

## 2. Agreed Engineering Workflow & Rules

1. **Issue-First Cadence:**
   * For every new feature or non-trivial change, **create a GitHub Issue first** and wait for the owner (`grahamsw`) to approve it.
   * Once approved, create a feature branch from `main` (e.g. `issue-10-motif-packs`), implement with tests, verify `npm test && npm run build`, and open a **Pull Request** referencing `Closes #<N>`.
   * **`main` is branch-protected**: direct pushes and force-pushes are blocked, PRs are required, and the `test-and-build` CI check must pass before merging.
2. **Auto-Deploy & Security Invariants:**
   * Merging a PR into `main` automatically runs `.github/workflows/deploy-firebase.yml` (tests → Vite build → deploy to Firebase Hosting `live` at `https://endless-ring.com`).
   * **Zero secrets, zero GCP/Firebase project IDs, and zero account details** may ever be committed to this public repository. All deployment credentials live exclusively in GitHub Repository Secrets (`FIREBASE_SERVICE_ACCOUNT`, `FIREBASE_PROJECT_ID`).
3. **Engineering Philosophy:**
   * **Debuggable first** (*"better to be wrong and fixable than right and immovable"*).
   * **Regression tests for every bug fixed** and key invariants—using Node 22’s built-in `node:test` runner (`npm test`, zero extra test dependencies).

---

## 3. Architecture & File Map

```text
├── index.html                           # App shell, conducting bar, motif index drawer
├── firebase.json                        # Generic Firebase Hosting config (no project ID)
├── .github/workflows/
│   ├── ci.yml                           # PR & main: npm ci -> npm test -> npm run build
│   └── deploy-firebase.yml              # main push & dispatch: test -> build -> Firebase live
├── public/data/
│   ├── motives.json                     # 148 normalized polyphonic Ring leitmotifs
│   └── transitions.json                 # 37-scene Wagnerian Markov graph + co-occurrence matrix
├── src/
│   ├── main.js                          # UI controller, catalog search, Focus pool, keyboard shortcuts
│   ├── engine/
│   │   ├── instruments.js               # Pure Web Audio palettes (Bayreuth, Moog, Organ),
│   │   │                                # Full/Eco quality scaling, Bayreuth hall reverb, Rhine Pedal
│   │   ├── transitions.js               # Common-tone pivot modulation, dovetailing, bridge chords
│   │   └── ringEngine.js                # Lookahead scheduler, transposition, Wagnerian Markov
│   │                                    # & Focus steering, Persistence/Variation, stall monitor
│   ├── ui/
│   │   └── constellation.js             # Dual-ring HTML5 Canvas astrolabe + hover Markov threads
│   └── styles/
│       └── main.css                     # Bayreuth burnished gold & obsidian design system
├── tests/
│   ├── data.test.mjs                    # motives.json & transitions.json integrity + parser regressions
│   └── engine.test.mjs                  # Strict MockAudioContext Web Audio, palette, pivot & stall tests
├── scripts/
│   ├── convert_motives.py               # SuperCollider (.scd) -> JSON converter (23 Cooke motifs)
│   ├── import_billam_motives.py         # Muscript -> JSON importer (125 Billam motifs)
│   └── build_transitions.py             # 37-scene Markov & co-occurrence builder
└── server.mjs                           # Zero-dependency Node.js static server for local preview
```

### Key Musical Data Details
* **148 motifs total:**
  * **23 core motifs** (`ex-1`–`ex-24`, skipping `ex-9`) hand-transcribed from Deryck Cooke’s Ring analysis (inner ring of Constellation).
  * **125 motifs** (`pjb-*`) imported from Peter Billam’s public `muscript` archive (outer ring of Constellation).
* **37 Ring scenes (`transitions.json`):** 673 sequential motif steps, 557 unique directed transitions across 108 connected motifs, plus per-opera subgraphs (*Das Rheingold*, *Die Walküre*, *Siegfried*, *Götterdämmerung*) and a symmetric scene co-occurrence matrix.

---

## 4. Roadmap Status

### Completed
* **Issue #7 (PR #12):** Musical transitions — common-tone pivot modulation, phrase-end dovetailing & breath, and orchestral bridge swells.
* **Issue #8 (PR #13 & PR #14):** Multi-family & custom individual motif Focus pool with continuous tightness slider (`Visual` → `Strict`), plus dynamic `Pivot`/`Crossfade` button label.
* **Issue #9 (PR #15):** Sound Palettes (*Switched-On Wagner* Moog analog synth & *Cathedral Organ*) + Adaptive CPU Quality (`Auto` / `Full` / `Eco (Mobile)`) with automatic stall detection.

### Open Issues
1. **Issue #10 — Pluggable Motif & Transition Packs:** Generalize the loader & UI metadata so any collection of themes/motifs and transition graphs can be swapped into the engine.

---

## 5. Local Commands

```bash
npm install      # Install Vite (sole devDependency)
npm test         # Run node:test regression suite (15 tests, <400ms)
npm run dev      # Start Vite dev server on :5173
npm run build    # Build production bundle into dist/
npm start        # Serve dist/ locally on :8080 via server.mjs
```
