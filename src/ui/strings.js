/**
 * Runtime accessor and DOM hydration helpers for compiled Markdown string resources.
 * Source of truth: content/strings.md (compiled via `npm run sync:strings`).
 */
import { UI_STRINGS, PACK_COPY, ABOUT_CONTENT } from './strings.generated.js';

export { UI_STRINGS, PACK_COPY, ABOUT_CONTENT };

/**
 * Looks up a UI string by key, falling back to `fallback` or the key itself.
 */
export function t(key, fallback = key) {
  return Object.prototype.hasOwnProperty.call(UI_STRINGS, key) ? UI_STRINGS[key] : fallback;
}

/**
 * Returns the compiled copy object for a composer pack ID, or null if absent.
 */
export function getPackCopy(packId) {
  return PACK_COPY[packId] || null;
}

/**
 * Hydrates declarative `data-str`, `data-str-title`, and `data-str-placeholder`
 * attributes across a DOM subtree from `UI_STRINGS`.
 */
export function applyStrings(root = document) {
  for (const el of root.querySelectorAll('[data-str]')) {
    const key = el.getAttribute('data-str');
    if (key && Object.prototype.hasOwnProperty.call(UI_STRINGS, key)) {
      el.textContent = UI_STRINGS[key];
    }
  }
  for (const el of root.querySelectorAll('[data-str-title]')) {
    const key = el.getAttribute('data-str-title');
    if (key && Object.prototype.hasOwnProperty.call(UI_STRINGS, key)) {
      el.title = UI_STRINGS[key];
    }
  }
  for (const el of root.querySelectorAll('[data-str-placeholder]')) {
    const key = el.getAttribute('data-str-placeholder');
    if (key && Object.prototype.hasOwnProperty.call(UI_STRINGS, key)) {
      el.placeholder = UI_STRINGS[key];
    }
  }
}

/**
 * Safely populates an element with plain text plus **bold** inline spans (no raw HTML).
 */
export function setFormattedNote(el, text) {
  el.textContent = '';
  const re = /\*\*([^*]+)\*\*/g;
  let lastIndex = 0;
  for (const match of String(text || '').matchAll(re)) {
    if (match.index > lastIndex) {
      el.appendChild(document.createTextNode(text.slice(lastIndex, match.index)));
    }
    const strong = document.createElement('strong');
    strong.textContent = match[1];
    el.appendChild(strong);
    lastIndex = match.index + match[0].length;
  }
  if (lastIndex < String(text || '').length) {
    el.appendChild(document.createTextNode(text.slice(lastIndex)));
  }
}
