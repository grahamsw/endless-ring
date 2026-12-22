# The Endless Ring — Copy & String Resources

This Markdown file is the single source of truth for all user-facing copy in the app:
UI labels, dropdown options, tooltips, composer titles/taglines, hero prompts, and About prose.

- Edit any text below in plain prose (no JSON escaping needed).
- Run `npm run sync:strings` to regenerate `src/ui/strings.generated.js` (also runs automatically on `npm run build`).
- `npm test` validates that every key referenced in `index.html` and every composer pack is present and in sync.

---

## Header & Update Banner

- `banner.updateAvailable`: There is a new version of this site available.
- `banner.updateAction`: Click here to update
- `banner.updating`: Updating…
- `header.timerTitle`: Elapsed listening time vs. a full cycle benchmark
- `header.share`: Share
- `header.shareTitle`: Copy a shareable link with your current composer, motifs, and settings
- `header.shareCopied`: Copied link ✓
- `header.shareUpdated`: URL updated
- `header.about`: About

## Stage & Constellation

- `hud.tonalCenter`: Tonal Center
- `hud.tempo`: Tempo
- `hud.dynamic`: Dynamic
- `tooltip.cta`: Click to summon · Shift+Click to Focus

## Left Rail · Tabs

- `tabs.themes`: Themes
- `tabs.sound`: Sound
- `tabs.tune`: Fine-Tune

## Left Rail · Themes

- `themes.composer`: Composer
- `themes.composerTitle`: Switch composer motif pack
- `themes.journey`: Journey
- `themes.families`: Motif Families
- `themes.allFamilies`: All
- `themes.focus`: Focus
- `themes.focusTitle`: How tightly the orchestra steers toward selected families or custom motifs
- `themes.focus.visual`: Visual
- `themes.focus.gentle`: Gentle
- `themes.focus.focused`: Focused
- `themes.focus.strict`: Strict

## Left Rail · Sound

- `sound.instrumentation`: Instrumentation
- `sound.palette.bayreuth`: Bayreuth Pit
- `sound.palette.moog`: Switched-On Wagner
- `sound.palette.organ`: Cathedral Organ
- `sound.voices`: Voices
- `sound.voices.solo`: Solo
- `sound.voices.duet`: Duet
- `sound.voices.trio`: Trio
- `sound.voices.full`: Full
- `sound.pedalTitle`: Sustained deep tonic pedal drone
- `sound.quality`: Quality
- `sound.quality.auto`: Auto
- `sound.quality.autoEco`: Auto (Eco)
- `sound.quality.full`: Full (Desktop)
- `sound.quality.fullShort`: Full
- `sound.quality.eco`: Eco (Mobile)
- `sound.quality.ecoShort`: Eco

## Left Rail · Fine-Tune

- `tune.atmosphere`: Atmosphere
- `tune.atmosphere.pastoral`: Pastoral
- `tune.atmosphere.balanced`: Balanced
- `tune.atmosphere.heroic`: Heroic
- `tune.atmosphere.tempest`: Tempest
- `tune.atmosphere.twilight`: Twilight
- `tune.tempo`: Tempo
- `tune.persistence`: Persistence
- `tune.persistenceTitle`: Average time a motif stays before crossfading to another
- `tune.persistence.brief`: Brief
- `tune.persistence.flowing`: Flowing
- `tune.persistence.hypnotic`: Hypnotic
- `tune.variation`: Variation
- `tune.variationTitle`: How much motif stay-times vary — higher values let occasional motifs linger much longer
- `tune.variation.steady`: Steady
- `tune.variation.gentle`: Gentle
- `tune.variation.organic`: Organic
- `tune.variation.wild`: Wild
- `tune.mix`: Mix
- `tune.mix.depth`: Depth (Murch)
- `tune.mix.ensemble`: Ensemble (Equal)
- `tune.transitions`: Transitions
- `tune.transitions.dovetail`: Wagnerian Pivot
- `tune.transitions.crossfade`: Classic Crossfade
- `tune.keyDrift`: Key Drift
- `tune.keyDrift.wagnerian`: Wagnerian (3rds)
- `tune.keyDrift.fifths`: Circle of 5ths
- `tune.keyDrift.locked`: Locked Key
- `tune.keyDrift.native`: Polytonal (Native)

## Right Rail · Perform & Now Playing

