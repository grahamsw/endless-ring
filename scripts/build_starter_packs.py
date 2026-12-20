#!/usr/bin/env python3
"""
Builds the pluggable pack manifests and starter packs for The Endless Ring:
  - public/data/packs/index.json
  - public/data/packs/ring/pack.json       (points to existing 148-motif Ring data)
  - public/data/packs/bach/                (20 iconic Bach motifs + transitions)
  - public/data/packs/mahler/              (20 iconic Mahler motifs + transitions)
  - public/data/packs/stravinsky/          (20 iconic Stravinsky motifs incl. Symphony of Psalms)

All works included are in the US public domain (Bach d. 1750, Mahler d. 1911,
Stravinsky works 1910-1930: Firebird 1910, Petrushka 1911, Rite of Spring 1913,
L'Histoire du Soldat 1918, Symphony of Psalms 1930).
"""

import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKS_DIR = ROOT / "public" / "data" / "packs"

NOTE_SEMITONES = {
    "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3,
    "E": 4, "Fb": 4, "E#": 5, "F": 5, "F#": 6, "Gb": 6,
    "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10,
    "B": 11, "Cb": 11, "B#": 0,
}


def note_to_midi(token: str) -> int:
    m = re.match(r"^([A-G][#b]?)(-?\d)$", token.strip())
    if not m:
        raise ValueError(f"Invalid note token: {token!r}")
    pitch, octave = m.group(1), int(m.group(2))
    midi = (octave + 1) * 12 + NOTE_SEMITONES[pitch]
    if not (21 <= midi <= 108):
        raise ValueError(f"MIDI note out of bounds [21..108]: {token} -> {midi}")
    return midi


def build_part(seq):
    """
    Converts a list of (note_or_chord_or_None, duration_beats) into normalized
    {events: [{beat, midi, dur}]} format.
    """
    events = []
    beat = 0.0
    for item, dur in seq:
        dur = float(dur)
        if item is not None:
            if isinstance(item, str):
                midi = [note_to_midi(item)]
            else:
                midi = sorted(note_to_midi(n) for n in item)
            events.append({
                "beat": round(beat, 4),
                "midi": midi,
                "dur": round(dur, 4),
            })
        beat += dur
    return {"events": events}, beat


def make_motif(
    *,
    id: str,
    exNumber: str,
    name: str,
    opera: str,
    family: str,
    mood: float,
    defaultInstrument: str,
    key: str,
    transpose: int,
    bpm: int,
    timeSignature: list,
    description: str,
    parts_spec: list,
    source: str,
    group: str = "",
):
    parts = []
    all_midis = []
    max_beat = 0.0
    for spec in parts_spec:
        part, end_beat = build_part(spec)
        parts.append(part)
        max_beat = max(max_beat, end_beat)
        for ev in part["events"]:
            all_midis.extend(ev["midi"])

    num, den = timeSignature
    meter_group = "compound" if (den == 8 and num in (6, 9, 12)) else ("triple" if num == 3 else "duple")
    return {
        "id": id,
        "exNumber": exNumber,
        "name": name,
        "opera": opera,
        "family": family,
        "mood": mood,
        "defaultInstrument": defaultInstrument,
        "key": key,
        "transpose": transpose,
        "bpm": bpm,
        "timeSignature": timeSignature,
        "meterGroup": meter_group,
        "totalBeats": round(max(1.0, max_beat), 4),
        "pitchRange": [min(all_midis), max(all_midis)],
        "description": description,
        "parts": parts,
        "source": source,
        "_group": group,
    }


