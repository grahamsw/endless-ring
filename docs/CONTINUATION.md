# The Endless Ring — Continuation & Context Guide

> **For new sessions / contributors:** Read this file first to pick up seamlessly where the previous session left off.

## 1. Project Overview

**The Endless Ring** (*If you love the Ring Cycle but just wish it was longer*) is a public, zero-dependency-audio generative Web Audio orchestra built from **148 leitmotifs** of Richard Wagner’s *Der Ring des Nibelungen*.

* **Repository:** `https://github.com/grahamsw/endless-ring` (public)
* **Primary Live Site (Firebase Hosting, auto-deployed on merge to `main`):** `https://endless-ring.web.app`
* **Original Cloud Run preview:** `https://endless-ring.cloud.run`

---

## 2. Agreed Engineering Workflow & Rules

1. **Issue-First Cadence:**
   * For every new feature or non-trivial change, **create a GitHub Issue first** and wait for the owner (`grahamsw`) to approve it.
   * Once approved, create a feature branch from `main` (e.g. `issue-7-musical-transitions`), implement with tests, verify `npm test && npm run build`, and open a **Pull Request** referencing `Closes #<N>`.
   * **`main` is branch-protected**: direct pushes and force-pushes are blocked, PRs are required, and the `test-and-build` CI check must pass before merging.
2. **Auto-Deploy & Security Invariants:**
   * Merging a PR into `main` automatically runs `.github/workflows/deploy-firebase.yml` (tests → Vite build → deploy to Firebase Hosting `live`).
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
│   ├── main.js                          # UI controller, catalog search, keyboard shortcuts
│   ├── engine/
│   │   ├── instruments.js               # Pure Web Audio synthesis (brass/strings/woodwinds/harp),
│   │   │                                # procedural Bayreuth hall reverb, Rhine Pedal drone
│   │   └── ringEngine.js                # Lookahead scheduler, transposition, Wagnerian Markov
│   │                                    # & co-occurrence selection, Persistence/Variation timing
│   ├── ui/
│   │   └── constellation.js             # Dual-ring HTML5 Canvas astrolabe + hover Markov threads
│   └── styles/
│       └── main.css                     # Bayreuth burnished gold & obsidian design system
├── tests/
│   ├── data.test.mjs                    # motives.json & transitions.json integrity + parser regressions
│   └── engine.test.mjs                  # Strict MockAudioContext Web Audio safety & slot lifecycle tests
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

## 4. Current Roadmap (Prioritized Open Issues)

Work through these in priority order (waiting for owner approval before branching each):

1. **Issue #7 — Musical transitions (Priority 1):** Common-tone / pivot-note modulation, phrase-end dovetailing & breath, and optional orchestral bridge swells.
2. **Issue #8 — Multi-family & custom motif steering (Priority 2):** Multi-select thematic families, optional individual motif pool selection, and a continuous **Focus / Steering** tightness slider (`0%` visual-only → `50%` bias → `100%` strict).
3. **Issue #9 — Sound Palettes: "Switched-On Wagner" (Priority 3):** Wendy Carlos / Moog-inspired analog synth palette + Cathedral Organ & Bells palette, live-switchable in the conducting console.
4. **Issue #10 — Pluggable Motif & Transition Packs (Priority 4):** Generalize the loader & UI metadata so any collection of themes/motifs and transition graphs can be swapped into the engine.

---

## 5. Local Commands

```bash
npm install      # Install Vite (sole devDependency)
npm test         # Run node:test regression suite (8 tests, <300ms)
npm run dev      # Start Vite dev server on :5173
npm run build    # Build production bundle into dist/
npm start        # Serve dist/ locally on :8080 via server.mjs
```