- `perform.heading`: Perform
- `perform.play`: Play
- `perform.pause`: Pause
- `perform.pivot`: Pivot
- `perform.pivotTitle`: Trigger a Wagnerian pivot transition to a new motif now
- `perform.crossfade`: Crossfade
- `perform.crossfadeTitle`: Trigger a crossfade to a new motif now
- `perform.modulate`: Modulate
- `perform.modulateTitle`: Modulate to a new Wagnerian key now
- `perform.volume`: Volume
- `nowPlaying.heading`: Now Playing
- `nowPlaying.lead`: Lead
- `nowPlaying.leadTitle`: Foreground spotlight
- `nowPlaying.switchInstrument`: Click to switch section
- `nowPlaying.cycleTitle`: Current repetition of planned stay
- `nowPlaying.pin`: Pin motif in mix
- `nowPlaying.unpin`: Unlock motif
- `nowPlaying.dismiss`: Fade out this motif

## Catalog Drawer

- `catalog.heading`: Leitmotif Index
- `catalog.searchPlaceholder`: Search Valhalla, Walküren, Curse, Horn…
- `catalog.clearPool`: Clear

## Modal Actions

- `about.copyAddress`: Copy address
- `about.copied`: Copied ✓

---

## Composers

### ring
- `selectorName`: Wagner · The Ring Cycle (148)
- `title`: The Endless Ring
- `tagline`: If you love the Ring Cycle but just wish it was longer
- `heroCta`: Enter the Ring
- `heroHint`: Click any motif on the ring to summon it into the orchestra
- `emptyNote`: The Festspielhaus pit is silent. Press **Enter the Ring** or click any motif on the circle.
- `pedalLabel`: Rhine Pedal
- `journey.markov`: Full Ring Markov
- `journey.rheingold`: Das Rheingold
- `journey.walkure`: Die Walküre
- `journey.siegfried`: Siegfried
- `journey.gotterdammerung`: Götterdämmerung
- `journey.free`: Free Atmosphere
- `family.nature`: Nature & Rhine
- `family.forest`: Forest & Bird
- `family.gods`: Gold & Gods
- `family.heroic`: Heroic
- `family.doom`: Twilight & Doom

### bach
- `selectorName`: Bach · The 48, Fugues & Suites (121)
- `title`: Endless Bach
- `tagline`: If you love Baroque counterpoint but just wish the fugue never ended
- `heroCta`: Enter the Ring
- `heroHint`: Click any motif on the ring to summon it into the orchestra
- `emptyNote`: The Festspielhaus pit is silent. Press **Enter the Ring** or click any motif on the circle.
- `pedalLabel`: Organ Pedal
- `journey.markov`: Contrapuntal Match
- `journey.stretto`: Fugue Stretto (5th Answer)
- `journey.wtc`: The 48 (WTC I & II)
- `journey.counterpoint`: Art of Fugue & Organ
- `journey.instrumental`: Brandenburg, Goldberg & Solo
- `journey.sacred`: Sacred & Chorales
- `journey.free`: Free Atmosphere
- `family.preludes`: Preludes & Arias
- `family.fugues`: Fugues & Inventions
- `family.organ`: Organ & Ricercars
- `family.solo`: Solo Strings
- `family.concertos`: Brandenburg & Suites
- `family.chorales`: Sacred Chorales

### mahler
- `selectorName`: Mahler · Symphonies 1–10 & Lieder (60)
- `title`: Endless Mahler
- `tagline`: If you love Mahler’s symphonies but just wish they were longer
- `heroCta`: Enter the Ring
- `heroHint`: Click any motif on the ring to summon it into the orchestra
- `emptyNote`: The Festspielhaus pit is silent. Press **Enter the Ring** or click any motif on the circle.
- `pedalLabel`: Naturlaut Pedal
- `journey.markov`: Full Mahler Markov
- `journey.early`: Wunderhorn (Sym. 1–4)
- `journey.middle`: Middle Instrumental (Sym. 5–7)
- `journey.late`: Late & Farewell (Sym. 8–10 & Lied)
- `journey.adagios`: Adagios & Orchestral Lieder
- `journey.free`: Free Atmosphere
- `family.nature`: Nature & Bells
- `family.transcendence`: Light & Adagio
- `family.heroic`: Brass & Triumph
- `family.fate`: Fate & Funeral
- `family.farewell`: Abschied & Lieder

