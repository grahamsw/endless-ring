# The Endless Ring — Workspace Rules

## 1. Issue-First, Branch-Protected Workflow
- Never push directly to `main` (`main` is branch-protected and requires `test-and-build` CI).
- For every feature or non-trivial change:
  1. Create a GitHub Issue on `grahamsw/endless-ring` and wait for owner (`grahamsw`) approval.
  2. Branch from `origin/main` (e.g., `issue-<N>-short-slug`).
  3. Run `npm test && npm run build` locally before pushing.
  4. Open a Pull Request referencing `Closes #<N>`. Merging to `main` auto-deploys to `https://endless-ring.com` via `.github/workflows/deploy-firebase.yml`.

## 2. Public Repository Security
- Never commit secrets, GCP/Firebase project IDs, service account keys, or private account details to this public repository.
- Keep `firebase.json` generic; deployment credentials live exclusively in GitHub Repository Secrets (`FIREBASE_PROJECT_ID`, `FIREBASE_SERVICE_ACCOUNT`).

## 3. Engineering & Testing Philosophy
- **Debuggability first:** Prefer clear, small, inspectable code over clever abstractions (*"better to be wrong and fixable than right and immovable"*).
- **Zero-bloat tests:** Add a regression test for every bug fixed and every core invariant using Node 22's built-in `node:test` runner (`npm test`, `tests/*.test.mjs`). Do not add external test frameworks or heavy audio libraries.
- **Markdown String Resources (`content/strings.md`):** Keep all user-facing UI labels, composer titles/taglines/CTAs, and About prose in `content/strings.md` and run `npm run sync:strings` to regenerate `src/ui/strings.generated.js` (`tests/strings.test.mjs` enforces sync parity and complete coverage across `index.html` and all composer packs). Render inline URLs via safe DOM helpers (`splitTextWithLinks`) with `target="_blank" rel="noopener noreferrer"`.
- **URL State Parity:** Whenever a user-facing control or shareable engine setting is added, renamed, or removed, update `src/ui/urlState.js` (field registry, encode, decode, defaults, and schema version if breaking) and update `tests/urlState.test.mjs` so shared URLs stay complete and backward-compatible.

## 4. Web Audio, Mobile CPU & Caching Guardrails
- **Mobile CPU safety:** Every synthesis or DSP addition in `src/engine/instruments.js` must support both `quality: 'full'` and `quality: 'eco'`, uphold strict `AudioParam` invariants (finite values, positive exponential ramps, `stop > start`), and pass `createStrictMockAudioContext()` in `tests/engine.test.mjs`.
- **No stale JSON deploys:** Unhashed files under `public/data/**/*.json`, `/index.html`, and `/version.json` must retain `Cache-Control: no-cache` (or `no-store`) in `firebase.json`, and client `fetchJson()` calls must remain version-stamped (`?v=<__APP_VERSION__>`).
- **Texture & meter discipline:** Never rigidly bucket motifs into small fixed foreground lists (use dynamic acoustic depth in `RingEngine`). Keep simultaneous counter-voice layering meter-matched (`meterGroup`) and use clean phrase-end breaths across meter changes.
