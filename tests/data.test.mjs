import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { ABOUT_CONTENT, splitParagraphs, splitTextWithLinks } from '../src/ui/aboutContent.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const motives = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/motives.json'), 'utf8'));
const transitions = JSON.parse(fs.readFileSync(path.join(ROOT, 'public/data/transitions.json'), 'utf8'));

const VALID_FAMILIES = new Set(['nature', 'forest', 'gods', 'heroic', 'doom']);
const VALID_INSTRUMENTS = new Set(['brass', 'strings', 'woodwinds', 'harp']);

test('motives.json contains 140+ unique, well-formed motifs', () => {
  assert.ok(Array.isArray(motives), 'motives.json must be an array');
  assert.ok(motives.length >= 140, `expected >= 140 motifs, got ${motives.length}`);

  const seenIds = new Set();
  for (const m of motives) {
    assert.ok(m.id && typeof m.id === 'string', 'motif must have string id');
    assert.ok(!seenIds.has(m.id), `duplicate motif id: ${m.id}`);
    seenIds.add(m.id);

    assert.ok(m.name && typeof m.name === 'string', `${m.id}: missing name`);
    assert.ok(VALID_FAMILIES.has(m.family), `${m.id}: invalid family ${m.family}`);
    assert.ok(VALID_INSTRUMENTS.has(m.defaultInstrument), `${m.id}: invalid instrument ${m.defaultInstrument}`);
    assert.ok(Number.isFinite(m.bpm) && m.bpm >= 30 && m.bpm <= 260, `${m.id}: invalid bpm ${m.bpm}`);
    assert.ok(Number.isFinite(m.totalBeats) && m.totalBeats >= 1, `${m.id}: invalid totalBeats ${m.totalBeats}`);
    assert.ok(Number.isInteger(m.transpose) && m.transpose >= 0 && m.transpose <= 11, `${m.id}: invalid transpose ${m.transpose}`);
    assert.ok(Array.isArray(m.timeSignature) && m.timeSignature.length === 2, `${m.id}: invalid timeSignature`);
    assert.ok(Array.isArray(m.parts) && m.parts.length >= 1, `${m.id}: must have >= 1 part`);

    let eventCount = 0;
    for (const part of m.parts) {
      assert.ok(Array.isArray(part.events), `${m.id}: part.events must be an array`);
      for (const ev of part.events) {
        eventCount++;
        assert.ok(Number.isFinite(ev.beat) && ev.beat >= 0, `${m.id}: invalid event beat ${ev.beat}`);
        assert.ok(Number.isFinite(ev.dur) && ev.dur > 0 && ev.dur <= 64, `${m.id}: invalid event dur ${ev.dur}`);
        assert.ok(Array.isArray(ev.midi) && ev.midi.length >= 1, `${m.id}: event must have >= 1 midi note`);
        for (const note of ev.midi) {
          assert.ok(
            Number.isInteger(note) && note >= 21 && note <= 108,
            `${m.id}: midi note ${note} out of orchestral range [21..108]`
          );
        }
      }
    }
    assert.ok(eventCount > 0, `${m.id}: motif has zero note events`);
  }
});

test('16th-note regression: iconic motifs (Walküren, Siegfried Horn, Valhalla) have expected lengths', () => {
  const byId = new Map(motives.map((m) => [m.id, m]));
  // Guards against the muscript '16' -> 1+6 tuplet bug
  const walkuren = byId.get('pjb-d22');
  const horn = byId.get('pjb-d48');
  const valhalla = byId.get('pjb-d63');

  assert.ok(walkuren, 'Walküren (pjb-d22) must exist');
  assert.ok(horn, "Siegfried's horn (pjb-d48) must exist");
  assert.ok(valhalla, 'Valhalla (pjb-d63) must exist');

  assert.ok(walkuren.totalBeats <= 12, `Walküren totalBeats too long (${walkuren.totalBeats})`);
  assert.ok(horn.totalBeats <= 8, `Siegfried's horn totalBeats too long (${horn.totalBeats})`);
  assert.ok(valhalla.totalBeats <= 8, `Valhalla totalBeats too long (${valhalla.totalBeats})`);
});