def build_transitions_for_pack(motives, journeys_map, curated_edges=None):
    """
    Builds a rich, zero-dangling-ref Markov transition & co-occurrence graph for a pack:
    - Curated musical affinities get high weight (3.0–5.0)
    - Same-work / same-family neighbors get medium weight (1.5–2.5)
    - Mood-adjacent cross-family links get gentle weight (0.8–1.2) so the graph is strongly connected
    """
    curated_edges = curated_edges or []
    by_id = {m["id"]: m for m in motives}
    full = {m["id"]: {} for m in motives}
    cooc = {m["id"]: {} for m in motives}

    def add_edge(a, b, w, sym_cooc=True):
        if a == b or a not in by_id or b not in by_id:
            return
        full[a][b] = round(full[a].get(b, 0.0) + w, 2)
        if sym_cooc:
            cooc[a][b] = round(cooc[a].get(b, 0.0) + w * 0.7, 2)
            cooc[b][a] = round(cooc[b].get(a, 0.0) + w * 0.7, 2)

    for a, b, w in curated_edges:
        add_edge(a, b, w)

    # Connect motifs by musical kinship (same work, same family, close mood)
    for i, a in enumerate(motives):
        for j, b in enumerate(motives):
            if i == j:
                continue
            w = 0.0
            if a["opera"] == b["opera"]:
                w += 2.0
            if a["family"] == b["family"]:
                w += 1.4
            mood_diff = abs(a["mood"] - b["mood"])
            if mood_diff <= 0.22:
                w += 0.9
            if w > 0:
                add_edge(a["id"], b["id"], w, sym_cooc=(a["family"] == b["family"] or a["opera"] == b["opera"]))

    # Build per-journey subgraphs
    operas = {}
    for j_id, member_ids in journeys_map.items():
        valid = [mid for mid in member_ids if mid in by_id]
        vset = set(valid)
        sub_trans = {}
        for src in valid:
            edges = {dst: w for dst, w in full[src].items() if dst in vset}
            if edges:
                sub_trans[src] = edges
        operas[j_id] = {
            "scenes": max(1, len(valid) // 3),
            "motifs": valid,
            "transitions": sub_trans,
        }

    unique_edges = sum(len(v) for v in full.values())
    return {
        "stats": {
            "scenes": len(journeys_map) * 4,
            "steps": unique_edges,
            "uniqueTransitions": unique_edges,
            "connectedMotifs": len(motives),
        },
        "full": full,
        "cooccurrence": cooc,
        "operas": operas,
    }


# ============================================================================
# PACK 1: ENDLESS BACH (20 motifs)
# ============================================================================
def create_bach_pack():
    motives = [
        make_motif(
            id="bach-wtc1-c", exNumber="BWV 846", name="WTC I Prelude in C",
            opera="Well-Tempered Clavier", family="preludes", mood=0.18,
            defaultInstrument="harp", key="C major", transpose=0, bpm=76, timeSignature=[4, 4],
            description="The serene arpeggiated C-major prelude opening Book I of the Well-Tempered Clavier.",
            parts_spec=[
                [("C4", 0.25), ("E4", 0.25), ("G4", 0.25), ("C5", 0.25), ("E5", 0.25), ("G4", 0.25), ("C5", 0.25), ("E5", 0.25),
                 ("C4", 0.25), ("D4", 0.25), ("A4", 0.25), ("D5", 0.25), ("F5", 0.25), ("A4", 0.25), ("D5", 0.25), ("F5", 0.25)],
                [(["C3", "E3"], 2.0), (["C3", "D3"], 2.0)],
            ],
            source="bach", group="keyboard",
        ),
        make_motif(
            id="bach-wtc1-cm-fugue", exNumber="BWV 847", name="C Minor Fugue Subject",
            opera="Well-Tempered Clavier", family="fugues", mood=0.62,
            defaultInstrument="woodwinds", key="C minor", transpose=0, bpm=92, timeSignature=[4, 4],
            description="Crisp, athletic 3-voice fugue subject in C minor from WTC Book I.",
            parts_spec=[
                [(None, 0.5), ("C5", 0.25), ("B4", 0.25), ("C5", 0.5), ("G4", 0.5), ("Ab4", 0.5), ("C5", 0.25), ("B4", 0.25), ("C5", 0.5), ("D5", 0.5),
                 ("G4", 0.5), ("C5", 0.25), ("B4", 0.25), ("C5", 0.5), ("D5", 0.5), ("F4", 0.25), ("G4", 0.25), ("Ab4", 1.0)],
                [("C3", 2.0), ("G2", 2.0), ("C3", 2.0), ("F2", 2.0)],
            ],
            source="bach", group="keyboard",
        ),
        make_motif(
            id="bach-inv1", exNumber="BWV 772", name="Two-Part Invention No. 1",
            opera="Inventions & Sinfonias", family="fugues", mood=0.35,
            defaultInstrument="woodwinds", key="C major", transpose=0, bpm=96, timeSignature=[4, 4],
            description="The archetypal rising 16th-note contrapuntal cell that blossoms into a full invention.",
            parts_spec=[
                [(None, 0.25), ("C4", 0.25), ("D4", 0.25), ("E4", 0.25), ("F4", 0.25), ("D4", 0.25), ("E4", 0.25), ("C4", 0.25),
                 ("G4", 0.5), ("C5", 0.5), ("B4", 0.5), ("C5", 0.5)],
                [(None, 2.0), (None, 0.25), ("C3", 0.25), ("D3", 0.25), ("E3", 0.25), ("F3", 0.25), ("D3", 0.25), ("E3", 0.25), ("C3", 0.25)],
            ],
            source="bach", group="keyboard",
        ),
        make_motif(
            id="bach-inv4", exNumber="BWV 775", name="Invention No. 4 in D Minor",
            opera="Inventions & Sinfonias", family="fugues", mood=0.58,
            defaultInstrument="strings", key="D minor", transpose=2, bpm=108, timeSignature=[3, 8],
            description="Propulsive running D-minor scale leaping down to the leading tone.",
            parts_spec=[
                [("D4", 0.5), ("E4", 0.5), ("F4", 0.5), ("G4", 0.5), ("A4", 0.5), ("Bb4", 0.5),
                 ("C#4", 0.5), ("Bb4", 0.5), ("A4", 0.5), ("G4", 0.5), ("F4", 0.5), ("E4", 0.5)],
                [("D3", 3.0), ("A2", 3.0)],
            ],
            source="bach", group="keyboard",
        ),
        make_motif(
            id="bach-goldberg-aria", exNumber="BWV 988", name="Goldberg Ground Bass",
            opera="Goldberg Variations", family="preludes", mood=0.22,
            defaultInstrument="strings", key="G major", transpose=7, bpm=64, timeSignature=[3, 4],
            description="The noble descending bassline that anchors all thirty Goldberg Variations.",
            parts_spec=[
                [("G4", 1.5), ("F#4", 0.5), ("G4", 1.0), ("B4", 2.0), ("A4", 1.0),
                 ("G4", 1.5), ("F#4", 0.5), ("E4", 1.0), ("D4", 3.0)],
                [("G2", 3.0), ("F#2", 3.0), ("E2", 3.0), ("D2", 3.0)],
            ],
            source="bach", group="keyboard",
        ),
        make_motif(
            id="bach-toccata-dm", exNumber="BWV 565", name="Toccata in D Minor",
            opera="Organ Works", family="organ", mood=0.88,
            defaultInstrument="brass", key="D minor", transpose=2, bpm=76, timeSignature=[4, 4],
            description="The thunderous descending mordent and diminished-seventh cascade.",
            parts_spec=[
                [("A5", 0.25), ("G5", 0.25), ("A5", 1.5), ("G5", 0.25), ("F5", 0.25), ("E5", 0.25), ("D5", 0.25), ("C#5", 0.5), ("D5", 1.5)],
                [(["D3", "A3"], 2.0), (["C#3", "E3", "G3", "Bb3"], 1.5), (["D3", "F3", "A3"], 1.5)],
            ],
            source="bach", group="organ",
        ),
        make_motif(
            id="bach-little-fugue", exNumber="BWV 578", name="Little Fugue in G Minor",
            opera="Organ Works", family="organ", mood=0.64,
            defaultInstrument="brass", key="G minor", transpose=7, bpm=86, timeSignature=[4, 4],
            description="One of Bach's most joyful organ fugue subjects, leaping through the G-minor triad.",
            parts_spec=[
                [("G4", 1.0), ("D5", 1.0), ("Bb4", 1.5), ("A4", 0.5),
                 ("G4", 0.5), ("Bb4", 0.5), ("A4", 0.5), ("G4", 0.5), ("F#4", 0.5), ("A4", 0.5), ("D4", 1.0)],
                [("G2", 4.0), ("D3", 4.0)],
            ],
            source="bach", group="organ",
        ),
        make_motif(
            id="bach-passacaglia", exNumber="BWV 582", name="Passacaglia Theme in C Minor",
            opera="Organ Works", family="organ", mood=0.76,
            defaultInstrument="brass", key="C minor", transpose=0, bpm=66, timeSignature=[3, 4],
            description="Monumental 8-bar pedal ostinato in C minor—architecture carved in sound.",
            parts_spec=[
                [(None, 2.0), ("G2", 1.0), ("C3", 2.0), ("Eb3", 1.0), ("D3", 2.0), ("C3", 1.0), ("B2", 2.0), ("C3", 1.0)],
                [(None, 3.0), (["C4", "Eb4"], 3.0), (["G3", "D4"], 3.0), (["G3", "B3", "D4"], 3.0)],
            ],
            source="bach", group="organ",
        ),
        make_motif(
            id="bach-cello1", exNumber="BWV 1007", name="Cello Suite No. 1 Prelude",
            opera="Solo Strings", family="solo", mood=0.25,
            defaultInstrument="strings", key="G major", transpose=7, bpm=84, timeSignature=[4, 4],
            description="Rolling open-string arpeggios in G major from the First Cello Suite.",
            parts_spec=[
                [("G2", 0.25), ("D3", 0.25), ("B3", 0.25), ("A3", 0.25), ("B3", 0.25), ("D3", 0.25), ("B3", 0.25), ("D3", 0.25),
                 ("G2", 0.25), ("E3", 0.25), ("C4", 0.25), ("B3", 0.25), ("C4", 0.25), ("E3", 0.25), ("C4", 0.25), ("E3", 0.25),
                 ("G2", 0.25), ("F#3", 0.25), ("C4", 0.25), ("B3", 0.25), ("C4", 0.25), ("F#3", 0.25), ("C4", 0.25), ("F#3", 0.25),
                 ("G2", 0.25), ("G3", 0.25), ("B3", 0.25), ("A3", 0.25), ("B3", 0.25), ("G3", 0.25), ("B3", 0.25), ("G3", 0.25)],
            ],
            source="bach", group="instrumental",
        ),
        make_motif(
            id="bach-chaconne", exNumber="BWV 1004", name="Partita No. 2 Chaconne",
            opera="Solo Strings", family="solo", mood=0.82,
            defaultInstrument="strings", key="D minor", transpose=2, bpm=62, timeSignature=[3, 4],
            description="The solemn sarabande chord progression of the D-minor Chaconne.",
            parts_spec=[
                [(["D3", "A3", "F4"], 1.0), (["D3", "Bb3", "G4"], 1.5), ("F4", 0.5),
                 (["C#3", "A3", "E4"], 1.0), (["C#3", "G3", "E4"], 1.5), ("D4", 0.5),
                 (["D3", "A3", "F4"], 3.0)],
            ],
            source="bach", group="instrumental",
        ),
        make_motif(
            id="bach-brandenburg3", exNumber="BWV 1048", name="Brandenburg Concerto No. 3",
            opera="Brandenburg Concertos", family="concertos", mood=0.48,
            defaultInstrument="strings", key="G major", transpose=7, bpm=104, timeSignature=[4, 4],
            description="Vigorous, driving 3-note motto opening the Third Brandenburg Concerto.",
            parts_spec=[
                [("G4", 0.5), ("F#4", 0.25), ("G4", 0.25), ("D4", 0.5), ("B4", 0.5), ("A4", 0.25), ("B4", 0.25), ("G4", 0.5),
                 ("D5", 0.5), ("C5", 0.25), ("B4", 0.25), ("A4", 0.5), ("G4", 1.0)],
                [("G3", 1.0), ("B3", 1.0), ("G3", 1.0), ("D3", 1.5), ("G3", 1.0)],
            ],
            source="bach", group="instrumental",
        ),
        make_motif(
            id="bach-brandenburg2", exNumber="BWV 1047", name="Brandenburg No. 2 Fanfare",
            opera="Brandenburg Concertos", family="concertos", mood=0.52,
            defaultInstrument="brass", key="F major", transpose=5, bpm=108, timeSignature=[4, 4],
            description="Bright clarino trumpet & oboe fanfare in F major.",
            parts_spec=[
                [("C5", 0.5), ("F5", 0.5), ("A5", 0.5), ("F5", 0.5), ("G5", 0.5), ("E5", 0.5), ("C5", 1.0),
                 ("D5", 0.5), ("F5", 0.5), ("E5", 0.5), ("D5", 0.5), ("C5", 1.0), ("F5", 1.0)],
                [("F3", 2.0), ("C3", 2.0), ("Bb2", 2.0), ("C3", 1.0), ("F3", 1.0)],
            ],
            source="bach", group="instrumental",
        ),
        make_motif(
            id="bach-air-g", exNumber="BWV 1068", name="Air on the G String",
            opera="Orchestral Suites", family="concertos", mood=0.14,
            defaultInstrument="strings", key="D major", transpose=2, bpm=58, timeSignature=[4, 4],
            description="Suspended, floating violin melody over a steadily descending walking bass.",
            parts_spec=[
                [("F#5", 4.0), ("G5", 0.5), ("F#5", 0.5), ("E5", 0.5), ("D5", 0.5), ("B4", 2.0)],
                [("D3", 1.0), ("D2", 1.0), ("C#3", 1.0), ("C#2", 1.0), ("B2", 1.0), ("B1", 1.0), ("A2", 1.0), ("G2", 1.0)],
            ],
            source="bach", group="instrumental",
        ),
        make_motif(
            id="bach-badinerie", exNumber="BWV 1067", name="Badinerie",
            opera="Orchestral Suites", family="concertos", mood=0.42,
            defaultInstrument="woodwinds", key="B minor", transpose=11, bpm=120, timeSignature=[2, 4],
            description="Quicksilver flute banter leaping down the B-minor arpeggio.",
            parts_spec=[
                [("B5", 0.5), ("D6", 0.25), ("B5", 0.25), ("F#5", 0.5), ("B5", 0.25), ("F#5", 0.25),
                 ("D5", 0.5), ("F#5", 0.25), ("D5", 0.25), ("B4", 1.0)],
                [("B2", 1.0), ("D3", 1.0), ("F#3", 1.0), ("B3", 1.0)],
            ],
            source="bach", group="instrumental",
        ),
        make_motif(
            id="bach-jesu", exNumber="BWV 147", name="Jesu, Joy of Man's Desiring",
            opera="Cantatas & Chorales", family="chorales", mood=0.16,
            defaultInstrument="woodwinds", key="G major", transpose=7, bpm=78, timeSignature=[9, 8],
            description="Flowing triplet ribbons weaving around a luminous Lutheran chorale.",
            parts_spec=[
                [("G4", 0.5), ("A4", 0.5), ("B4", 0.5), ("D5", 0.5), ("C5", 0.5), ("C5", 0.5), ("E5", 0.5), ("D5", 0.5), ("D5", 0.5),
                 ("G5", 0.5), ("F#5", 0.5), ("G5", 0.5), ("D5", 0.5), ("B4", 0.5), ("G4", 0.5), ("A4", 0.5), ("B4", 0.5), ("C5", 0.5)],
                [("G3", 1.5), ("C3", 1.5), ("D3", 1.5), ("G3", 3.0), ("D3", 1.5)],
            ],
            source="bach", group="sacred",
        ),
        make_motif(
            id="bach-wachet-auf", exNumber="BWV 140", name="Wachet auf (Sleepers Awake)",
            opera="Cantatas & Chorales", family="chorales", mood=0.38,
            defaultInstrument="strings", key="Eb major", transpose=3, bpm=86, timeSignature=[4, 4],
            description="Striding dotted baroque string melody heralding the midnight watchmen.",
            parts_spec=[
                [("Eb4", 0.75), ("G4", 0.25), ("Bb4", 1.0), ("Bb4", 0.75), ("C5", 0.25), ("Bb4", 1.0),
                 ("Ab4", 0.5), ("G4", 0.5), ("F4", 0.5), ("Eb4", 0.5), ("G4", 1.0), ("Eb4", 1.0)],
                [("Eb3", 2.0), ("G3", 2.0), ("Ab2", 2.0), ("Bb2", 1.0), ("Eb3", 1.0)],
            ],
            source="bach", group="sacred",
        ),
        make_motif(
            id="bach-passion-chorale", exNumber="BWV 244", name="O Haupt voll Blut und Wunden",
            opera="St. Matthew Passion", family="chorales", mood=0.72,
            defaultInstrument="brass", key="D minor", transpose=2, bpm=56, timeSignature=[4, 4],
            description="The devastating Passion Chorale in four-part chorale harmony.",
            parts_spec=[
                [(["A3", "D4", "F4"], 1.0), (["A3", "E4", "A4"], 1.0), (["D3", "F4", "A4"], 1.0), (["G3", "D4", "G4"], 1.0),
                 (["C3", "E4", "G4"], 1.0), (["F3", "C4", "F4"], 2.0), (["A3", "C#4", "E4"], 1.0)],
            ],
            source="bach", group="sacred",
        ),
        make_motif(
            id="bach-art-of-fugue", exNumber="BWV 1080", name="Art of Fugue (Contrapunctus I)",
            opera="The Art of Fugue", family="fugues", mood=0.68,
            defaultInstrument="strings", key="D minor", transpose=2, bpm=72, timeSignature=[4, 4],
            description="The austere, timeless D-minor subject from which all of The Art of Fugue grows.",
            parts_spec=[
                [("D4", 2.0), ("A4", 2.0), ("F4", 2.0), ("D4", 2.0),
                 ("C#4", 2.0), ("D4", 1.0), ("E4", 1.0), ("F4", 1.5), ("G4", 0.5), ("F4", 1.0), ("E4", 1.0)],
                [("D3", 4.0), ("A2", 4.0), ("A2", 4.0), ("D3", 4.0)],
            ],
            source="bach", group="keyboard",
        ),
        make_motif(
            id="bach-cipher", exNumber="BWV 1080", name="The B–A–C–H Cipher",
            opera="The Art of Fugue", family="fugues", mood=0.78,
            defaultInstrument="woodwinds", key="D minor", transpose=2, bpm=68, timeSignature=[4, 4],
            description="Bach's own musical signature: B♭ – A – C – B♮, weaving chromatic destiny.",
            parts_spec=[
                [("Bb4", 2.0), ("A4", 2.0), ("C5", 2.0), ("B4", 2.0),
                 ("C5", 1.0), ("Bb4", 1.0), ("A4", 1.0), ("G4", 1.0), ("F4", 2.0), ("E4", 2.0)],
                [("G3", 2.0), ("D3", 2.0), ("A3", 2.0), ("E3", 2.0), ("F3", 2.0), ("C3", 2.0), ("D3", 2.0), ("A2", 2.0)],
            ],
            source="bach", group="keyboard",
        ),
        make_motif(
            id="bach-musical-offering", exNumber="BWV 1079", name="The Royal Theme (Ricercar)",
            opera="A Musical Offering", family="organ", mood=0.74,
            defaultInstrument="woodwinds", key="C minor", transpose=0, bpm=74, timeSignature=[4, 4],
            description="Frederick the Great's dark, chromatic theme—leaping to A♭ and descending by semitones.",
            parts_spec=[
                [("C4", 2.0), ("Eb4", 2.0), ("G4", 2.0), ("Ab4", 2.0),
                 ("B3", 2.0), (None, 1.0), ("G4", 1.0), ("F#4", 1.0), ("F4", 1.0), ("E4", 1.0), ("Eb4", 1.0)],
                [("C3", 4.0), ("F2", 4.0), ("G2", 4.0), ("C3", 4.0)],
            ],
            source="bach", group="organ",
        ),
    ]

    journeys_map = {
        "counterpoint": [m["id"] for m in motives if m["family"] in ("fugues", "organ")],
        "instrumental": [m["id"] for m in motives if m["family"] in ("preludes", "solo", "concertos")],
        "sacred": [m["id"] for m in motives if m["family"] in ("chorales", "organ", "preludes")],
    }
    curated = [
        ("bach-wtc1-c", "bach-wtc1-cm-fugue", 4.5),
        ("bach-art-of-fugue", "bach-cipher", 5.0),
        ("bach-cipher", "bach-musical-offering", 4.2),
        ("bach-toccata-dm", "bach-little-fugue", 4.0),
        ("bach-little-fugue", "bach-passacaglia", 4.0),
        ("bach-cello1", "bach-goldberg-aria", 3.8),
        ("bach-air-g", "bach-jesu", 4.2),
        ("bach-brandenburg3", "bach-brandenburg2", 4.0),
        ("bach-inv1", "bach-inv4", 3.8),
        ("bach-chaconne", "bach-passion-chorale", 4.0),
    ]
    transitions = build_transitions_for_pack(motives, journeys_map, curated)
    for m in motives:
        m.pop("_group", None)

    pack = {
        "id": "bach",
        "title": "Endless Bach",
        "tagline": "If you love Baroque counterpoint but just wish the fugue never ended",
        "composer": "J. S. Bach",
        "benchmarkHours": 180,
        "benchmarkLabel": "of Bach's complete works",
        "pedalLabel": "Organ Pedal",
        "initialPitch": 0,
        "motivesUrl": "./data/packs/bach/motives.json",
        "transitionsUrl": "./data/packs/bach/transitions.json",
        "defaults": {
            "palette": "organ",
            "pedalEnabled": True,
            "modulationMode": "fifths",
            "transitionStyle": "dovetail",
            "journeyMode": "markov",
        },
        "families": [
            {"id": "preludes", "label": "Preludes & Arias", "color": "#5b8c8e"},
            {"id": "fugues", "label": "Fugues & Inventions", "color": "#d4a84f"},
            {"id": "organ", "label": "Organ & Ricercars", "color": "#c86d44"},
            {"id": "solo", "label": "Solo Strings", "color": "#789c68"},
            {"id": "concertos", "label": "Brandenburg & Suites", "color": "#9b7cb8"},
            {"id": "chorales", "label": "Sacred Chorales", "color": "#a84239"},
        ],
        "journeys": [
            {"id": "markov", "label": "Full Bach Markov"},
            {"id": "counterpoint", "label": "Fugues & Organ"},
            {"id": "instrumental", "label": "Concertos & Solo"},
            {"id": "sacred", "label": "Sacred & Chorales"},
            {"id": "free", "label": "Free Atmosphere"},
        ],
        "openers": {
            "default": ["bach-wtc1-c", "bach-cello1", "bach-goldberg-aria", "bach-art-of-fugue"],
            "counterpoint": ["bach-art-of-fugue", "bach-wtc1-cm-fugue", "bach-passacaglia"],
            "instrumental": ["bach-cello1", "bach-brandenburg3", "bach-air-g"],
            "sacred": ["bach-jesu", "bach-wachet-auf", "bach-passion-chorale"],
        },
    }
    return pack, motives, transitions


# ============================================================================
# PACK 2: ENDLESS MAHLER (20 motifs across Symphonies 1–9 & Das Lied)
# ============================================================================
def create_mahler_pack():
    motives = [
        make_motif(
            id="mahler-1-naturlaut", exNumber="Sym. 1", name="Naturlaut (Falling Fourths)",
            opera="Symphony No. 1", family="nature", mood=0.16,
            defaultInstrument="woodwinds", key="D major", transpose=2, bpm=60, timeSignature=[4, 4],
            description="The primeval descending fourths emerging out of a 7-octave sustained A pedal.",
            parts_spec=[
                [("A5", 1.5), ("E5", 2.5), ("A4", 1.5), ("E4", 2.5)],
                [("A3", 4.0), ("A2", 4.0)],
            ],
            source="mahler", group="early",
        ),
        make_motif(
            id="mahler-1-fanfare", exNumber="Sym. 1", name="Distant Clarinet & Brass Call",
            opera="Symphony No. 1", family="nature", mood=0.36,
            defaultInstrument="brass", key="D major", transpose=2, bpm=76, timeSignature=[4, 4],
            description="Offstage-style trumpet fanfare rising over the misty opening landscape.",
            parts_spec=[
                [("A4", 0.5), ("D5", 0.5), ("F#5", 1.5), ("E5", 0.5), ("D5", 1.0), ("A4", 2.0)],
                [(["D3", "A3"], 4.0), (["A2", "E3"], 2.0)],
            ],
            source="mahler", group="early",
        ),
        make_motif(
            id="mahler-1-funeral", exNumber="Sym. 1", name="Hunter's Funeral March",
            opera="Symphony No. 1", family="fate", mood=0.68,
            defaultInstrument="strings", key="D minor", transpose=2, bpm=66, timeSignature=[4, 4],
            description="Haunting minor-key canon on 'Frère Jacques' led by solo contrabass.",
            parts_spec=[
                [("D3", 1.0), ("E3", 1.0), ("F3", 1.0), ("D3", 1.0),
                 ("D3", 1.0), ("E3", 1.0), ("F3", 1.0), ("D3", 1.0),
                 ("F3", 1.0), ("G3", 1.0), ("A3", 2.0)],
                [("D2", 2.0), ("A1", 2.0), ("D2", 2.0), ("A1", 2.0), ("D2", 2.0), ("A1", 2.0)],
            ],
            source="mahler", group="early",
        ),
        make_motif(
            id="mahler-2-totenfeier", exNumber="Sym. 2", name="Totenfeier (Funeral Rites)",
            opera="Symphony No. 2", family="fate", mood=0.86,
            defaultInstrument="strings", key="C minor", transpose=0, bpm=84, timeSignature=[4, 4],
            description="Fierce, surging low-string eruption launching the Resurrection Symphony.",
            parts_spec=[
                [("C3", 0.25), ("D3", 0.25), ("Eb3", 0.5), ("F3", 0.5), ("G3", 0.5), ("Ab3", 1.0), ("G3", 0.5), ("F3", 0.5), ("Eb3", 1.0), ("D3", 1.0), ("C3", 2.0)],
                [(["C2", "G2"], 4.0), (["Ab1", "Eb2"], 2.0), (["G1", "D2"], 2.0)],
            ],
            source="mahler", group="early",
        ),
        make_motif(
            id="mahler-2-urlicht", exNumber="Sym. 2", name="Urlicht (Primeval Light)",
            opera="Symphony No. 2", family="transcendence", mood=0.26,
            defaultInstrument="brass", key="Db major", transpose=1, bpm=54, timeSignature=[4, 4],
            description="Radiant, hymn-like brass chorale: 'O Röschen rot!'",
            parts_spec=[
                [(["Db3", "Ab3", "F4"], 2.0), (["Eb3", "Bb3", "Gb4"], 2.0), (["F3", "C4", "Ab4"], 2.0), (["Gb3", "Db4", "Bb4"], 2.0),
                 (["Ab3", "Eb4", "Ab4"], 2.0), (["Db3", "Ab3", "F4"], 2.0)],
            ],
            source="mahler", group="early",
        ),
        make_motif(
            id="mahler-2-resurrection", exNumber="Sym. 2", name="Resurrection Chorale",
            opera="Symphony No. 2", family="transcendence", mood=0.52,
            defaultInstrument="brass", key="Eb major", transpose=3, bpm=60, timeSignature=[4, 4],
            description="The soaring chorale of triumph: 'Aufersteh'n, ja aufersteh'n wirst du!'",
            parts_spec=[
                [(["Eb3", "Bb3", "G4"], 2.0), (["Eb3", "Bb3", "G4"], 1.0), (["F3", "C4", "Ab4"], 1.0),
                 (["G3", "Eb4", "Bb4"], 2.0), (["Ab3", "Eb4", "C5"], 2.0), (["G3", "Eb4", "Bb4"], 4.0)],
            ],
            source="mahler", group="early",
        ),
        make_motif(
            id="mahler-3-horns", exNumber="Sym. 3", name="Eight Horns of Pan",
            opera="Symphony No. 3", family="heroic", mood=0.72,
            defaultInstrument="brass", key="D minor", transpose=2, bpm=78, timeSignature=[4, 4],
            description="Stentorian unison horn anthem opening the monumental Third Symphony.",
            parts_spec=[
                [("A3", 0.5), ("D4", 1.5), ("E4", 0.5), ("F4", 1.5), ("E4", 0.5), ("D4", 0.5), ("C4", 1.0), ("Bb3", 2.0)],
                [("D2", 4.0), ("G2", 2.0), ("A2", 2.0)],
            ],
            source="mahler", group="early",
        ),
        make_motif(
            id="mahler-3-mensch", exNumber="Sym. 3", name="O Mensch! Midnight Bell",
            opera="Symphony No. 3", family="farewell", mood=0.22,
            defaultInstrument="harp", key="D major", transpose=2, bpm=50, timeSignature=[4, 4],
            description="Hypnotic oscillating pendulum beneath Nietzsche's Midnight Song.",
            parts_spec=[
                [("A3", 2.0), ("B3", 2.0), ("A3", 2.0), ("B3", 2.0)],
                [("D2", 4.0), ("A2", 4.0)],
            ],
            source="mahler", group="early",
        ),
        make_motif(
            id="mahler-4-bells", exNumber="Sym. 4", name="Sleigh Bells & Flutes",
            opera="Symphony No. 4", family="nature", mood=0.28,
            defaultInstrument="woodwinds", key="G major", transpose=7, bpm=102, timeSignature=[4, 4],
            description="Quirky, bright flute-and-bell motto opening the childlike Fourth Symphony.",
            parts_spec=[
                [("B5", 0.5), ("B5", 0.5), ("B5", 0.5), ("B5", 0.5), ("D5", 0.5), ("G5", 0.5), ("B5", 1.0),
                 ("A5", 0.5), ("G5", 0.5), ("F#5", 0.5), ("E5", 0.5), ("D5", 2.0)],
                [(["G3", "B3"], 2.0), (["G3", "D4"], 2.0), (["D3", "A3"], 4.0)],
            ],
            source="mahler", group="early",
        ),
        make_motif(
            id="mahler-5-fanfare", exNumber="Sym. 5", name="Trauermarsch Trumpet Call",
            opera="Symphony No. 5", family="heroic", mood=0.84,
            defaultInstrument="brass", key="C# minor", transpose=1, bpm=68, timeSignature=[2, 2],
            description="The iconic triplet solo trumpet fanfare echoing Beethoven's Fifth.",
            parts_spec=[
                [("G#4", 0.33), ("G#4", 0.33), ("G#4", 0.34), ("G#4", 2.0),
                 ("G#4", 0.33), ("G#4", 0.33), ("G#4", 0.34), ("C#5", 1.5), ("G#4", 0.5), ("E4", 2.0)],
                [(None, 3.0), (["C#2", "G#2", "C#3"], 4.0)],
            ],
            source="mahler", group="late",
        ),
        make_motif(
            id="mahler-5-adagietto", exNumber="Sym. 5", name="Adagietto (Love Letter)",
            opera="Symphony No. 5", family="transcendence", mood=0.14,
            defaultInstrument="strings", key="F major", transpose=5, bpm=52, timeSignature=[4, 4],
            description="Yearning rising appoggiatura for strings and harp—Mahler's song to Alma.",
            parts_spec=[
                [(None, 1.0), ("G4", 1.0), ("A4", 2.5), ("G4", 0.5), ("F4", 1.0), ("E4", 2.0),
                 ("A4", 1.0), ("C5", 2.0), ("Bb4", 1.0), ("A4", 2.0), ("G4", 2.0)],
                [("F3", 0.5), ("C4", 0.5), ("A3", 1.0), ("F3", 2.0), ("C3", 2.0), ("G3", 2.0),
                 ("F3", 2.0), ("D3", 2.0), ("G3", 2.0), ("C3", 2.0)],
            ],
            source="mahler", group="late",
        ),
        make_motif(
            id="mahler-5-rondo", exNumber="Sym. 5", name="Rondo-Finale Horn Motto",
            opera="Symphony No. 5", family="heroic", mood=0.58,
            defaultInstrument="brass", key="D major", transpose=2, bpm=116, timeSignature=[2, 2],
            description="Buoyant, affirmative horn call launching the contrapuntal Finale.",
            parts_spec=[
                [("A4", 0.5), ("F#4", 0.5), ("D4", 1.0), ("A4", 0.5), ("B4", 0.5), ("A4", 1.0),
                 ("G4", 0.5), ("F#4", 0.5), ("E4", 1.0), ("D4", 2.0)],
                [("D3", 2.0), ("A2", 2.0), ("G2", 2.0), ("D3", 2.0)],
            ],
            source="mahler", group="late",
        ),
        make_motif(
            id="mahler-6-fate", exNumber="Sym. 6", name="Fate Chord (Major → Minor)",
            opera="Symphony No. 6", family="fate", mood=0.92,
            defaultInstrument="brass", key="A minor", transpose=9, bpm=76, timeSignature=[4, 4],
            description="The tragic emblem of Symphony No. 6: bright A major darkening inexorably into A minor.",
            parts_spec=[
                [(["A3", "E4", "A4", "C#5"], 2.0), (["A3", "E4", "A4", "C5"], 2.0),
                 (["A3", "E4", "A4", "C5"], 1.5), (["G3", "D4", "B4"], 0.5), (["A3", "E4", "A4", "C5"], 2.0)],
                [("A2", 4.0), ("E2", 2.0), ("A2", 2.0)],
            ],
            source="mahler", group="late",
        ),
        make_motif(
            id="mahler-6-alma", exNumber="Sym. 6", name="Alma Theme",
            opera="Symphony No. 6", family="transcendence", mood=0.45,
            defaultInstrument="strings", key="F major", transpose=5, bpm=96, timeSignature=[4, 4],
            description="Sweeping, incandescent string melody surging upward in sixths.",
            parts_spec=[
                [("C5", 1.0), ("A5", 2.0), ("G5", 0.5), ("F5", 0.5), ("E5", 1.0), ("D5", 1.0), ("C5", 2.0)],
                [(["F3", "C4"], 2.0), (["Bb2", "F3"], 2.0), (["C3", "G3"], 2.0), (["F2", "C3"], 2.0)],
            ],
            source="mahler", group="late",
        ),
        make_motif(
            id="mahler-7-nachtmusik", exNumber="Sym. 7", name="Nachtmusik Horn Echo",
            opera="Symphony No. 7", family="nature", mood=0.34,
            defaultInstrument="brass", key="C minor", transpose=0, bpm=78, timeSignature=[4, 4],
            description="Answering nocturnal horn calls drifting between major and minor across a moonlit valley.",
            parts_spec=[
                [("G4", 1.0), ("C5", 1.5), ("Eb5", 0.5), ("D5", 1.0), ("C5", 2.0), ("G4", 2.0)],
                [("C3", 4.0), ("G2", 4.0)],
            ],
            source="mahler", group="late",
        ),
        make_motif(
            id="mahler-8-veni", exNumber="Sym. 8", name="Veni, Creator Spiritus",
            opera="Symphony No. 8", family="heroic", mood=0.66,
            defaultInstrument="brass", key="Eb major", transpose=3, bpm=92, timeSignature=[4, 4],
            description="Blazing organ-and-brass invocation opening the Symphony of a Thousand.",
            parts_spec=[
                [(["Eb3", "Bb3", "Eb4", "Bb4"], 1.5), (["Eb3", "Bb3", "Eb4", "G4"], 0.5), (["Ab3", "Eb4", "C5"], 2.0),
                 (["Bb3", "F4", "Bb4"], 1.5), (["G3", "Eb4", "G4"], 0.5), (["Eb3", "Bb3", "Eb4"], 2.0)],
            ],
            source="mahler", group="late",
        ),
        make_motif(
            id="mahler-lied-abschied", exNumber="Lied", name="Der Abschied (Pentatonic Sigh)",
            opera="Das Lied von der Erde", family="farewell", mood=0.20,
            defaultInstrument="woodwinds", key="C minor", transpose=0, bpm=52, timeSignature=[4, 4],
            description="Luminous pentatonic farewell hovering over a deep tolling C-minor tam-tam.",
            parts_spec=[
                [("E5", 1.5), ("D5", 0.5), ("C5", 2.0), ("A4", 1.5), ("G4", 0.5), ("E4", 2.0)],
                [(["C2", "G2"], 4.0), (["C2", "A2"], 4.0)],
            ],
            source="mahler", group="late",
        ),
        make_motif(
            id="mahler-lied-ewig", exNumber="Lied", name="Ewig... Ewig... (Eternity)",
            opera="Das Lied von der Erde", family="farewell", mood=0.12,
            defaultInstrument="harp", key="C major", transpose=0, bpm=48, timeSignature=[4, 4],
            description="The famous added-sixth C-major chord dissolving forever into the horizon.",
            parts_spec=[
                [("E4", 2.0), ("D4", 2.0), ("E4", 2.0), ("D4", 2.0)],
                [(["C3", "G3", "A3", "E4"], 8.0)],
            ],
            source="mahler", group="late",
        ),
        make_motif(
            id="mahler-9-heartbeat", exNumber="Sym. 9", name="Ninth Symphony Heartbeat & Sigh",
            opera="Symphony No. 9", family="farewell", mood=0.38,
            defaultInstrument="strings", key="D major", transpose=2, bpm=56, timeSignature=[4, 4],
            description="The halting rhythmic heartbeat beneath the bittersweet falling F♯–E sigh.",
            parts_spec=[
                [(None, 1.0), ("F#4", 2.5), ("E4", 1.5), ("F#4", 1.0), ("D4", 2.0)],
                [("A2", 0.5), ("A2", 1.5), ("A2", 0.5), ("A2", 1.5), ("D2", 0.5), ("D2", 1.5), ("A2", 2.0)],
            ],
            source="mahler", group="late",
        ),
        make_motif(
            id="mahler-9-adagio", exNumber="Sym. 9", name="Final Adagio (Dissolving Light)",
            opera="Symphony No. 9", family="transcendence", mood=0.18,
            defaultInstrument="strings", key="Db major", transpose=1, bpm=48, timeSignature=[4, 4],
            description="Hymn-like D♭-major turn rising through strings at the close of Mahler's last completed symphony.",
            parts_spec=[
                [("F4", 1.0), ("Eb4", 0.5), ("Db4", 0.5), ("F4", 1.0), ("Ab4", 1.0), ("Bb4", 2.0), ("Ab4", 2.0)],
                [(["Db3", "Ab3"], 4.0), (["Gb2", "Db3"], 2.0), (["Ab2", "Eb3"], 2.0)],
            ],
            source="mahler", group="late",
        ),
    ]

    journeys_map = {
        "early": [m["id"] for m in motives if m["_group"] == "early"],
        "late": [m["id"] for m in motives if m["_group"] == "late"],
    }
    curated = [
        ("mahler-1-naturlaut", "mahler-1-fanfare", 4.5),
        ("mahler-1-fanfare", "mahler-1-funeral", 3.5),
        ("mahler-2-totenfeier", "mahler-2-urlicht", 4.0),
        ("mahler-2-urlicht", "mahler-2-resurrection", 5.0),
        ("mahler-5-fanfare", "mahler-5-adagietto", 4.5),
        ("mahler-5-adagietto", "mahler-5-rondo", 3.5),
        ("mahler-6-fate", "mahler-6-alma", 4.5),
        ("mahler-lied-abschied", "mahler-lied-ewig", 5.0),
        ("mahler-9-heartbeat", "mahler-9-adagio", 5.0),
        ("mahler-lied-ewig", "mahler-9-adagio", 4.2),
        ("mahler-3-mensch", "mahler-2-urlicht", 3.8),
    ]
    transitions = build_transitions_for_pack(motives, journeys_map, curated)
    for m in motives:
        m.pop("_group", None)

    pack = {
        "id": "mahler",
        "title": "Endless Mahler",
        "tagline": "If you love Mahler’s symphonies but just wish they were longer",
        "composer": "Gustav Mahler",
        "benchmarkHours": 12,
        "benchmarkLabel": "of a Mahler cycle",
        "pedalLabel": "Naturlaut Pedal",
        "initialPitch": 2,
        "motivesUrl": "./data/packs/mahler/motives.json",
        "transitionsUrl": "./data/packs/mahler/transitions.json",
        "defaults": {
            "palette": "bayreuth",
            "pedalEnabled": True,
            "modulationMode": "wagnerian",
            "transitionStyle": "dovetail",
            "journeyMode": "markov",
        },
        "families": [
            {"id": "nature", "label": "Nature & Bells", "color": "#5b8c8e"},
            {"id": "transcendence", "label": "Light & Adagio", "color": "#d4a84f"},
            {"id": "heroic", "label": "Brass & Triumph", "color": "#c86d44"},
            {"id": "fate", "label": "Fate & Funeral", "color": "#a84239"},
            {"id": "farewell", "label": "Abschied & Silence", "color": "#789c68"},
        ],
        "journeys": [
            {"id": "markov", "label": "Full Mahler Markov"},
            {"id": "early", "label": "Wunderhorn (Sym. 1–4)"},
            {"id": "late", "label": "Late Symphonies (5–9 & Lied)"},
            {"id": "free", "label": "Free Atmosphere"},
        ],
        "openers": {
            "default": ["mahler-1-naturlaut", "mahler-2-urlicht", "mahler-5-adagietto", "mahler-9-heartbeat"],
            "early": ["mahler-1-naturlaut", "mahler-2-urlicht", "mahler-4-bells"],
            "late": ["mahler-5-adagietto", "mahler-lied-abschied", "mahler-9-heartbeat"],
        },
    }
    return pack, motives, transitions


# ============================================================================
# PACK 3: ENDLESS STRAVINSKY (20 motifs incl. Symphony of Psalms!)
# ============================================================================
def create_stravinsky_pack():
    motives = [
        # --- The Rite of Spring (1913) ---
        make_motif(
            id="strav-rite-bassoon", exNumber="Rite I", name="Opening Bassoon Cry",
            opera="The Rite of Spring", family="rite", mood=0.35,
            defaultInstrument="woodwinds", key="A minor", transpose=9, bpm=58, timeSignature=[4, 4],
            description="The haunting high-register Lithuanian folk melody opening The Rite of Spring.",
            parts_spec=[
                [("C5", 1.5), ("B4", 0.25), ("G4", 0.25), ("E4", 0.5), ("B4", 0.5), ("A4", 1.0),
                 ("C5", 1.0), ("B4", 0.25), ("G4", 0.25), ("E4", 0.5), ("A4", 2.0)],
            ],
            source="stravinsky", group="ballets",
        ),
        make_motif(
            id="strav-rite-augurs", exNumber="Rite II", name="Augurs of Spring Polychord",
            opera="The Rite of Spring", family="rite", mood=0.92,
            defaultInstrument="strings", key="E minor", transpose=4, bpm=118, timeSignature=[2, 4],
            description="The seismic bitonal chord (E♭7 over F♭ major) pounding with irregular accents.",
            parts_spec=[
                [(["E2", "B2", "E3", "G#3", "Db4", "Eb4", "G4", "Bb4"], 0.5),
                 (["E2", "B2", "E3", "G#3", "Db4", "Eb4", "G4", "Bb4"], 0.5),
                 (["E2", "B2", "E3", "G#3", "Db4", "Eb4", "G4", "Bb4"], 0.5),
                 (["E2", "B2", "E3", "G#3", "Db4", "Eb4", "G4", "Bb4"], 0.5),
                 (["E2", "B2", "E3", "G#3", "Db4", "Eb4", "G4", "Bb4"], 0.5),
                 (["E2", "B2", "E3", "G#3", "Db4", "Eb4", "G4", "Bb4"], 0.5),
                 (["E2", "B2", "E3", "G#3", "Db4", "Eb4", "G4", "Bb4"], 0.5),
                 (["E2", "B2", "E3", "G#3", "Db4", "Eb4", "G4", "Bb4"], 0.5)],
            ],
            source="stravinsky", group="ballets",
        ),
        make_motif(
            id="strav-rite-rounds", exNumber="Rite IV", name="Spring Rounds (Khorovod)",
            opera="The Rite of Spring", family="rite", mood=0.42,
            defaultInstrument="woodwinds", key="Eb major", transpose=3, bpm=64, timeSignature=[4, 4],
            description="Archaic parallel-chord folk chant swaying beneath high trills.",
            parts_spec=[
                [("Eb4", 0.5), ("F4", 0.5), ("Ab4", 1.0), ("Gb4", 0.5), ("F4", 0.5), ("Eb4", 1.0),
                 ("Db4", 1.0), ("Eb4", 1.0), ("Ab3", 2.0)],
                [(["Ab2", "Eb3"], 4.0), (["Db3", "Ab3"], 4.0)],
            ],
            source="stravinsky", group="ballets",
        ),
        make_motif(
            id="strav-rite-mystic", exNumber="Rite IX", name="Mystic Circles of the Young Girls",
            opera="The Rite of Spring", family="rite", mood=0.30,
            defaultInstrument="strings", key="B minor", transpose=11, bpm=62, timeSignature=[4, 4],
            description="Nocturnal, hypnotic string choir moving in parallel dissonant triads.",
            parts_spec=[
                [(["B3", "D4", "F#4"], 1.5), (["C#4", "E4", "G4"], 0.5), (["D4", "F#4", "A4"], 1.0), (["B3", "D4", "F#4"], 1.0),
                 (["A3", "C#4", "E4"], 2.0), (["B3", "D4", "F#4"], 2.0)],
                [("B2", 4.0), ("F#2", 2.0), ("B2", 2.0)],
            ],
            source="stravinsky", group="ballets",
        ),
        make_motif(
            id="strav-rite-sacrifice", exNumber="Rite XIV", name="Sacrificial Dance",
            opera="The Rite of Spring", family="rite", mood=0.96,
            defaultInstrument="brass", key="D minor", transpose=2, bpm=126, timeSignature=[3, 8],
            description="Razor-sharp jagged brass stabs from the ecstatic final dance.",
            parts_spec=[
                [(["D4", "F4", "Ab4", "C5"], 0.5), (None, 0.5), (["D4", "F4", "Ab4", "C5"], 0.5),
                 (["Eb4", "G4", "A4"], 0.5), (None, 0.5), (["D4", "F4", "Ab4", "C5"], 0.5),
                 (["D4", "F4", "Ab4", "C5"], 0.5), (None, 0.5), (["C4", "E4", "G4", "Bb4"], 1.0)],
                [("D2", 0.5), (None, 0.5), ("A2", 0.5), ("D2", 1.0), ("A2", 0.5), ("D2", 1.5)],
            ],
            source="stravinsky", group="ballets",
        ),
        # --- The Firebird (1910) ---
        make_motif(
            id="strav-firebird-intro", exNumber="Fire I", name="Kashchei's Enchanted Garden",
            opera="The Firebird", family="firebird", mood=0.66,
            defaultInstrument="strings", key="Ab minor", transpose=8, bpm=58, timeSignature=[4, 4],
            description="Sinister creeping tritone ostinato in the low cellos and basses.",
            parts_spec=[
                [("Ab2", 0.75), ("D3", 0.25), ("Cb3", 0.75), ("F2", 0.25),
                 ("Ab2", 0.75), ("D3", 0.25), ("Cb3", 0.75), ("Ab2", 0.25)],
                [(["Ab3", "D4"], 2.0), (["Cb4", "F4"], 2.0)],
            ],
            source="stravinsky", group="ballets",
        ),
        make_motif(
            id="strav-firebird-infernal", exNumber="Fire II", name="Infernal Dance of King Kashchei",
            opera="The Firebird", family="firebird", mood=0.90,
            defaultInstrument="brass", key="A minor", transpose=9, bpm=128, timeSignature=[3, 4],
            description="Explosive syncopated brass-and-woodwind frenzy.",
            parts_spec=[
                [(["A3", "Eb4", "G4"], 0.5), (None, 0.5), ("A4", 0.5), ("Bb4", 0.5), ("C#5", 0.5), ("D5", 0.5),
                 ("Eb5", 0.5), ("D5", 0.5), ("C#5", 0.5), ("Bb4", 0.5), ("A4", 1.0)],
                [("A2", 1.5), ("Eb2", 1.5), ("A2", 1.5), ("E2", 1.5)],
            ],
            source="stravinsky", group="ballets",
        ),
        make_motif(
            id="strav-firebird-berceuse", exNumber="Fire III", name="Firebird Berceuse (Lullaby)",
            opera="The Firebird", family="firebird", mood=0.18,
            defaultInstrument="woodwinds", key="Eb minor", transpose=3, bpm=58, timeSignature=[4, 4],
            description="Hypnotic chromatic lullaby swaying in the solo bassoon over muted harp.",
            parts_spec=[
                [("Gb4", 1.0), ("F4", 0.5), ("Eb4", 0.5), ("D4", 1.0), ("Eb4", 1.0),
                 ("Gb4", 1.0), ("F4", 0.5), ("Eb4", 0.5), ("Bb3", 2.0)],
                [(["Eb3", "Bb3"], 2.0), (["Eb3", "Cb4"], 2.0), (["Eb3", "Bb3"], 2.0), (["Eb3", "Ab3"], 2.0)],
            ],
            source="stravinsky", group="ballets",
        ),
        make_motif(
            id="strav-firebird-finale", exNumber="Fire IV", name="Firebird Finale Hymn",
            opera="The Firebird", family="firebird", mood=0.46,
            defaultInstrument="brass", key="B major", transpose=11, bpm=66, timeSignature=[4, 4],
            description="The radiant, glowing Russian folk hymn rising from a single solo horn to golden splendor.",
            parts_spec=[
                [("B4", 1.0), ("C#5", 1.0), ("D#5", 1.0), ("B4", 1.0),
                 ("F#4", 1.0), ("G#4", 1.0), ("A#4", 1.0), ("F#4", 1.0),
                 ("B4", 1.0), ("C#5", 1.0), ("D#5", 2.0)],
                [(["B2", "F#3"], 4.0), (["F#2", "C#3"], 4.0), (["B2", "F#3", "B3"], 4.0)],
            ],
            source="stravinsky", group="ballets",
        ),
        # --- Petrushka (1911) ---
        make_motif(
            id="strav-petrushka-chord", exNumber="Pet I", name="The Petrushka Polychord",
            opera="Petrushka", family="petrushka", mood=0.74,
            defaultInstrument="brass", key="C major", transpose=0, bpm=112, timeSignature=[2, 4],
            description="Stravinsky's famous tritone clash: bright C major colliding directly with F♯ major.",
            parts_spec=[
                [(["C4", "E4", "G4"], 0.5), (["F#4", "A#4", "C#5"], 0.5),
                 (["C4", "E4", "G4"], 0.5), (["F#4", "A#4", "C#5"], 0.5),
                 (["C4", "E4", "G4", "F#4", "A#4", "C#5"], 2.0)],
                [("C3", 1.0), ("F#2", 1.0), (["C3", "F#3"], 2.0)],
            ],
            source="stravinsky", group="ballets",
        ),
        make_motif(
            id="strav-petrushka-fair", exNumber="Pet II", name="Shrovetide Fair Ostinato",
            opera="Petrushka", family="petrushka", mood=0.52,
            defaultInstrument="woodwinds", key="D minor", transpose=2, bpm=122, timeSignature=[3, 4],
            description="Bustling, shimmering crowd ostinato of flutes and accordions at the winter fair.",
            parts_spec=[
                [("D5", 0.5), ("E5", 0.5), ("G5", 0.5), ("E5", 0.5), ("D5", 0.5), ("A4", 0.5),
                 ("D5", 0.5), ("E5", 0.5), ("A5", 0.5), ("G5", 0.5), ("E5", 0.5), ("D5", 0.5)],
                [(["D3", "A3"], 3.0), (["G3", "D4"], 3.0)],
            ],
            source="stravinsky", group="ballets",
        ),
        make_motif(
            id="strav-petrushka-russian", exNumber="Pet III", name="Russian Dance",
            opera="Petrushka", family="petrushka", mood=0.62,
            defaultInstrument="harp", key="C major", transpose=0, bpm=126, timeSignature=[2, 4],
            description="Pounding parallel-triad piano dance that brings the puppets to life.",
            parts_spec=[
                [(["G4", "C5", "E5"], 0.5), (["A4", "D5", "F5"], 0.5), (["G4", "C5", "E5"], 0.5), (["E4", "A4", "C5"], 0.5),
                 (["D4", "G4", "B4"], 0.5), (["E4", "A4", "C5"], 0.5), (["G4", "C5", "E5"], 1.0)],
                [("C3", 1.0), ("G2", 1.0), ("C3", 1.0), ("G2", 1.0)],
            ],
            source="stravinsky", group="ballets",
        ),
        # --- L'Histoire du Soldat (1918) ---
        make_motif(
            id="strav-soldat-march", exNumber="Soldat I", name="The Soldier's March",
            opera="L'Histoire du Soldat", family="chamber", mood=0.58,
            defaultInstrument="strings", key="G major", transpose=7, bpm=114, timeSignature=[2, 4],
            description="Wry, off-kilter walking bass beneath jagged violin-and-cornet march phrases.",
            parts_spec=[
                [("G4", 0.5), ("B4", 0.5), ("D5", 0.5), ("C#5", 0.5), ("B4", 0.5), ("G4", 0.5), ("A4", 1.0)],
                [("G2", 0.5), ("D3", 0.5), ("G2", 0.5), ("D3", 0.5), ("A2", 0.5), ("E3", 0.5), ("G2", 1.0)],
            ],
            source="stravinsky", group="neoclassical",
        ),
        make_motif(
            id="strav-soldat-royal", exNumber="Soldat II", name="Royal March (Trombone & Cornet)",
            opera="L'Histoire du Soldat", family="chamber", mood=0.68,
            defaultInstrument="brass", key="Bb major", transpose=10, bpm=118, timeSignature=[4, 4],
            description="Biting, swaggering pasodoble fanfare for cornet and trombone.",
            parts_spec=[
                [("F4", 0.5), ("Bb4", 0.5), ("D5", 1.0), ("C5", 0.5), ("Bb4", 0.5), ("A4", 1.0),
                 ("G4", 0.5), ("A4", 0.5), ("Bb4", 1.0), ("F4", 1.0), (None, 1.0)],
                [("Bb2", 1.0), ("F2", 1.0), ("Bb2", 1.0), ("F2", 1.0), ("Eb2", 1.0), ("F2", 1.0), ("Bb2", 2.0)],
            ],
            source="stravinsky", group="neoclassical",
        ),
        make_motif(
            id="strav-soldat-chorale", exNumber="Soldat III", name="Great Chorale",
            opera="L'Histoire du Soldat", family="chamber", mood=0.40,
            defaultInstrument="brass", key="A minor", transpose=9, bpm=56, timeSignature=[4, 4],
            description="Refracted, modernist Bach-style chorale with bittersweet cross-relations.",
            parts_spec=[
                [(["A3", "E4", "C5"], 2.0), (["G3", "D4", "B4"], 2.0), (["F3", "C4", "A4"], 2.0), (["E3", "B3", "G#4"], 2.0)],
            ],
            source="stravinsky", group="neoclassical",
        ),
        # --- Symphony of Psalms (1930 — US public domain Jan 1, 2026!) ---
        make_motif(
            id="strav-psalms-chord", exNumber="Psalms I", name="The Psalms Chord (Exaudi)",
            opera="Symphony of Psalms", family="psalms", mood=0.54,
            defaultInstrument="brass", key="E minor", transpose=4, bpm=88, timeSignature=[4, 4],
            description="The iconic, radiant E-minor voicing opening Symphony of Psalms, answered by racing octatonic winds.",
            parts_spec=[
                [(["E2", "B2", "E3", "G4", "B4", "G5"], 1.0), (None, 0.5),
                 ("Bb4", 0.25), ("G4", 0.25), ("C#5", 0.25), ("Bb4", 0.25), ("E5", 0.25), ("C#5", 0.25),
                 (["E2", "B2", "E3", "G4", "B4", "G5"], 1.5)],
            ],
            source="stravinsky", group="neoclassical",
        ),
        make_motif(
            id="strav-psalms-ostinato", exNumber="Psalms I", name="Exaudi Orationem Meam",
            opera="Symphony of Psalms", family="psalms", mood=0.48,
            defaultInstrument="woodwinds", key="E minor", transpose=4, bpm=92, timeSignature=[4, 4],
            description="Incantatory, chanting two-note oscillation over interlocking octatonic arpeggios.",
            parts_spec=[
                [("E4", 1.0), ("F4", 1.0), ("E4", 1.0), ("F4", 1.0), ("E4", 2.0), ("G4", 2.0)],
                [("E3", 0.5), ("G3", 0.5), ("Bb3", 0.5), ("G3", 0.5), ("E3", 0.5), ("G3", 0.5), ("C#4", 0.5), ("Bb3", 0.5),
                 ("E3", 0.5), ("G3", 0.5), ("Bb3", 0.5), ("G3", 0.5), ("E3", 2.0)],
            ],
            source="stravinsky", group="neoclassical",
        ),
        make_motif(
            id="strav-psalms-fugue", exNumber="Psalms II", name="Double Fugue Subject (Oboe)",
            opera="Symphony of Psalms", family="psalms", mood=0.44,
            defaultInstrument="woodwinds", key="C minor", transpose=0, bpm=64, timeSignature=[4, 4],
            description="Luminous, angular C-minor oboe fugue subject—Stravinsky's homage to Bach.",
            parts_spec=[
                [("C5", 1.0), ("Eb5", 0.5), ("B4", 0.5), ("D5", 1.0), ("C5", 0.5), ("Ab4", 0.5),
                 ("G4", 1.0), ("B4", 1.0), ("C5", 2.0)],
                [("C3", 4.0), ("G2", 2.0), ("C3", 2.0)],
            ],
            source="stravinsky", group="neoclassical",
        ),
        make_motif(
            id="strav-psalms-alleluia", exNumber="Psalms III", name="Allelujah Cadence",
            opera="Symphony of Psalms", family="psalms", mood=0.22,
            defaultInstrument="strings", key="C major", transpose=0, bpm=56, timeSignature=[4, 4],
            description="Pure, serene white-note Allelujah opening the third movement in hushed reverence.",
            parts_spec=[
                [(["C3", "G3", "C4", "E4"], 2.0), (["F3", "C4", "F4", "A4"], 2.0),
                 (["D3", "A3", "D4", "F4"], 2.0), (["C3", "G3", "C4", "E4"], 2.0)],
            ],
            source="stravinsky", group="neoclassical",
        ),
        make_motif(
            id="strav-psalms-laudate", exNumber="Psalms III", name="Laudate Dominum (Cathedral Ostinato)",
            opera="Symphony of Psalms", family="psalms", mood=0.14,
            defaultInstrument="harp", key="C major", transpose=0, bpm=54, timeSignature=[4, 4],
            description="The transcendent, bell-like four-note rocking ostinato closing Symphony of Psalms in timeless peace.",
            parts_spec=[
                [(["C4", "G4", "E5"], 2.0), (["D4", "G4", "D5"], 2.0), (["Eb4", "G4", "C5"], 2.0), (["C4", "G4", "E5"], 2.0)],
                [("C2", 1.0), ("G2", 1.0), ("C2", 1.0), ("G2", 1.0), ("Eb2", 1.0), ("Bb2", 1.0), ("C2", 2.0)],
            ],
            source="stravinsky", group="neoclassical",
        ),
    ]

    journeys_map = {
        "ballets": [m["id"] for m in motives if m["_group"] == "ballets"],
        "psalms": [m["id"] for m in motives if m["family"] == "psalms"],
        "neoclassical": [m["id"] for m in motives if m["_group"] == "neoclassical"],
    }
    curated = [
        ("strav-rite-bassoon", "strav-rite-augurs", 4.8),
        ("strav-rite-augurs", "strav-rite-rounds", 4.0),
        ("strav-rite-rounds", "strav-rite-mystic", 4.0),
        ("strav-rite-mystic", "strav-rite-sacrifice", 4.5),
        ("strav-firebird-intro", "strav-firebird-infernal", 4.2),
        ("strav-firebird-infernal", "strav-firebird-berceuse", 4.5),
        ("strav-firebird-berceuse", "strav-firebird-finale", 5.0),
        ("strav-petrushka-fair", "strav-petrushka-chord", 4.5),
        ("strav-petrushka-chord", "strav-petrushka-russian", 4.5),
        ("strav-soldat-march", "strav-soldat-royal", 4.2),
        ("strav-soldat-royal", "strav-soldat-chorale", 4.0),
        ("strav-psalms-chord", "strav-psalms-ostinato", 5.0),
        ("strav-psalms-ostinato", "strav-psalms-fugue", 4.8),
        ("strav-psalms-fugue", "strav-psalms-alleluia", 4.8),
        ("strav-psalms-alleluia", "strav-psalms-laudate", 5.0),
        ("strav-psalms-laudate", "strav-firebird-finale", 3.6),
    ]
    transitions = build_transitions_for_pack(motives, journeys_map, curated)
    for m in motives:
        m.pop("_group", None)

    pack = {
        "id": "stravinsky",
        "title": "Endless Stravinsky",
        "tagline": "Rite, Firebird, Petrushka, and Symphony of Psalms—in perpetual motion",
        "composer": "Igor Stravinsky",
        "benchmarkHours": 3.5,
        "benchmarkLabel": "of the ballets & Psalms",
        "pedalLabel": "Bass Drone",
        "initialPitch": 4,
        "motivesUrl": "./data/packs/stravinsky/motives.json",
        "transitionsUrl": "./data/packs/stravinsky/transitions.json",
        "defaults": {
            "palette": "bayreuth",
            "pedalEnabled": False,
            "modulationMode": "native",
            "transitionStyle": "dovetail",
            "journeyMode": "markov",
        },
        "families": [
            {"id": "rite", "label": "Rite of Spring", "color": "#a84239"},
            {"id": "firebird", "label": "The Firebird", "color": "#c86d44"},
            {"id": "petrushka", "label": "Petrushka", "color": "#d4a84f"},
            {"id": "chamber", "label": "Soldier's Tale", "color": "#789c68"},
            {"id": "psalms", "label": "Symphony of Psalms", "color": "#5b8c8e"},
        ],
        "journeys": [
            {"id": "markov", "label": "Full Stravinsky Markov"},
            {"id": "ballets", "label": "Russian Ballets"},
            {"id": "psalms", "label": "Symphony of Psalms"},
            {"id": "neoclassical", "label": "Psalms & Soldier's Tale"},
            {"id": "free", "label": "Free Atmosphere"},
        ],
        "openers": {
            "default": ["strav-psalms-chord", "strav-rite-bassoon", "strav-firebird-berceuse", "strav-psalms-laudate"],
            "ballets": ["strav-rite-bassoon", "strav-firebird-intro", "strav-petrushka-fair"],
            "psalms": ["strav-psalms-chord", "strav-psalms-alleluia", "strav-psalms-laudate"],
            "neoclassical": ["strav-psalms-chord", "strav-soldat-march", "strav-psalms-fugue"],
        },
    }
    return pack, motives, transitions


def create_ring_manifest():
    return {
        "id": "ring",
        "title": "The Endless Ring",
        "tagline": "If you love the Ring Cycle but just wish it was longer",
        "composer": "Richard Wagner",
        "benchmarkHours": 15,
        "benchmarkLabel": "of a Ring",
        "pedalLabel": "Rhine Pedal",
        "initialPitch": 3,
        "motivesUrl": "./data/motives.json",
        "transitionsUrl": "./data/transitions.json",
        "defaults": {
            "palette": "bayreuth",
            "pedalEnabled": True,
            "modulationMode": "wagnerian",
            "transitionStyle": "dovetail",
            "journeyMode": "markov",
        },
        "families": [
            {"id": "nature", "label": "Nature & Rhine", "color": "#5b8c8e"},
            {"id": "forest", "label": "Forest & Bird", "color": "#789c68"},
            {"id": "gods", "label": "Gold & Gods", "color": "#d4a84f"},
            {"id": "heroic", "label": "Heroic", "color": "#c86d44"},
            {"id": "doom", "label": "Twilight & Doom", "color": "#a84239"},
        ],
        "journeys": [
            {"id": "markov", "label": "Full Ring Markov"},
            {"id": "rheingold", "label": "Das Rheingold"},
            {"id": "walkure", "label": "Die Walküre"},
            {"id": "siegfried", "label": "Siegfried"},
            {"id": "gotterdammerung", "label": "Götterdämmerung"},
            {"id": "free", "label": "Free Atmosphere"},
        ],
        "openers": {
            "default": ["ex-5", "ex-6", "ex-7", "ex-14", "ex-17"],
            "rheingold": ["ex-6", "ex-7", "ex-22", "ex-17"],
            "walkure": ["pjb-d74", "pjb-d35", "pjb-d36", "ex-1"],
            "siegfried": ["pjb-d9", "pjb-d50", "pjb-d48", "ex-16"],
            "gotterdammerung": ["pjb-d24", "ex-8", "ex-10", "pjb-d84"],
        },
    }


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    ring_pack = create_ring_manifest()
    write_json(PACKS_DIR / "ring" / "pack.json", ring_pack)

    for builder in (create_bach_pack, create_mahler_pack, create_stravinsky_pack):
        pack, motives, transitions = builder()
        pdir = PACKS_DIR / pack["id"]
        write_json(pdir / "pack.json", pack)
        write_json(pdir / "motives.json", motives)
        write_json(pdir / "transitions.json", transitions)
        print(f"Built pack {pack['id']}: {len(motives)} motifs, {transitions['stats']['uniqueTransitions']} transitions")

    index = [
        {"id": "ring", "name": "Wagner · The Ring Cycle (148)", "path": "./data/packs/ring/pack.json"},
        {"id": "bach", "name": "Bach · Counterpoint & Chorales (20)", "path": "./data/packs/bach/pack.json"},
        {"id": "mahler", "name": "Mahler · Symphonies 1–9 & Lied (20)", "path": "./data/packs/mahler/pack.json"},
        {"id": "stravinsky", "name": "Stravinsky · Ballets & Psalms (20)", "path": "./data/packs/stravinsky/pack.json"},
    ]
    write_json(PACKS_DIR / "index.json", index)
    print(f"Wrote {PACKS_DIR / 'index.json'} with {len(index)} packs.")


if __name__ == "__main__":
    main()