### stravinsky
- `selectorName`: Stravinsky · Psalms, Ballets & Apollo (60)
- `title`: Endless Stravinsky
- `tagline`: Symphony of Psalms, Rite, Firebird, Petrushka & Apollo—in perpetual motion
- `heroCta`: Enter the Ring
- `heroHint`: Click any motif on the ring to summon it into the orchestra
- `emptyNote`: The Festspielhaus pit is silent. Press **Enter the Ring** or click any motif on the circle.
- `pedalLabel`: Bass Drone
- `journey.markov`: Full Stravinsky Markov
- `journey.psalms`: Symphony of Psalms (14)
- `journey.rite`: The Rite of Spring
- `journey.ballets`: Russian Ballets
- `journey.neoclassical`: Psalms & Neoclassical
- `journey.free`: Free Atmosphere
- `family.psalms`: Symphony of Psalms
- `family.rite`: Rite of Spring
- `family.firebird`: The Firebird
- `family.petrushka`: Petrushka
- `family.chamber`: Soldier's Tale
- `family.neoclassical`: Noces, Pulcinella & Apollo

### tchaikovsky
- `selectorName`: Tchaikovsky · Ballets & Symphonies (56)
- `title`: Endless Tchaikovsky
- `tagline`: Ballets, waltzes, and Russian symphonic drama—in perpetual motion
- `heroCta`: Enter the Ring
- `heroHint`: Click any motif on the ring to summon it into the orchestra
- `emptyNote`: The Festspielhaus pit is silent. Press **Enter the Ring** or click any motif on the circle.
- `pedalLabel`: Orchestral Pedal
- `journey.markov`: Full Tchaikovsky Markov
- `journey.ballets`: The Three Ballets (30)
- `journey.nutcracker`: The Nutcracker
- `journey.waltzes`: Imperial Waltzes & Dances
- `journey.symphonies`: Symphonies & Overtures
- `journey.free`: Free Atmosphere
- `family.nutcracker`: The Nutcracker
- `family.swan`: Swan Lake
- `family.beauty`: Sleeping Beauty
- `family.symphonies`: Symphonies 4–6
- `family.concertos`: Overtures & Concertos

### impressionism
- `selectorName`: Debussy & Ravel · Impressionism (56)
- `title`: Endless Impressionism
- `tagline`: Debussy & Ravel—moonlight, waves, and shimmering chords without end
- `heroCta`: Enter the Ring
- `heroHint`: Click any motif on the ring to summon it into the orchestra
- `emptyNote`: The Festspielhaus pit is silent. Press **Enter the Ring** or click any motif on the circle.
- `pedalLabel`: Sea & Bell Pedal
- `journey.markov`: Full Debussy & Ravel
- `journey.debussy`: Debussy Only (30)
- `journey.ravel`: Ravel Only (26)
- `journey.water`: Water, Sea & Moonlight
- `journey.dances`: Waltzes, Boléro & Dances
- `journey.free`: Free Atmosphere
- `family.debussy_orch`: Debussy Orchestral
- `family.debussy_piano`: Debussy Piano & Flute
- `family.ravel_orch`: Ravel Orchestral & Ballet
- `family.ravel_piano`: Ravel Piano & Quartet

---

## About

- `title`: About The Endless Ring
- `subtitle`: If you love the Ring Cycle but just wish it was longer
- `contactHeading`: Say Hello
- `contactPrompt`: Found a favorite combination, found a problem, or just want to say hi?
- `contactEmail`: contact@endless-ring.com
- `repoUrl`: https://github.com/grahamsw/endless-ring
- `repoLabel`: View source & issues on GitHub

### Intro

A full staging of Richard Wagner’s Der Ring des Nibelungen takes roughly fifteen hours. This does much better than that.

### Section: How It Works

Every note is synthesized live in your browser using pure Web Audio—switchable on the fly between poorly synthesized orchestral instruments, Switched-On Wagner (a Minimoog-inspired analog synth), and Cathedral Organ. Motifs are chosen using a Markov chain and scene co-occurrence map trained on all 37 scenes of the Ring, joined by common-tone Wagnerian pivot modulations and phrase-end dovetailing.

### Section: Playing the Constellation

Click any star on the ring (or search the 148 Motifs index) to summon a motif into the mix. Shift+Click stars—or toggle family pills in the top-right—to build a Focus pool, then dial the Focus slider from loose inspiration to strict repetition. Pin any active motif with ★ or click its instrument tag to re-orchestrate it live.

### Section: Credits & Sources

Music by Richard Wagner (1848–1874, public domain). Core motif numbering and taxonomy adapted from Deryck Cooke’s An Introduction to Der Ring des Nibelungen, combined with public muscript transcriptions from Peter Billam’s Ring leitmotif archive.

### Section: Part of the Spiderhats Universe of Unnecessary Content

If you like this sort of thing take a look at https://spiderhats.com, and please get in touch