test('transitions.json has zero dangling motif references or self-loops', () => {
  const validIds = new Set(motives.map((m) => m.id));

  assert.ok(transitions.stats.scenes === 37, `expected 37 scenes, got ${transitions.stats.scenes}`);
  assert.ok(transitions.stats.uniqueTransitions >= 500, 'expected >= 500 unique transitions');

  // Check full transition map
  for (const [src, edges] of Object.entries(transitions.full)) {
    assert.ok(validIds.has(src), `dangling source in transitions.full: ${src}`);
    for (const [dst, weight] of Object.entries(edges)) {
      assert.ok(validIds.has(dst), `dangling target in transitions.full: ${src} -> ${dst}`);
      assert.notEqual(src, dst, `unexpected self-loop in transitions.full: ${src}`);
      assert.ok(Number.isFinite(weight) && weight > 0, `invalid edge weight ${src} -> ${dst}: ${weight}`);
    }
  }

  // Check co-occurrence map
  for (const [a, peers] of Object.entries(transitions.cooccurrence)) {
    assert.ok(validIds.has(a), `dangling motif in cooccurrence: ${a}`);
    for (const [b, weight] of Object.entries(peers)) {
      assert.ok(validIds.has(b), `dangling peer in cooccurrence: ${a} <-> ${b}`);
      assert.ok(weight > 0, `invalid cooccurrence weight: ${a} <-> ${b}`);
    }
  }

  // Check all 4 operas
  for (const operaKey of ['rheingold', 'walkure', 'siegfried', 'gotterdammerung']) {
    const opera = transitions.operas[operaKey];
    assert.ok(opera, `missing opera subgraph: ${operaKey}`);
    assert.ok(opera.scenes > 0, `${operaKey}: must have > 0 scenes`);
    assert.ok(opera.motifs.length >= 30, `${operaKey}: expected >= 30 motifs, got ${opera.motifs.length}`);
    for (const id of opera.motifs) {
      assert.ok(validIds.has(id), `${operaKey}: dangling motif ${id}`);
    }
  }
});

test('About & Contact content and index.html modal hooks are well-formed', () => {
  assert.ok(ABOUT_CONTENT.title && ABOUT_CONTENT.title.length > 0, 'missing About title');
  assert.ok(Array.isArray(ABOUT_CONTENT.intro) && ABOUT_CONTENT.intro.length >= 1, 'missing About intro');
  assert.ok(Array.isArray(ABOUT_CONTENT.sections) && ABOUT_CONTENT.sections.length >= 1, 'missing About sections');
  assert.equal(ABOUT_CONTENT.contactEmail, 'contact@endless-ring.com');

  const html = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
  for (const id of ['open-about-btn', 'about-modal', 'close-about-btn', 'about-email-link', 'copy-contact-btn']) {
    assert.ok(html.includes(`id="${id}"`), `index.html missing #${id}`);
  }

  const spiderSection = ABOUT_CONTENT.sections.find((s) => s.body.includes('spiderhats.com'));
  assert.ok(spiderSection, 'expected spiderhats.com section in ABOUT_CONTENT');
  const parts = splitTextWithLinks(spiderSection.body);
  const link = parts.find((p) => p.type === 'link');
  assert.ok(link, 'expected spiderhats.com to be parsed as a link');
  assert.equal(link.href, 'https://spiderhats.com');
  assert.equal(link.label, 'spiderhats.com');

  assert.deepEqual(splitParagraphs('A\n\nB\n\n\nC'), ['A', 'B', 'C']);
  const howItWorks = ABOUT_CONTENT.sections.find((s) => s.heading === 'How It Works');
  assert.ok(howItWorks, 'expected How It Works section in ABOUT_CONTENT');
  const howItWorksParas = splitParagraphs(howItWorks.body);
  assert.equal(howItWorksParas.length, 2, 'expected How It Works to contain 2 paragraphs');
  assert.ok(howItWorksParas.every((p) => p.length > 0), 'expected non-empty paragraphs');
});

