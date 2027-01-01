import { RingEngine } from './engine/ringEngine.js';
import { getInstrumentLabel } from './engine/instruments.js';
import { ConstellationView } from './ui/constellation.js';
import { ABOUT_CONTENT, splitParagraphs, splitTextWithLinks } from './ui/aboutContent.js';
import { createVersionChecker, forceHardReload } from './ui/versionChecker.js';
import { t, getPackCopy, applyStrings, setFormattedNote } from './ui/strings.js';
import {
  extractShareableState,
  encodeUrlState,
  decodeUrlState,
  getUrlStateToken,
  buildShareUrl,
} from './ui/urlState.js';

function formatDramaLabel(val) {
  return val < 0.25 ? t('tune.atmosphere.pastoral') :
    val < 0.52 ? t('tune.atmosphere.balanced') :
    val < 0.78 ? t('tune.atmosphere.heroic') : t('tune.atmosphere.tempest');
}

function formatVarianceLabel(v) {
  return v < 0.15 ? t('tune.variation.steady') :
    v < 0.50 ? t('tune.variation.gentle') :
    v < 0.82 ? t('tune.variation.organic') : t('tune.variation.wild');
}

function formatFocusLabel(v) {
  return v <= 0.01 ? t('themes.focus.visual') :
    v < 0.55 ? t('themes.focus.gentle') :
    v < 0.98 ? t('themes.focus.focused') : t('themes.focus.strict');
}

/* global __APP_VERSION__ */
const APP_VERSION = typeof __APP_VERSION__ !== 'undefined' ? __APP_VERSION__ : 'dev';

const DEFAULT_PACK_META = {
  id: 'ring',
  title: 'The Endless Ring',
  tagline: 'If you love the Ring Cycle but just wish it was longer',
  composer: 'Richard Wagner',
  benchmarkHours: 15,
  benchmarkLabel: 'of a Ring',
  pedalLabel: 'Rhine Pedal',
  initialPitch: 3,
  motivesUrl: './data/motives.json',
  transitionsUrl: './data/transitions.json',
  families: [
    { id: 'nature', label: 'Nature & Rhine', color: '#5b8c8e' },
    { id: 'forest', label: 'Forest & Bird', color: '#789c68' },
    { id: 'gods', label: 'Gold & Gods', color: '#d4a84f' },
    { id: 'heroic', label: 'Heroic', color: '#c86d44' },
    { id: 'doom', label: 'Twilight & Doom', color: '#a84239' },
  ],
  journeys: [
    { id: 'markov', label: 'Full Ring Markov' },
    { id: 'rheingold', label: 'Das Rheingold' },
    { id: 'walkure', label: 'Die Walküre' },
    { id: 'siegfried', label: 'Siegfried' },
    { id: 'gotterdammerung', label: 'Götterdämmerung' },
    { id: 'free', label: 'Free Selection' },
  ],
};

async function fetchJson(url) {
  const sep = url.includes('?') ? '&' : '?';
  const versionedUrl = APP_VERSION && APP_VERSION !== 'dev'
    ? `${url}${sep}v=${encodeURIComponent(APP_VERSION)}`
    : url;
  const res = await fetch(versionedUrl);
  if (!res.ok) {
    throw new Error(`Failed to load ${url} (${res.status})`);
  }
  return res.json();
}

