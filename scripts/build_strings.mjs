#!/usr/bin/env node
/**
 * Compiles content/strings.md into src/ui/strings.generated.js with strict validation.
 *
 * Usage:
 *   node scripts/build_strings.mjs          # regenerate src/ui/strings.generated.js
 *   node scripts/build_strings.mjs --check  # fail if generated file is out of date
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');

export const STRINGS_MD_PATH = path.join(ROOT, 'content', 'strings.md');
export const GENERATED_JS_PATH = path.join(ROOT, 'src', 'ui', 'strings.generated.js');
export const INDEX_HTML_PATH = path.join(ROOT, 'index.html');
export const PACKS_INDEX_PATH = path.join(ROOT, 'public', 'data', 'packs', 'index.json');

const REQUIRED_PACK_FIELDS = [
  'selectorName',
  'title',
  'tagline',
  'heroCta',
  'heroHint',
  'emptyNote',
  'pedalLabel',
];

const REQUIRED_ABOUT_FIELDS = [
  'title',
  'subtitle',
  'contactHeading',
  'contactPrompt',
  'contactEmail',
  'repoUrl',
  'repoLabel',
];

const KV_LINE_RE = /^-\s+`([^`]+)`:\s*(.+)$/;

/**
 * Parses content/strings.md into { UI_STRINGS, PACK_COPY, ABOUT_CONTENT }.
 * Throws descriptive errors with line numbers on malformed syntax or duplicate keys.
 */
export function parseStringsMarkdown(markdown) {
  const lines = markdown.replace(/\r\n/g, '\n').split('\n');

  const uiStrings = {};
  const packCopy = {};
  const about = {
    intro: [],
    sections: [],
  };

  let mode = 'preamble'; // 'ui' | 'composers' | 'about'
  let currentPackId = null;
  let currentAboutBlock = null; // null | { type: 'intro' } | { type: 'section', heading, lines }
  let introParagraphLines = [];

  const flushAboutParagraph = () => {
    if (!currentAboutBlock) return;
    if (currentAboutBlock.type === 'intro') {
      const text = introParagraphLines.join(' ').trim();
      if (text) about.intro.push(text);
      introParagraphLines = [];
    } else if (currentAboutBlock.type === 'section') {
      const body = currentAboutBlock.lines
        .join('\n')
        .split(/\n\s*\n/)
        .map((p) => p.replace(/\s+/g, ' ').trim())
        .filter(Boolean)
        .join('\n\n');
      if (!body) {
        throw new Error(`About section "${currentAboutBlock.heading}" has an empty body`);
      }
      about.sections.push({ heading: currentAboutBlock.heading, body });
    }
    currentAboutBlock = null;
  };

  for (let i = 0; i < lines.length; i++) {
    const lineNum = i + 1;
    const raw = lines[i];
    const trimmed = raw.trim();

    if (trimmed.startsWith('## ')) {
      flushAboutParagraph();
      const heading = trimmed.slice(3).trim();
      currentPackId = null;
      if (heading === 'Composers') {
        mode = 'composers';
      } else if (heading === 'About') {
        mode = 'about';
      } else {
        mode = 'ui';
      }
      continue;
    }

    if (trimmed.startsWith('### ')) {
      const sub = trimmed.slice(4).trim();
      if (mode === 'composers') {
        if (!/^[a-z0-9_-]+$/.test(sub)) {
          throw new Error(`Line ${lineNum}: Invalid composer pack ID "${sub}"`);
        }
        if (packCopy[sub]) {
          throw new Error(`Line ${lineNum}: Duplicate composer section "### ${sub}"`);
        }
        currentPackId = sub;
        packCopy[sub] = { journeys: {}, families: {} };
        continue;
      }
      if (mode === 'about') {
        flushAboutParagraph();
        if (sub === 'Intro') {
          currentAboutBlock = { type: 'intro' };
        } else if (sub.startsWith('Section:')) {
          const heading = sub.slice('Section:'.length).trim();
          if (!heading) {
            throw new Error(`Line ${lineNum}: Missing heading after "### Section:"`);
          }
          currentAboutBlock = { type: 'section', heading, lines: [] };
        } else {
          throw new Error(`Line ${lineNum}: Unknown About subsection "### ${sub}" (use "### Intro" or "### Section: <Heading>")`);
        }
        continue;
      }
    }

    // Handle About prose blocks
    if (mode === 'about' && currentAboutBlock) {
      if (currentAboutBlock.type === 'intro') {
        if (trimmed === '' || trimmed === '---') {
          const text = introParagraphLines.join(' ').trim();
          if (text) about.intro.push(text);
          introParagraphLines = [];
        } else {
          introParagraphLines.push(trimmed);
        }
      } else {
        if (trimmed !== '---') {
          currentAboutBlock.lines.push(raw);
        }
      }
      continue;
    }

    if (trimmed === '' || trimmed === '---' || trimmed.startsWith('# ')) {
      continue;
    }

    if (mode === 'preamble') {
      continue;
    }

    const match = trimmed.match(KV_LINE_RE);
    if (!match) {
      throw new Error(`Line ${lineNum}: Expected "- \`key\`: value" bullet, got: ${trimmed}`);
    }

    const [, key, rawValue] = match;
    const value = rawValue.trim();
    if (!value) {
      throw new Error(`Line ${lineNum}: Empty value for key "${key}"`);
    }

    if (mode === 'ui') {
      if (Object.prototype.hasOwnProperty.call(uiStrings, key)) {
        throw new Error(`Line ${lineNum}: Duplicate UI string key "${key}"`);
      }
      uiStrings[key] = value;
    } else if (mode === 'composers') {
      if (!currentPackId) {
        throw new Error(`Line ${lineNum}: Key "${key}" appears before any "### <packId>" heading`);
      }
      const pack = packCopy[currentPackId];
      if (key.startsWith('journey.')) {
        const jId = key.slice('journey.'.length);
        if (pack.journeys[jId]) {
          throw new Error(`Line ${lineNum}: Duplicate journey key "${key}" in pack "${currentPackId}"`);
        }
        pack.journeys[jId] = value;
      } else if (key.startsWith('family.')) {
        const fId = key.slice('family.'.length);
        if (pack.families[fId]) {
          throw new Error(`Line ${lineNum}: Duplicate family key "${key}" in pack "${currentPackId}"`);
        }
        pack.families[fId] = value;
      } else {
        if (Object.prototype.hasOwnProperty.call(pack, key)) {
          throw new Error(`Line ${lineNum}: Duplicate key "${key}" in pack "${currentPackId}"`);
        }
        pack[key] = value;
      }
    } else if (mode === 'about') {
      if (Object.prototype.hasOwnProperty.call(about, key)) {
        throw new Error(`Line ${lineNum}: Duplicate About key "${key}"`);
      }
      about[key] = value;
    }
  }

  flushAboutParagraph();

  // Validate About metadata
  for (const field of REQUIRED_ABOUT_FIELDS) {
    if (!about[field]) {
      throw new Error(`About section is missing required field "${field}"`);
    }
  }
  if (about.intro.length === 0) {
    throw new Error('About section must include at least one paragraph under "### Intro"');
  }

  return { UI_STRINGS: uiStrings, PACK_COPY: packCopy, ABOUT_CONTENT: about };
}

