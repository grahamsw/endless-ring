/**
 * Editable copy for the "About The Endless Ring" modal.
 * Edit any text here to update the About panel without touching HTML or CSS.
 */
export const ABOUT_CONTENT = {
  title: 'About The Endless Ring',
  subtitle: 'If you love the Ring Cycle but just wish it was longer',
  intro: [
    'A full staging of Richard Wagner’s Der Ring des Nibelungen takes roughly fifteen hours. The Endless Ring weaves 148 of its leitmotifs into an infinite, generative Web Audio performance that transposes, layers, pivots, and breathes forever in your browser—with zero downloaded audio samples.',
    'What began as a SuperCollider experiment built from hand-transcribed motifs has grown into a live interactive orchestra: part Bayreuth pit, part Wendy Carlos analog Moog, and part Markovian musical dream.',
  ],
  sections: [
    {
      heading: 'How It Works',
      body: 'Every note is synthesized live in your browser using pure Web Audio—switchable on the fly between Bayreuth Pit, Switched-On Wagner (a Minimoog-inspired analog synth), and Cathedral Organ. Motifs are chosen using a Markov chain and scene co-occurrence map trained on all 37 scenes of the Ring, joined by common-tone Wagnerian pivot modulations and phrase-end dovetailing.',
    },
    {
      heading: 'Playing the Constellation',
      body: 'Click any star on the ring (or search the 148 Motifs index) to summon a motif into the mix. Shift+Click stars—or toggle family pills in the top-right—to build a Focus pool, then dial the Focus slider from loose inspiration to strict repetition. Pin any active motif with ★ or click its instrument tag to re-orchestrate it live.',
    },
    {
      heading: 'Credits & Sources',
      body: 'Music by Richard Wagner (1848–1874, public domain). Core motif numbering and taxonomy adapted from Deryck Cooke’s An Introduction to Der Ring des Nibelungen, combined with public muscript transcriptions from Peter Billam’s Ring leitmotif archive.',
    },
    {
      heading: 'Part of the Spiderhats Universe of Unnecessary Content',
      body: 'If you like this sort of thing take a look at https://spiderhats.com, and please get in touch',
    },
  ],
  contactHeading: 'Say Hello',
  contactPrompt: 'Found a favorite combination, spotted a stray note, or just want to say hi?',
  contactEmail: 'contact@endless-ring.com',
  repoUrl: 'https://github.com/grahamsw/endless-ring',
  repoLabel: 'View source & issues on GitHub',
};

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