async function boot() {
  const packIndex = await fetchJson('./data/packs/index.json').catch(() => [
    { id: 'ring', name: 'Wagner · The Ring Cycle (148)', path: './data/packs/ring/pack.json' },
  ]);

  const packCache = new Map();
  async function loadPackPayload(packId) {
    if (packCache.has(packId)) return packCache.get(packId);
    const entry = packIndex.find((p) => p.id === packId) || packIndex[0];
    let manifest = DEFAULT_PACK_META;
    if (entry && entry.path) {
      manifest = await fetchJson(entry.path).catch(() => DEFAULT_PACK_META);
    }
    const [packMotives, packTransitions] = await Promise.all([
      fetchJson(manifest.motivesUrl || './data/motives.json'),
      manifest.transitionsUrl ? fetchJson(manifest.transitionsUrl).catch(() => null) : Promise.resolve(null),
    ]);
    const payload = { manifest, motives: packMotives, transitions: packTransitions };
    packCache.set(manifest.id || packId, payload);
    return payload;
  }

  const initialUrlState = await decodeUrlState(getUrlStateToken());
  const requestedPackId =
    initialUrlState?.packId && packIndex.some((p) => p.id === initialUrlState.packId)
      ? initialUrlState.packId
      : packIndex[0]?.id || 'ring';

  const initialPayload = await loadPackPayload(requestedPackId);
  let activePack = initialPayload.manifest;
  let motives = initialPayload.motives;
  let familyColorMap = new Map((activePack.families || []).map((f) => [f.id, f.color]));

  const getFamilyColor = (familyId) => familyColorMap.get(familyId) || '#c9a252';

  // Hydrate all static UI strings from content/strings.md
  applyStrings(document);

  // DOM references
  const brandTitle = document.getElementById('brand-title');
  const brandTagline = document.getElementById('brand-tagline');
  const packSelect = document.getElementById('pack-select');
  const familyLegendEl = document.getElementById('family-legend');
  const pedalLabelEl = document.getElementById('pedal-label');

  const canvas = document.getElementById('constellation-canvas');
  const centerOverlay = document.getElementById('center-overlay');
  const heroPlayBtn = document.getElementById('hero-play-btn');
  const heroPlayLabel = document.getElementById('hero-play-label');
  const heroHint = document.getElementById('hero-hint');
  const playPauseBtn = document.getElementById('play-pause-btn');
  const playPauseIcon = document.getElementById('play-pause-icon');
  const playPauseText = document.getElementById('play-pause-text');
  const crossfadeBtn = document.getElementById('next-transition-btn');
  const modulateBtn = document.getElementById('modulate-btn');

  const hudKey = document.getElementById('hud-key');
  const hudBpm = document.getElementById('hud-bpm');
  const hudDynamic = document.getElementById('hud-dynamic');
  const elapsedEl = document.getElementById('elapsed-time');
  const percentEl = document.getElementById('ring-percent');
  const activeSlotsEl = document.getElementById('active-slots');

  const dramaSlider = document.getElementById('drama-slider');
  const dramaLabel = document.getElementById('drama-label');
  const densitySlider = document.getElementById('density-slider');
  const densityLabel = document.getElementById('density-label');
  const tempoSlider = document.getElementById('tempo-slider');
  const tempoLabel = document.getElementById('tempo-label');
  const dwellSlider = document.getElementById('dwell-slider');
  const dwellLabel = document.getElementById('dwell-label');
  const varianceSlider = document.getElementById('variance-slider');
  const varianceLabel = document.getElementById('variance-label');
  const journeySelect = document.getElementById('journey-select');
  const transitionSelect = document.getElementById('transition-select');
  const mixSelect = document.getElementById('mix-select');
  const paletteSelect = document.getElementById('palette-select');
  const qualitySelect = document.getElementById('quality-select');
  const qualityBadge = document.getElementById('quality-badge');
  const modulationSelect = document.getElementById('modulation-select');
  const pedalToggle = document.getElementById('pedal-toggle');
  const volumeSlider = document.getElementById('volume-slider');

  const tooltip = document.getElementById('motif-tooltip');
  const tooltipEx = document.getElementById('tooltip-ex');
  const tooltipOpera = document.getElementById('tooltip-opera');
  const tooltipName = document.getElementById('tooltip-name');
  const tooltipDesc = document.getElementById('tooltip-desc');
  const tooltipKey = document.getElementById('tooltip-key');
  const tooltipMeter = document.getElementById('tooltip-meter');
  const tooltipInst = document.getElementById('tooltip-inst');

  const toggleCatalogBtn = document.getElementById('toggle-catalog-btn');
  const catalogCountLabel = document.getElementById('catalog-count-label');
  const drawerSubtitle = document.getElementById('drawer-subtitle');
  const closeCatalogBtn = document.getElementById('close-catalog-btn');
  const catalogDrawer = document.getElementById('catalog-drawer');
  const catalogSearch = document.getElementById('catalog-search');
  const catalogPoolBar = document.getElementById('catalog-pool-bar');
  const catalogPoolCount = document.getElementById('catalog-pool-count');
  const clearPoolBtn = document.getElementById('clear-pool-btn');
  const catalogList = document.getElementById('catalog-list');
  const focusSlider = document.getElementById('focus-slider');
  const focusValue = document.getElementById('focus-value');

  const selectedFamilies = new Set();
  const selectedMotifIds = new Set();

  if (packSelect && packIndex.length > 0) {
    packSelect.innerHTML = '';
    for (const entry of packIndex) {
      const opt = document.createElement('option');
      opt.value = entry.id;
      opt.textContent = getPackCopy(entry.id)?.selectorName || entry.name;
      if (entry.id === activePack.id) opt.selected = true;
      packSelect.appendChild(opt);
    }
  }

  let constellation = null;
  let lastSnapshot = null;
  let urlSyncReady = false;
  let scheduleUrlSync = () => {};

  const engine = new RingEngine(motives, {
    onStateChange(snapshot) {
      lastSnapshot = snapshot;
      renderState(snapshot);
      if (urlSyncReady) {
        scheduleUrlSync(snapshot);
      }
    },
    onNoteEvent(ev) {
      if (constellation) {
        constellation.triggerNotePulse(ev.motifId, ev.velocity);
      }
    },
    onTransition({ fromId, toId }) {
      if (constellation) {
        constellation.triggerTransition(fromId, toId);
      }
    },
  }, initialPayload.transitions);
  // Apply initial pack defaults cleanly when booting directly into a non-Ring pack via URL
  if (activePack.id !== 'ring') {
    engine.loadPack(motives, initialPayload.transitions, activePack);
  } else {
    engine.packOpeners = activePack.openers || null;
  }

  const formatMotifCode = (m) =>
    typeof m.exNumber === 'number' ? `Ex.${m.exNumber}` : String(m.exNumber);

  function syncSelection() {
    engine.setSelectedFamilies(selectedFamilies);
    engine.setSelectedMotifIds(selectedMotifIds);
    if (constellation) {
      constellation.setSelection({
        families: selectedFamilies,
        motifIds: selectedMotifIds,
      });
    }
    // Update legend active states
    const allBtn = document.querySelector('.legend-item[data-family="all"]');
    const anySelected = selectedFamilies.size > 0 || selectedMotifIds.size > 0;
    if (allBtn) allBtn.classList.toggle('active', !anySelected);
    for (const btn of document.querySelectorAll('.legend-item:not([data-family="all"])')) {
      btn.classList.toggle('active', selectedFamilies.has(btn.dataset.family));
    }
    // Update catalog pool bar
    if (catalogPoolBar && catalogPoolCount) {
      catalogPoolBar.hidden = selectedMotifIds.size === 0;
      catalogPoolCount.textContent =
        selectedMotifIds.size === 1
          ? '1 motif in Focus pool'
          : `${selectedMotifIds.size} motifs in Focus pool`;
    }
    buildCatalog(catalogSearch ? catalogSearch.value : '');
  }

  function toggleMotifInPool(motifId) {
    if (selectedMotifIds.has(motifId)) {
      selectedMotifIds.delete(motifId);
    } else {
      selectedMotifIds.add(motifId);
    }
    syncSelection();
  }

  constellation = new ConstellationView(canvas, motives, {
    families: activePack.families,
    onSummon(motifId) {
      engine.summonMotif(motifId);
    },
    onToggleSelect(motifId) {
      toggleMotifInPool(motifId);
    },
    getNextMotifs(motifId) {
      return engine.getTopNextMotifs(motifId, 5);
    },
    onHover(motif, clientX, clientY) {
      if (!motif) {
        tooltip.hidden = true;
        return;
      }
      tooltipEx.textContent = formatMotifCode(motif);
      tooltipOpera.textContent = motif.opera;
      tooltipName.textContent = motif.name;
      tooltipDesc.textContent = motif.description;
      tooltipKey.textContent = motif.key;
      tooltipMeter.textContent = `${motif.timeSignature[0]}/${motif.timeSignature[1]}`;
      tooltipInst.textContent = getInstrumentLabel(
        motif.defaultInstrument,
        lastSnapshot?.soundPalette || 'bayreuth'
      );

      const stageRect = canvas.parentElement.getBoundingClientRect();
      const relX = clientX - stageRect.left;
      const relY = clientY - stageRect.top;
      const tipW = 260;
      const tipH = 155;
      const left = relX + 18 + tipW > stageRect.width ? relX - tipW - 14 : relX + 18;
      const top = relY + 14 + tipH > stageRect.height ? relY - tipH - 12 : relY + 14;
      tooltip.style.left = `${Math.max(10, left)}px`;
      tooltip.style.top = `${Math.max(10, top)}px`;
      tooltip.hidden = false;
    },
  });

  // Build catalog drawer rows with live search & Focus pool toggles
  function buildCatalog(query = '') {
    const q = query.trim().toLowerCase();
    const filtered = q
      ? motives.filter((m) =>
          m.name.toLowerCase().includes(q) ||
          m.opera.toLowerCase().includes(q) ||
          m.family.toLowerCase().includes(q) ||
          String(m.exNumber).toLowerCase().includes(q)
        )
      : motives;

    catalogList.innerHTML = '';
    const activeIds = new Set(
      (lastSnapshot?.slots || []).filter((s) => !s.fadingOut).map((s) => s.motifId)
    );

    for (const m of filtered) {
      const row = document.createElement('div');
      row.className = `catalog-row${activeIds.has(m.id) ? ' is-active' : ''}`;
      row.dataset.motifId = m.id;
      const inPool = selectedMotifIds.has(m.id);
      row.innerHTML = `
        <button type="button" class="catalog-row-left" style="text-align:left;flex:1;">
          <i class="dot" style="background:${getFamilyColor(m.family)}"></i>
          <div>
            <div class="catalog-row-title">${m.name}</div>
            <div class="catalog-row-meta">${m.opera} · ${m.key} · ${m.timeSignature[0]}/${m.timeSignature[1]}</div>
          </div>
        </button>
        <div class="catalog-row-right">
          <span class="catalog-row-ex">${formatMotifCode(m)}</span>
          <button type="button" class="catalog-select-btn${inPool ? ' is-selected' : ''}" title="${inPool ? 'Remove from Focus pool' : 'Add to Focus pool'}">${inPool ? '✓' : '+'}</button>
        </div>
      `;
      row.querySelector('.catalog-row-left').addEventListener('click', () => {
        engine.summonMotif(m.id);
      });
      row.querySelector('.catalog-select-btn').addEventListener('click', (e) => {
        e.stopPropagation();
        toggleMotifInPool(m.id);
      });
      catalogList.appendChild(row);
    }
  }
  buildCatalog();

  if (catalogSearch) {
    catalogSearch.addEventListener('input', (e) => {
      buildCatalog(e.target.value);
    });
  }

  if (clearPoolBtn) {
    clearPoolBtn.addEventListener('click', () => {
      selectedMotifIds.clear();
      syncSelection();
    });
  }

  function formatElapsed(sec) {
    const total = Math.floor(sec);
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    return [h, m, s].map((v) => String(v).padStart(2, '0')).join(':');
  }

  function renderState(snapshot) {
    if (constellation) {
      constellation.updateFromEngine(snapshot);
    }

    centerOverlay.classList.toggle('is-hidden', snapshot.isPlaying);
    playPauseIcon.textContent = snapshot.isPlaying ? '❚❚' : '▶';
    playPauseText.textContent = snapshot.isPlaying ? t('perform.pause') : t('perform.play');

    if (crossfadeBtn) {
      const isCrossfade = snapshot.transitionStyle === 'crossfade';
      crossfadeBtn.textContent = isCrossfade ? t('perform.crossfade') : t('perform.pivot');
      crossfadeBtn.title = isCrossfade
        ? t('perform.crossfadeTitle')
        : t('perform.pivotTitle');
    }

    if (qualityBadge) {
      if (snapshot.qualityMode === 'auto') {
        qualityBadge.textContent = snapshot.autoDowngraded
          ? t('sound.quality.autoEco')
          : t('sound.quality.auto');
      } else {
        qualityBadge.textContent =
          snapshot.effectiveQuality === 'eco'
            ? t('sound.quality.ecoShort')
            : t('sound.quality.fullShort');
      }
    }

    hudKey.textContent = snapshot.keyName;
    hudBpm.textContent = `${snapshot.currentBpm} BPM`;
    hudDynamic.textContent = snapshot.dynamicMark;

    // Update active slots strip
    if (snapshot.slots.length === 0) {
      activeSlotsEl.innerHTML = '';
      const emptyEl = document.createElement('div');
      emptyEl.className = 'empty-voices-note';
      const emptyNote =
        getPackCopy(activePack.id)?.emptyNote ||
        'The Festspielhaus pit is silent. Press **Begin** or click any motif on the circle.';
      setFormattedNote(emptyEl, emptyNote);
      activeSlotsEl.appendChild(emptyEl);
    } else {
      activeSlotsEl.innerHTML = '';
      for (const slot of snapshot.slots) {
        const pill = document.createElement('div');
        const isLead = slot.depthRole === 'foreground' && !slot.fadingOut;
        pill.className = `slot-pill${slot.fadingOut ? ' is-fading' : ''}${slot.locked ? ' is-locked' : ''}${isLead ? ' is-foreground' : ''}`;
        const cycleBadge = slot.locked
          ? '∞'
          : `${Math.min(slot.cycleCount + 1, slot.cyclesTotal || 1)}/${slot.cyclesTotal || 1}`;
        const instLabel = getInstrumentLabel(slot.instrument, snapshot.soundPalette);
        const leadBadge = isLead
          ? `<span class="slot-lead-badge" title="${t('nowPlaying.leadTitle')}">${t('nowPlaying.lead')}</span>`
          : '';
        pill.innerHTML = `
          <i class="dot" style="background:${getFamilyColor(slot.family)}"></i>
          <div class="slot-info">
            <div class="slot-title-row">
              <span class="slot-ex">${formatMotifCode(slot)}</span>
              <span class="slot-name">${slot.name}</span>
              ${leadBadge}
            </div>
            <div class="slot-meta-row">
              <button type="button" class="slot-inst-btn" title="${t('nowPlaying.switchInstrument')}">${instLabel}</button>
              <span>· ${slot.keyLabel}</span>
              <span class="mono-readout" title="${t('nowPlaying.cycleTitle')}">· ${cycleBadge}</span>
            </div>
          </div>
          <div class="slot-actions">
            <button type="button" class="slot-action-btn lock-btn${slot.locked ? ' active' : ''}" title="${slot.locked ? t('nowPlaying.unpin') : t('nowPlaying.pin')}">
              ${slot.locked ? '★' : '☆'}
            </button>
            <button type="button" class="slot-action-btn dismiss-btn" title="${t('nowPlaying.dismiss')}">✕</button>
          </div>
        `;
        pill.querySelector('.slot-inst-btn').addEventListener('click', () => {
          engine.cycleSlotInstrument(slot.id);
        });
        pill.querySelector('.lock-btn').addEventListener('click', () => {
          engine.toggleLockSlot(slot.id);
        });
        pill.querySelector('.dismiss-btn').addEventListener('click', () => {
          engine.dismissSlot(slot.id);
        });
        activeSlotsEl.appendChild(pill);
      }
    }

    // Highlight active rows in catalog
    const activeIds = new Set(snapshot.slots.filter((s) => !s.fadingOut).map((s) => s.motifId));
    for (const row of catalogList.querySelectorAll('.catalog-row')) {
      row.classList.toggle('is-active', activeIds.has(row.dataset.motifId));
    }
  }

  function applyPackUI(pack, packMotives) {
    activePack = pack;
    motives = packMotives;
    familyColorMap = new Map((pack.families || []).map((f) => [f.id, f.color]));

    const packCopy = getPackCopy(pack.id);
    const title = packCopy?.title || pack.title || 'The Endless Ring';
    const tagline = packCopy?.tagline || pack.tagline || '';
    const pedalLabel = packCopy?.pedalLabel || pack.pedalLabel || 'Rhine Pedal';

    if (brandTitle) brandTitle.textContent = title;
    if (brandTagline) brandTagline.textContent = tagline;
    document.title = `${title} — Infinite Generative Leitmotif Engine`;
    if (pedalLabelEl) pedalLabelEl.textContent = pedalLabel;
    if (heroPlayLabel && packCopy?.heroCta) heroPlayLabel.textContent = packCopy.heroCta;
    if (heroHint && packCopy?.heroHint) heroHint.textContent = packCopy.heroHint;
    if (catalogCountLabel) catalogCountLabel.textContent = `${motives.length} Motifs`;
    if (drawerSubtitle) {
      drawerSubtitle.textContent = `${motives.length} motifs (${pack.composer || title}) — click to summon, + to Focus`;
    }

    // Rebuild dynamic family legend pills
    if (familyLegendEl && Array.isArray(pack.families)) {
      familyLegendEl.innerHTML = '';
      const allBtn = document.createElement('button');
      allBtn.className = 'legend-item active';
      allBtn.dataset.family = 'all';
      allBtn.type = 'button';
      allBtn.textContent = t('themes.allFamilies');
      familyLegendEl.appendChild(allBtn);

      for (const fam of pack.families) {
        const btn = document.createElement('button');
        btn.className = 'legend-item';
        btn.dataset.family = fam.id;
        btn.type = 'button';
        const famLabel = packCopy?.families?.[fam.id] || fam.label;
        btn.innerHTML = `<i class="dot" style="background:${fam.color}"></i>${famLabel}`;
        familyLegendEl.appendChild(btn);
      }
    }

    // Rebuild Journey dropdown options
    if (journeySelect && Array.isArray(pack.journeys)) {
      journeySelect.innerHTML = '';
      for (const j of pack.journeys) {
        const opt = document.createElement('option');
        opt.value = j.id;
        opt.textContent = packCopy?.journeys?.[j.id] || j.label;
        journeySelect.appendChild(opt);
      }
    }

    // Sync conducting controls to engine/pack defaults
    const snap = engine.getSnapshot();
    if (journeySelect) journeySelect.value = snap.journeyMode;
    if (paletteSelect) paletteSelect.value = snap.soundPalette;
    if (modulationSelect) modulationSelect.value = snap.modulationMode;
    if (transitionSelect) transitionSelect.value = snap.transitionStyle;
    if (mixSelect) mixSelect.value = snap.mixMode;
    if (pedalToggle) pedalToggle.checked = snap.pedalEnabled;

    selectedFamilies.clear();
    selectedMotifIds.clear();
    if (constellation) {
      constellation.setMotives(motives, pack.families);
    }
    syncSelection();
  }

  async function switchPack(packId) {
    try {
      const payload = await loadPackPayload(packId);
      engine.loadPack(payload.motives, payload.transitions, payload.manifest);
      applyPackUI(payload.manifest, payload.motives);
    } catch (err) {
      console.error(`Failed to switch to pack ${packId}:`, err);
    }
  }

  // Smooth telemetry update (elapsed timer, live BPM/dynamic/progress)
  window.setInterval(() => {
    const snap = engine.getSnapshot();
    if (constellation) {
      constellation.updateFromEngine(snap);
    }
    hudBpm.textContent = `${snap.currentBpm} BPM`;
    hudDynamic.textContent = snap.dynamicMark;
    elapsedEl.textContent = formatElapsed(snap.elapsedSeconds);
    const benchSec = Math.max(1, (activePack.benchmarkHours || 15) * 3600);
    const benchLabel = activePack.benchmarkLabel || 'of a Ring';
    const pct = (snap.elapsedSeconds / benchSec) * 100;
    percentEl.textContent = `${pct.toFixed(3)}% ${benchLabel} · ∞% remaining`;
  }, 250);

  if (packSelect) {
    packSelect.addEventListener('change', (e) => {
      switchPack(e.target.value);
    });
  }

  // Transport controls
  heroPlayBtn.addEventListener('click', () => engine.start());
  playPauseBtn.addEventListener('click', () => engine.toggle());
  crossfadeBtn.addEventListener('click', () => engine.triggerCrossfade());
  modulateBtn.addEventListener('click', () => engine.modulateNow());

  // Conducting sliders
  dramaSlider.addEventListener('input', (e) => {
    const val = Number(e.target.value) / 100;
    engine.setDrama(val);
    dramaLabel.textContent = formatDramaLabel(val);
  });

  densitySlider.addEventListener('input', (e) => {
    const n = Number(e.target.value);
    densityLabel.textContent = String(n);
    engine.setDensity(n);
  });

  tempoSlider.addEventListener('input', (e) => {
    const mult = Number(e.target.value);
    tempoLabel.textContent = `${mult.toFixed(2).replace(/0$/, '')}×`;
    engine.setTempoMultiplier(mult);
  });

  dwellSlider.addEventListener('input', (e) => {
    const sec = Number(e.target.value);
    dwellLabel.textContent = `${sec}s`;
    engine.setDwellSeconds(sec);
  });

  varianceSlider.addEventListener('input', (e) => {
    const v = Number(e.target.value) / 100;
    engine.setDwellVariance(v);
    varianceLabel.textContent = formatVarianceLabel(v);
  });

  if (journeySelect) {
    journeySelect.addEventListener('change', (e) => {
      engine.setJourneyMode(e.target.value);
    });
  }

  if (transitionSelect) {
    transitionSelect.addEventListener('change', (e) => {
      engine.setTransitionStyle(e.target.value);
    });
  }

  if (mixSelect) {
    mixSelect.addEventListener('change', (e) => {
      engine.setMixMode(e.target.value);
    });
  }

  if (paletteSelect) {
    paletteSelect.addEventListener('change', (e) => {
      engine.setSoundPalette(e.target.value);
    });
  }

  if (qualitySelect) {
    qualitySelect.addEventListener('change', (e) => {
      engine.setQualityMode(e.target.value);
    });
  }

  modulationSelect.addEventListener('change', (e) => {
    engine.setModulationMode(e.target.value);
  });

  pedalToggle.addEventListener('change', (e) => {
    engine.setPedalEnabled(e.target.checked);
  });

  volumeSlider.addEventListener('input', (e) => {
    engine.setVolume(Number(e.target.value) / 100);
  });

  // Delegated multi-family legend toggles (works across dynamic pack swaps)
  if (familyLegendEl) {
    familyLegendEl.addEventListener('click', (e) => {
      const btn = e.target.closest('.legend-item');
      if (!btn) return;
      const fam = btn.dataset.family;
      if (fam === 'all') {
        selectedFamilies.clear();
        selectedMotifIds.clear();
      } else if (selectedFamilies.has(fam)) {
        selectedFamilies.delete(fam);
      } else {
        selectedFamilies.add(fam);
      }
      syncSelection();
    });
  }

  // Initialize UI for the default pack
  applyPackUI(activePack, motives);

  if (focusSlider && focusValue) {
    focusSlider.addEventListener('input', (e) => {
      const v = Number(e.target.value) / 100;
      engine.setSteeringStrength(v);
      focusValue.textContent = formatFocusLabel(v);
    });
  }

  // Catalog drawer toggle
  function setDrawerOpen(open) {
    catalogDrawer.classList.toggle('is-open', open);
    catalogDrawer.setAttribute('aria-hidden', String(!open));
    toggleCatalogBtn.setAttribute('aria-expanded', String(open));
  }

  toggleCatalogBtn.addEventListener('click', () => {
    const open = !catalogDrawer.classList.contains('is-open');
    setDrawerOpen(open);
  });
  closeCatalogBtn.addEventListener('click', () => setDrawerOpen(false));

  // About & Contact modal (content editable in src/ui/aboutContent.js)
  const openAboutBtn = document.getElementById('open-about-btn');
  const closeAboutBtn = document.getElementById('close-about-btn');
  const aboutModal = document.getElementById('about-modal');
  const aboutTitle = document.getElementById('about-title');
  const aboutSubtitle = document.getElementById('about-subtitle');
  const aboutBody = document.getElementById('about-body');
  const aboutContactHeading = document.getElementById('about-contact-heading');
  const aboutContactPrompt = document.getElementById('about-contact-prompt');
  const aboutEmailLink = document.getElementById('about-email-link');
  const copyContactBtn = document.getElementById('copy-contact-btn');
  const aboutRepoLink = document.getElementById('about-repo-link');

  if (aboutModal && aboutBody) {
    if (aboutTitle) aboutTitle.textContent = ABOUT_CONTENT.title;
    if (aboutSubtitle) aboutSubtitle.textContent = ABOUT_CONTENT.subtitle;
    if (aboutContactHeading) aboutContactHeading.textContent = ABOUT_CONTENT.contactHeading;
    if (aboutContactPrompt) aboutContactPrompt.textContent = ABOUT_CONTENT.contactPrompt;
    if (aboutEmailLink) {
      aboutEmailLink.textContent = ABOUT_CONTENT.contactEmail;
      aboutEmailLink.href = `mailto:${ABOUT_CONTENT.contactEmail}`;
    }
    if (aboutRepoLink) {
      aboutRepoLink.href = ABOUT_CONTENT.repoUrl;
      aboutRepoLink.textContent = ABOUT_CONTENT.repoLabel;
    }

    const appendRichParagraph = (text) => {
      const p = document.createElement('p');
      for (const part of splitTextWithLinks(text)) {
        if (part.type === 'link') {
          const a = document.createElement('a');
          a.className = 'about-inline-link';
          a.href = part.href;
          a.textContent = part.label;
          a.target = '_blank';
          a.rel = 'noopener noreferrer';
          p.appendChild(a);
        } else {
          p.appendChild(document.createTextNode(part.value));
        }
      }
      aboutBody.appendChild(p);
    };

    aboutBody.innerHTML = '';
    for (const para of ABOUT_CONTENT.intro) {
      appendRichParagraph(para);
    }
    for (const sec of ABOUT_CONTENT.sections) {
      const h = document.createElement('h3');
      h.textContent = sec.heading;
      aboutBody.appendChild(h);
      for (const para of splitParagraphs(sec.body)) {
        appendRichParagraph(para);
      }
    }
  }

  function setAboutOpen(open) {
    if (!aboutModal) return;
    aboutModal.hidden = !open;
    aboutModal.classList.toggle('is-open', open);
    if (open && closeAboutBtn) {
      closeAboutBtn.focus();
    }
  }

  if (openAboutBtn) {
    openAboutBtn.addEventListener('click', () => setAboutOpen(true));
  }
  if (closeAboutBtn) {
    closeAboutBtn.addEventListener('click', () => setAboutOpen(false));
  }
  if (aboutModal) {
    aboutModal.addEventListener('click', (e) => {
      if (e.target === aboutModal) setAboutOpen(false);
    });
  }

  if (copyContactBtn) {
    let copyResetTimer = null;
    copyContactBtn.addEventListener('click', async () => {
      const email = ABOUT_CONTENT.contactEmail;
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(email);
        } else {
          const tmp = document.createElement('textarea');
          tmp.value = email;
          tmp.setAttribute('readonly', '');
          tmp.style.position = 'fixed';
          tmp.style.opacity = '0';
          document.body.appendChild(tmp);
          tmp.select();
          document.execCommand('copy');
          tmp.remove();
        }
        copyContactBtn.textContent = t('about.copied');
        copyContactBtn.classList.add('is-copied');
        if (copyResetTimer) window.clearTimeout(copyResetTimer);
        copyResetTimer = window.setTimeout(() => {
          copyContactBtn.textContent = t('about.copyAddress');
          copyContactBtn.classList.remove('is-copied');
        }, 2000);
      } catch {
        window.location.href = `mailto:${email}`;
      }
    });
  }

  // Keyboard shortcuts (Space = Play/Pause, C = Pivot/Crossfade, M = Modulate, Esc = Close overlays)
  window.addEventListener('keydown', (e) => {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT') return;
    if (e.code === 'Space') {
      e.preventDefault();
      engine.toggle();
    } else if (e.key === 'c' || e.key === 'C') {
      engine.triggerCrossfade();
    } else if (e.key === 'm' || e.key === 'M') {
      engine.modulateNow();
    } else if (e.key === 'Escape') {
      setDrawerOpen(false);
      setAboutOpen(false);
    }
  });

  // Background version check for long-lived tabs
  const updateBanner = document.getElementById('update-banner');
  const updateReloadBtn = document.getElementById('update-reload-btn');
  const updateDismissBtn = document.getElementById('update-dismiss-btn');

  if (updateReloadBtn) {
    updateReloadBtn.addEventListener('click', () => {
      updateReloadBtn.disabled = true;
      updateReloadBtn.textContent = t('banner.updating');
      forceHardReload();
    });
  }
  if (updateDismissBtn && updateBanner) {
    updateDismissBtn.addEventListener('click', () => {
      updateBanner.hidden = true;
    });
  }

  const versionChecker = createVersionChecker({
    currentVersion: APP_VERSION,
    onUpdateAvailable() {
      if (updateBanner) {
        updateBanner.hidden = false;
      }
    },
  });
  versionChecker.start();

  // Restore full URL state (if ?s=... was provided) and sync UI controls
  if (initialUrlState) {
    const validFamilyIds = new Set((activePack.families || []).map((f) => f.id));
    const validMotifIds = new Set(motives.map((m) => m.id));
    const validJourneyIds = new Set((activePack.journeys || []).map((j) => j.id));

    if (initialUrlState.journeyMode && validJourneyIds.has(initialUrlState.journeyMode)) {
      engine.setJourneyMode(initialUrlState.journeyMode);
      if (journeySelect) journeySelect.value = initialUrlState.journeyMode;
    }
    if (initialUrlState.soundPalette) {
      engine.setSoundPalette(initialUrlState.soundPalette);
      if (paletteSelect) paletteSelect.value = initialUrlState.soundPalette;
    }
    if (initialUrlState.mixMode) {
      engine.setMixMode(initialUrlState.mixMode);
      if (mixSelect) mixSelect.value = initialUrlState.mixMode;
    }
    if (initialUrlState.transitionStyle) {
      engine.setTransitionStyle(initialUrlState.transitionStyle);
      if (transitionSelect) transitionSelect.value = initialUrlState.transitionStyle;
    }
    if (initialUrlState.modulationMode) {
      engine.setModulationMode(initialUrlState.modulationMode);
      if (modulationSelect) modulationSelect.value = initialUrlState.modulationMode;
    }
    if (typeof initialUrlState.pedalEnabled === 'boolean') {
      engine.setPedalEnabled(initialUrlState.pedalEnabled);
      if (pedalToggle) pedalToggle.checked = initialUrlState.pedalEnabled;
    }
    if (typeof initialUrlState.drama === 'number') {
      engine.setDrama(initialUrlState.drama);
      dramaSlider.value = String(Math.round(initialUrlState.drama * 100));
      dramaLabel.textContent = formatDramaLabel(initialUrlState.drama);
    }
    if (typeof initialUrlState.targetDensity === 'number') {
      engine.setDensity(initialUrlState.targetDensity);
      densitySlider.value = String(initialUrlState.targetDensity);
      densityLabel.textContent = String(initialUrlState.targetDensity);
    }
    if (typeof initialUrlState.tempoMultiplier === 'number') {
      engine.setTempoMultiplier(initialUrlState.tempoMultiplier);
      tempoSlider.value = String(initialUrlState.tempoMultiplier);
      tempoLabel.textContent = `${initialUrlState.tempoMultiplier.toFixed(2).replace(/0$/, '')}×`;
    }
    if (typeof initialUrlState.dwellSeconds === 'number') {
      engine.setDwellSeconds(initialUrlState.dwellSeconds);
      dwellSlider.value = String(initialUrlState.dwellSeconds);
      dwellLabel.textContent = `${initialUrlState.dwellSeconds}s`;
    }
    if (typeof initialUrlState.dwellVariance === 'number') {
      engine.setDwellVariance(initialUrlState.dwellVariance);
      varianceSlider.value = String(Math.round(initialUrlState.dwellVariance * 100));
      varianceLabel.textContent = formatVarianceLabel(initialUrlState.dwellVariance);
    }
    if (typeof initialUrlState.steeringStrength === 'number') {
      engine.setSteeringStrength(initialUrlState.steeringStrength);
      if (focusSlider && focusValue) {
        focusSlider.value = String(Math.round(initialUrlState.steeringStrength * 100));
        focusValue.textContent = formatFocusLabel(initialUrlState.steeringStrength);
      }
    }
    if (Array.isArray(initialUrlState.selectedFamilies)) {
      selectedFamilies.clear();
      for (const f of initialUrlState.selectedFamilies) {
        if (validFamilyIds.has(f)) selectedFamilies.add(f);
      }
    }
    if (Array.isArray(initialUrlState.selectedMotifIds)) {
      selectedMotifIds.clear();
      for (const id of initialUrlState.selectedMotifIds) {
        if (validMotifIds.has(id)) selectedMotifIds.add(id);
      }
    }
    if (Array.isArray(initialUrlState.pinned) && initialUrlState.pinned.length > 0) {
      engine.pendingPins = initialUrlState.pinned.filter((p) => validMotifIds.has(p.motifId));
    }
    syncSelection();
  }

  // Live debounced URL sync (replaceState — never pollutes browser Back history)
  let urlSyncTimer = null;
  let lastWrittenToken = getUrlStateToken();

  async function syncUrlNow(snapshot = engine.getSnapshot()) {
    const payload = extractShareableState({
      packId: activePack.id,
      snapshot,
      packDefaults: activePack.defaults || {},
    });
    const token = await encodeUrlState(payload);
    if (token !== lastWrittenToken && window.history?.replaceState) {
      lastWrittenToken = token;
      const nextUrl = buildShareUrl(window.location.href, token);
      window.history.replaceState(null, '', nextUrl);
    }
    return buildShareUrl(window.location.href, token);
  }

  scheduleUrlSync = (snapshot) => {
    if (urlSyncTimer) window.clearTimeout(urlSyncTimer);
    urlSyncTimer = window.setTimeout(() => {
      syncUrlNow(snapshot).catch(() => {});
    }, 300);
  };
  urlSyncReady = true;

  // One-click Share button in header
  const shareStateBtn = document.getElementById('share-state-btn');
  if (shareStateBtn) {
    let shareResetTimer = null;
    shareStateBtn.addEventListener('click', async () => {
      try {
        const shareUrl = await syncUrlNow(engine.getSnapshot());
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(shareUrl);
        } else {
          const tmp = document.createElement('textarea');
          tmp.value = shareUrl;
          tmp.setAttribute('readonly', '');
          tmp.style.position = 'fixed';
          tmp.style.opacity = '0';
          document.body.appendChild(tmp);
          tmp.select();
          document.execCommand('copy');
          tmp.remove();
        }
        shareStateBtn.textContent = t('header.shareCopied');
        if (shareResetTimer) window.clearTimeout(shareResetTimer);
        shareResetTimer = window.setTimeout(() => {
          shareStateBtn.textContent = t('header.share');
        }, 2000);
      } catch {
        shareStateBtn.textContent = t('header.shareUpdated');
      }
    });
  }

  // Left Rail tabbed inspector (Themes · Sound · Fine-Tune)
  const inspectorTabs = Array.from(document.querySelectorAll('[data-inspector-tab]'));
  const inspectorPanels = Array.from(document.querySelectorAll('[data-inspector-panel]'));
  if (inspectorTabs.length > 0 && inspectorPanels.length > 0) {
    const activateTab = (tabId, { focus = false } = {}) => {
      for (const tab of inspectorTabs) {
        const active = tab.dataset.inspectorTab === tabId;
        tab.classList.toggle('is-active', active);
        tab.setAttribute('aria-selected', String(active));
        tab.tabIndex = active ? 0 : -1;
        if (active && focus) tab.focus();
      }
      for (const panel of inspectorPanels) {
        panel.hidden = panel.dataset.inspectorPanel !== tabId;
      }
    };

    inspectorTabs.forEach((tab, idx) => {
      tab.addEventListener('click', () => activateTab(tab.dataset.inspectorTab));
      tab.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
          e.preventDefault();
          const dir = e.key === 'ArrowRight' ? 1 : -1;
          const next = inspectorTabs[(idx + dir + inspectorTabs.length) % inspectorTabs.length];
          activateTab(next.dataset.inspectorTab, { focus: true });
        }
      });
    });
  }

  // Initial render
  renderState(engine.getSnapshot());
}

boot().catch((err) => {
  console.error('Failed to boot The Endless Ring:', err);
});