test('all pluggable packs (ring, bach, mahler, stravinsky, tchaikovsky, impressionism) pass motif & transition integrity checks', () => {
  const indexPath = path.join(ROOT, 'public/data/packs/index.json');
  const packIndex = JSON.parse(fs.readFileSync(indexPath, 'utf8'));
  const packIds = packIndex.map((p) => p.id);
  for (const required of ['ring', 'bach', 'mahler', 'stravinsky', 'tchaikovsky', 'impressionism']) {
    assert.ok(packIds.includes(required), `packs/index.json missing ${required}`);
  }

  for (const entry of packIndex) {
    const manifestPath = path.join(ROOT, 'public', entry.path.replace(/^\.\//, ''));
    const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
    assert.equal(manifest.id, entry.id);
    assert.ok(Array.isArray(manifest.families) && manifest.families.length >= 3, `${entry.id}: missing families`);
    assert.ok(Array.isArray(manifest.journeys) && manifest.journeys.length >= 2, `${entry.id}: missing journeys`);

    const famIds = new Set(manifest.families.map((f) => f.id));
    const motivesPath = path.join(ROOT, 'public', manifest.motivesUrl.replace(/^\.\//, ''));
    const packMotives = JSON.parse(fs.readFileSync(motivesPath, 'utf8'));
    assert.ok(packMotives.length >= 16, `${entry.id}: expected >= 16 motifs, got ${packMotives.length}`);

    const seen = new Set();
    for (const m of packMotives) {
      assert.ok(!seen.has(m.id), `${entry.id}: duplicate motif ${m.id}`);
      seen.add(m.id);
      assert.ok(famIds.has(m.family), `${entry.id}/${m.id}: unknown family ${m.family}`);
      assert.ok(VALID_INSTRUMENTS.has(m.defaultInstrument), `${entry.id}/${m.id}: invalid instrument`);
      assert.ok(m.totalBeats >= 1, `${entry.id}/${m.id}: invalid totalBeats`);
      for (const part of m.parts) {
        for (const ev of part.events) {
          assert.ok(ev.dur > 0 && ev.dur <= 64, `${entry.id}/${m.id}: invalid dur ${ev.dur}`);
          for (const note of ev.midi) {
            assert.ok(Number.isInteger(note) && note >= 21 && note <= 108, `${entry.id}/${m.id}: MIDI ${note} out of range`);
          }
        }
      }
    }

    const transPath = path.join(ROOT, 'public', manifest.transitionsUrl.replace(/^\.\//, ''));
    const packTrans = JSON.parse(fs.readFileSync(transPath, 'utf8'));
    for (const [src, edges] of Object.entries(packTrans.full || {})) {
      assert.ok(seen.has(src), `${entry.id}: dangling transition source ${src}`);
      for (const [dst, w] of Object.entries(edges)) {
        assert.ok(seen.has(dst), `${entry.id}: dangling transition target ${src} -> ${dst}`);
        assert.notEqual(src, dst, `${entry.id}: self-loop on ${src}`);
        assert.ok(w > 0, `${entry.id}: invalid edge weight ${src} -> ${dst}`);
      }
    }

    if (entry.id === 'bach') {
      assert.ok(packMotives.length >= 100, `Bach pack should have >= 100 motifs, got ${packMotives.length}`);
      const byId = new Map(packMotives.map((m) => [m.id, m]));
      for (const [a, peers] of Object.entries(packTrans.cooccurrence || {})) {
        for (const b of Object.keys(peers)) {
          assert.equal(
            byId.get(a).meterGroup,
            byId.get(b).meterGroup,
            `Bach co-occurrence should match meterGroup: ${a} (${byId.get(a).meterGroup}) vs ${b} (${byId.get(b).meterGroup})`
          );
        }
      }
    }

    if (entry.id === 'mahler') {
      assert.ok(packMotives.length >= 55, `Mahler pack should have >= 55 motifs, got ${packMotives.length}`);
      assert.ok(seen.has('mahler-10-viola'), 'Mahler pack should include Symphony No. 10 Viola Soliloquy');
      assert.ok(seen.has('mahler-ruckert-welt'), 'Mahler pack should include Ich bin der Welt abhanden gekommen');
      const byId = new Map(packMotives.map((m) => [m.id, m]));
      for (const [a, peers] of Object.entries(packTrans.cooccurrence || {})) {
        for (const b of Object.keys(peers)) {
          assert.equal(
            byId.get(a).meterGroup,
            byId.get(b).meterGroup,
            `Mahler co-occurrence should match meterGroup: ${a} vs ${b}`
          );
        }
      }
    }

    if (entry.id === 'stravinsky') {
      assert.ok(packMotives.length >= 55, `Stravinsky pack should have >= 55 motifs, got ${packMotives.length}`);
      const psalmsMotifs = packMotives.filter((m) => m.family === 'psalms');
      assert.ok(psalmsMotifs.length >= 14, `expected >= 14 Symphony of Psalms motifs, got ${psalmsMotifs.length}`);
      assert.ok(seen.has('strav-psalms-chord'), 'Stravinsky pack should include Symphony of Psalms opening chord');
      assert.ok(seen.has('strav-psalms-expectans'), 'Stravinsky pack should include Expectans Expectavi choral fugue');
      assert.ok(seen.has('strav-psalms-laudate'), 'Stravinsky pack should include Symphony of Psalms Laudate Dominum');
      const byId = new Map(packMotives.map((m) => [m.id, m]));
      for (const [a, peers] of Object.entries(packTrans.cooccurrence || {})) {
        for (const b of Object.keys(peers)) {
          assert.equal(
            byId.get(a).meterGroup,
            byId.get(b).meterGroup,
            `Stravinsky co-occurrence should match meterGroup: ${a} vs ${b}`
          );
        }
      }
    }
    if (entry.id === 'tchaikovsky') {
      assert.ok(packMotives.length >= 55, `Tchaikovsky pack should have >= 55 motifs, got ${packMotives.length}`);
      assert.ok(seen.has('tchaik-nut-sugarplum'), 'Tchaikovsky pack should include Sugar Plum Fairy');
      assert.ok(seen.has('tchaik-swan-theme'), 'Tchaikovsky pack should include Swan Theme');
      assert.ok(seen.has('tchaik-beauty-waltz'), 'Tchaikovsky pack should include Garland Waltz');
      const byId = new Map(packMotives.map((m) => [m.id, m]));
      for (const [a, peers] of Object.entries(packTrans.cooccurrence || {})) {
        for (const b of Object.keys(peers)) {
          assert.equal(byId.get(a).meterGroup, byId.get(b).meterGroup, `Tchaikovsky co-occurrence meter mismatch: ${a} vs ${b}`);
        }
      }
    }

    if (entry.id === 'impressionism') {
      assert.ok(packMotives.length >= 55, `Impressionism pack should have >= 55 motifs, got ${packMotives.length}`);
      assert.ok(seen.has('deb-clair-de-lune'), 'Impressionism pack should include Clair de Lune');
      assert.ok(seen.has('deb-cathedrale'), 'Impressionism pack should include Sunken Cathedral');
      assert.ok(seen.has('rav-daphnis-daybreak'), 'Impressionism pack should include Daphnis Daybreak');
      assert.ok(seen.has('rav-bolero-a'), 'Impressionism pack should include Boléro');
      const byId = new Map(packMotives.map((m) => [m.id, m]));
      for (const [a, peers] of Object.entries(packTrans.cooccurrence || {})) {
        for (const b of Object.keys(peers)) {
          assert.equal(byId.get(a).meterGroup, byId.get(b).meterGroup, `Impressionism co-occurrence meter mismatch: ${a} vs ${b}`);
        }
      }
    }
  }
});


