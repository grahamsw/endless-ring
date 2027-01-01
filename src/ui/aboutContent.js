/**
 * Editable copy for the "About The Endless Ring" modal.
 * Authoritative source: content/strings.md (compiled via `npm run sync:strings`).
 */
export { ABOUT_CONTENT } from './strings.generated.js';

/**
 * Splits multi-paragraph prose separated by blank lines into clean paragraph strings.
 */
export function splitParagraphs(text) {
  return String(text || '')
    .split(/\n\n+/)
    .map((p) => p.trim())
    .filter(Boolean);
}

/**
 * Splits plain prose into text and link segments for safe DOM rendering.
 * Strips trailing sentence punctuation (e.g. "https://spiderhats.com,") from URLs.
 */
export function splitTextWithLinks(text) {
  const urlRe = /https?:\/\/[^\s]+/g;
  const parts = [];
  let lastIndex = 0;

  for (const match of text.matchAll(urlRe)) {
    const start = match.index;
    if (start > lastIndex) {
      parts.push({ type: 'text', value: text.slice(lastIndex, start) });
    }
    let url = match[0];
    let trailing = '';
    while (url.length > 0 && /[.,;:!?)]$/.test(url)) {
      trailing = url.slice(-1) + trailing;
      url = url.slice(0, -1);
    }
    const label = url.replace(/^https?:\/\//, '');
    parts.push({ type: 'link', href: url, label });
    if (trailing) {
      parts.push({ type: 'text', value: trailing });
    }
    lastIndex = start + match[0].length;
  }

  if (lastIndex < text.length) {
    parts.push({ type: 'text', value: text.slice(lastIndex) });
  }
  return parts;
}