/**
 * Extracts all data-str, data-str-title, and data-str-placeholder keys from index.html.
 */
export function extractHtmlStringKeys(html) {
  const keys = new Set();
  const attrRe = /data-str(?:-(?:title|placeholder))?="([^"]+)"/g;
  for (const m of html.matchAll(attrRe)) {
    keys.add(m[1]);
  }
  return [...keys];
}

/**
 * Validates parsed strings against index.html and public/data/packs/index.json.
 */
export function validateStrings(parsed, { html, packsIndex } = {}) {
  const errors = [];

  if (html) {
    for (const key of extractHtmlStringKeys(html)) {
      if (!Object.prototype.hasOwnProperty.call(parsed.UI_STRINGS, key)) {
        errors.push(`index.html references missing string key "${key}"`);
      }
    }
  }

  if (Array.isArray(packsIndex)) {
    const knownPackIds = new Set(packsIndex.map((p) => p.id));
    for (const packId of knownPackIds) {
      const entry = parsed.PACK_COPY[packId];
      if (!entry) {
        errors.push(`content/strings.md is missing "### ${packId}" under "## Composers"`);
        continue;
      }
      for (const field of REQUIRED_PACK_FIELDS) {
        if (!entry[field]) {
          errors.push(`Composer "${packId}" is missing required field "${field}"`);
        }
      }
    }
    for (const packId of Object.keys(parsed.PACK_COPY)) {
      if (!knownPackIds.has(packId)) {
        errors.push(`content/strings.md defines unknown composer pack "${packId}" not in packs/index.json`);
      }
    }
  }

  if (errors.length > 0) {
    throw new Error(`String resource validation failed:\n  - ${errors.join('\n  - ')}`);
  }
}

export function renderGeneratedModule(parsed) {
  return [
    '// AUTO-GENERATED from content/strings.md — do not edit directly.',
    '// Edit content/strings.md and run `npm run sync:strings` (or `npm run build`).',
    '',
    `export const UI_STRINGS = ${JSON.stringify(parsed.UI_STRINGS, null, 2)};`,
    '',
    `export const PACK_COPY = ${JSON.stringify(parsed.PACK_COPY, null, 2)};`,
    '',
    `export const ABOUT_CONTENT = ${JSON.stringify(parsed.ABOUT_CONTENT, null, 2)};`,
    '',
  ].join('\n');
}

function main() {
  const checkOnly = process.argv.includes('--check');
  const markdown = fs.readFileSync(STRINGS_MD_PATH, 'utf8');
  const html = fs.existsSync(INDEX_HTML_PATH) ? fs.readFileSync(INDEX_HTML_PATH, 'utf8') : '';
  const packsIndex = fs.existsSync(PACKS_INDEX_PATH)
    ? JSON.parse(fs.readFileSync(PACKS_INDEX_PATH, 'utf8'))
    : [];

  const parsed = parseStringsMarkdown(markdown);
  validateStrings(parsed, { html, packsIndex });

  const output = renderGeneratedModule(parsed);

  if (checkOnly) {
    const existing = fs.existsSync(GENERATED_JS_PATH) ? fs.readFileSync(GENERATED_JS_PATH, 'utf8') : '';
    if (existing !== output) {
      console.error('src/ui/strings.generated.js is out of sync with content/strings.md. Run `npm run sync:strings`.');
      process.exit(1);
    }
    console.log('strings.generated.js is up to date.');
    return;
  }

  fs.writeFileSync(GENERATED_JS_PATH, output, 'utf8');
  const uiCount = Object.keys(parsed.UI_STRINGS).length;
  const packCount = Object.keys(parsed.PACK_COPY).length;
  console.log(`Compiled content/strings.md -> src/ui/strings.generated.js (${uiCount} UI strings, ${packCount} composers, ${parsed.ABOUT_CONTENT.sections.length} About sections).`);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main();
}
