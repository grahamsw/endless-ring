import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {
  STRINGS_MD_PATH,
  GENERATED_JS_PATH,
  INDEX_HTML_PATH,
  PACKS_INDEX_PATH,
  parseStringsMarkdown,
  extractHtmlStringKeys,
  validateStrings,
  renderGeneratedModule,
} from '../scripts/build_strings.mjs';
import { UI_STRINGS, PACK_COPY, ABOUT_CONTENT, t, getPackCopy } from '../src/ui/strings.js';

test('content/strings.md compiles cleanly and matches src/ui/strings.generated.js', () => {
  const markdown = fs.readFileSync(STRINGS_MD_PATH, 'utf8');
  const html = fs.readFileSync(INDEX_HTML_PATH, 'utf8');
  const packsIndex = JSON.parse(fs.readFileSync(PACKS_INDEX_PATH, 'utf8'));

  const parsed = parseStringsMarkdown(markdown);
  validateStrings(parsed, { html, packsIndex });

  const expectedModule = renderGeneratedModule(parsed);
  const actualModule = fs.readFileSync(GENERATED_JS_PATH, 'utf8');
  assert.equal(
    actualModule,
    expectedModule,
    'src/ui/strings.generated.js is out of sync with content/strings.md — run `npm run sync:strings`'
  );
});

test('every data-str* key in index.html exists in UI_STRINGS', () => {
  const html = fs.readFileSync(INDEX_HTML_PATH, 'utf8');
  const keys = extractHtmlStringKeys(html);
  assert.ok(keys.length >= 40, `Expected 40+ data-str keys in index.html, got ${keys.length}`);
  for (const key of keys) {
    assert.ok(
      Object.prototype.hasOwnProperty.call(UI_STRINGS, key),
      `Missing UI string key "${key}" referenced by index.html`
    );
    assert.ok(t(key).length > 0, `Empty value for UI string key "${key}"`);
  }
});

test('every composer pack in packs/index.json has complete copy, journeys, and families in content/strings.md', () => {
  const packsIndex = JSON.parse(fs.readFileSync(PACKS_INDEX_PATH, 'utf8'));
  for (const entry of packsIndex) {
    const copy = getPackCopy(entry.id);
    assert.ok(copy, `Missing PACK_COPY for "${entry.id}"`);
    assert.ok(copy.title && copy.tagline && copy.heroCta && copy.heroHint && copy.emptyNote);

    const packPath = path.join(path.dirname(PACKS_INDEX_PATH), entry.id, 'pack.json');
    const packJson = JSON.parse(fs.readFileSync(packPath, 'utf8'));
    for (const j of packJson.journeys || []) {
      assert.ok(
        copy.journeys?.[j.id],
        `Pack "${entry.id}" is missing journey.${j.id} in content/strings.md`
      );
    }
    for (const f of packJson.families || []) {
      assert.ok(
        copy.families?.[f.id],
        `Pack "${entry.id}" is missing family.${f.id} in content/strings.md`
      );
    }
  }
  assert.ok(ABOUT_CONTENT.sections.length >= 3);
  assert.ok(Object.keys(PACK_COPY).length === packsIndex.length);
});

test('parseStringsMarkdown rejects duplicate keys and malformed lines', () => {
  assert.throws(
    () =>
      parseStringsMarkdown(`## Header\n- \`a\`: First\n- \`a\`: Duplicate\n`),
    /Duplicate UI string key/
  );
  assert.throws(
    () => parseStringsMarkdown(`## Header\nnot a valid bullet\n`),
    /Expected "- `key`: value"/
  );
  assert.throws(
    () =>
      validateStrings(
        { UI_STRINGS: {}, PACK_COPY: {}, ABOUT_CONTENT: {} },
        { html: '<span data-str="missing.key">x</span>' }
      ),
    /missing string key "missing.key"/
  );
});
