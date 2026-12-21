#!/usr/bin/env python3
"""
Builds the expanded 60-motif Endless Stravinsky pack (all US public domain, 1910–1930):
  - Symphony of Psalms (1930, US PD Jan 1, 2026) — 14 motifs across Movements I, II & III
  - The Rite of Spring (1913)                    — 12 motifs across Part I & Part II
  - The Firebird (1910)                          —  8 motifs
  - Petrushka (1911)                             —  8 motifs
  - L'Histoire du Soldat (1918)                  —  7 motifs
  - Les Noces (1923), Pulcinella (1920),
    Octet (1923) & Apollo (1928)                 — 11 motifs

Outputs:
  - public/data/packs/stravinsky/pack.json
  - public/data/packs/stravinsky/motives.json
  - public/data/packs/stravinsky/transitions.json
  - updates Stravinsky entry in public/data/packs/index.json
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK_DIR = ROOT / "public" / "data" / "packs" / "stravinsky"
PACKS_INDEX = ROOT / "public" / "data" / "packs" / "index.json"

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
    events = []
    beat = 0.0
    for item, dur in seq:
        dur = float(dur)
        if item is not None:
            if isinstance(item, str):
                midi = [note_to_midi(item)]
            else:
                midi = sorted(note_to_midi(n) for n in item)
            events.append({"beat": round(beat, 4), "midi": midi, "dur": round(dur, 4)})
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
    ring: str = "outer",
    group: str = "ballets",
):
    parts = []
    all_midis = []
    max_beat = 0.0
    total_events = 0
    for spec in parts_spec:
        part, end_beat = build_part(spec)
        parts.append(part)
        max_beat = max(max_beat, end_beat)
        total_events += len(part["events"])
        for ev in part["events"]:
            all_midis.extend(ev["midi"])

    num, den = timeSignature
    if den == 8 and num in (6, 9, 12):
        meter_group = "compound"
    elif num == 3:
        meter_group = "triple"
    else:
        meter_group = "duple"

    total_beats = round(max(1.0, max_beat), 4)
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
        "totalBeats": total_beats,
        "pitchRange": [min(all_midis), max(all_midis)],
        "description": description,
        "parts": parts,
        "source": "stravinsky",
        "ring": ring,
        "rhythmicDensity": round(total_events / total_beats, 2),
        "_group": group,
    }


def build_stravinsky_motives():
    return [
        # =====================================================================
        # SYMPHONY OF PSALMS (1930) — 14 motifs (VIP centerpiece!)
        # =====================================================================
        make_motif(
            id="strav-psalms-chord", exNumber="Psalms I.1", name="The Psalms Chord (Exaudi)",
            opera="Symphony of Psalms", family="psalms", mood=0.56,
            defaultInstrument="brass", key="E minor", transpose=4, bpm=88, timeSignature=[4, 4],
            description="The iconic, radiant E-minor voicing (doubled high G) opening Symphony of Psalms, answered by racing octatonic winds.",
            parts_spec=[
                [(["E2", "B2", "E3", "G4", "B4", "G5"], 1.0), (None, 0.5),
                 ("Bb4", 0.25), ("G4", 0.25), ("C#5", 0.25), ("Bb4", 0.25), ("E5", 0.25), ("C#5", 0.25),
                 (["E2", "B2", "E3", "G4", "B4", "G5"], 1.5)],
            ],
            ring="inner", group="psalms",
        ),
        make_motif(
            id="strav-psalms-ostinato", exNumber="Psalms I.2", name="Exaudi Orationem Meam",
            opera="Symphony of Psalms", family="psalms", mood=0.50,
            defaultInstrument="woodwinds", key="E minor", transpose=4, bpm=92, timeSignature=[4, 4],
            description="Incantatory two-note E–F chant over interlocking octatonic woodwind & piano arpeggios.",
            parts_spec=[
                [("E4", 1.0), ("F4", 1.0), ("E4", 1.0), ("F4", 1.0), ("E4", 2.0), ("G4", 2.0)],
                [("E3", 0.5), ("G3", 0.5), ("Bb3", 0.5), ("G3", 0.5), ("E3", 0.5), ("G3", 0.5), ("C#4", 0.5), ("Bb3", 0.5),
                 ("E3", 0.5), ("G3", 0.5), ("Bb3", 0.5), ("G3", 0.5), ("E3", 2.0)],
            ],
            ring="inner", group="psalms",
        ),
        make_motif(
            id="strav-psalms-auribus", exNumber="Psalms I.3", name="Auribus Percipe (Octatonic Lament)",
            opera="Symphony of Psalms", family="psalms", mood=0.60,
            defaultInstrument="woodwinds", key="E minor", transpose=4, bpm=86, timeSignature=[4, 4],
            description="Pleading octatonic descent in the winds and voices ('Give ear unto my prayer').",
            parts_spec=[
                [("G4", 1.0), ("F#4", 0.5), ("E4", 0.5), ("Eb4", 1.0), ("D4", 1.0),
                 ("C#4", 1.0), ("E4", 1.0), ("G4", 2.0)],
                [(["E2", "B2"], 2.0), (["C#2", "G2"], 2.0), (["Bb2", "E3"], 2.0), (["B2", "F#3"], 2.0)],
            ],
            ring="outer", group="psalms",
        ),
        make_motif(
            id="strav-psalms-nesileas", exNumber="Psalms I.4", name="Ne Sileas → Dominant G Climax",
            opera="Symphony of Psalms", family="psalms", mood=0.72,
            defaultInstrument="brass", key="G major", transpose=7, bpm=92, timeSignature=[4, 4],
            description="Driving chromatic ostinato surging onto the blazing G-major doorway into Movement II.",
            parts_spec=[
                [("G4", 0.5), ("Ab4", 0.5), ("G4", 0.5), ("F#4", 0.5), ("G4", 1.0), ("B4", 1.0),
                 (["G3", "D4", "G4", "B4", "D5"], 4.0)],
                [("G2", 1.0), ("D3", 1.0), ("G2", 1.0), ("D3", 1.0), (["G2", "D3", "G3"], 4.0)],
            ],
            ring="outer", group="psalms",
        ),
        make_motif(
            id="strav-psalms-fugue", exNumber="Psalms II.1", name="Double Fugue Subject (Oboe)",
            opera="Symphony of Psalms", family="psalms", mood=0.44,
            defaultInstrument="woodwinds", key="C minor", transpose=0, bpm=64, timeSignature=[4, 4],
            description="Luminous, angular C-minor oboe fugue subject—Stravinsky's radiant homage to Bach.",
            parts_spec=[
                [("C5", 1.0), ("Eb5", 0.5), ("B4", 0.5), ("D5", 1.0), ("C5", 0.5), ("Ab4", 0.5),
                 ("G4", 1.0), ("B4", 1.0), ("C5", 2.0)],
                [("C3", 4.0), ("G2", 2.0), ("C3", 2.0)],
            ],
            ring="inner", group="psalms",
        ),
        make_motif(
            id="strav-psalms-counter", exNumber="Psalms II.2", name="Woodwind Countersubject (Flute)",
            opera="Symphony of Psalms", family="psalms", mood=0.38,
            defaultInstrument="woodwinds", key="C minor", transpose=0, bpm=66, timeSignature=[4, 4],
            description="Winding 16th-note flute countersubject weaving silver filigree around the oboe fugue.",
            parts_spec=[
                [("G5", 0.5), ("F5", 0.25), ("Eb5", 0.25), ("D5", 0.5), ("F5", 0.25), ("Eb5", 0.25),
                 ("D5", 0.5), ("C5", 0.25), ("B4", 0.25), ("C5", 0.5), ("D5", 0.5), ("Eb5", 1.0), ("G5", 1.0)],
                [("G3", 2.0), ("Ab3", 2.0), ("G3", 2.0), ("C4", 2.0)],
            ],
            ring="outer", group="psalms",
        ),
        make_motif(
            id="strav-psalms-expectans", exNumber="Psalms II.3", name="Expectans Expectavi (Choral Fugue)",
            opera="Symphony of Psalms", family="psalms", mood=0.34,
            defaultInstrument="strings", key="Eb major", transpose=3, bpm=62, timeSignature=[4, 4],
            description="Soaring long-note choral fugue entry ('I waited patiently for the Lord') gliding over the instrumental fugue.",
            parts_spec=[
                [("Eb4", 2.0), ("G4", 2.0), ("Ab4", 1.0), ("G4", 1.0), ("F4", 2.0),
                 ("G4", 2.0), ("Bb4", 2.0), ("Ab4", 2.0), ("G4", 2.0)],
                [(["Eb3", "Bb3"], 4.0), (["Ab2", "Eb3"], 4.0), (["Bb2", "F3"], 4.0), (["Eb3", "Bb3"], 4.0)],
            ],
            ring="inner", group="psalms",
        ),
        make_motif(
            id="strav-psalms-canticum", exNumber="Psalms II.4", name="Canticum Novum (Climax)",
            opera="Symphony of Psalms", family="psalms", mood=0.76,
            defaultInstrument="brass", key="C minor", transpose=0, bpm=72, timeSignature=[4, 4],
            description="Blazing brass-and-chorus declaration ('He hath put a new song in my mouth').",
            parts_spec=[
                [(["C4", "G4", "C5"], 1.5), (["D4", "Ab4", "D5"], 0.5), (["Eb4", "Bb4", "Eb5"], 2.0),
                 (["F4", "C5", "F5"], 1.5), (["G4", "D5", "G5"], 0.5), (["Eb4", "Bb4", "Eb5"], 2.0)],
                [("C2", 2.0), ("Eb2", 2.0), ("F2", 2.0), ("G2", 2.0)],
            ],
            ring="outer", group="psalms",
        ),
        make_motif(
            id="strav-psalms-sperabunt", exNumber="Psalms II.5", name="Et Sperabunt in Domino",
            opera="Symphony of Psalms", family="psalms", mood=0.18,
            defaultInstrument="strings", key="Eb major", transpose=3, bpm=52, timeSignature=[4, 4],
            description="Hushed, radiant E♭-major stillness closing Movement II in pure vocal harmony.",
            parts_spec=[
                [(["Eb3", "Bb3", "G4"], 2.0), (["F3", "C4", "Ab4"], 2.0),
                 (["G3", "Bb3", "Eb4"], 2.0), (["Eb3", "Bb3", "G4"], 2.0)],
            ],
            ring="outer", group="psalms",
        ),
        make_motif(
            id="strav-psalms-alleluia", exNumber="Psalms III.1", name="Allelujah Cadence",
            opera="Symphony of Psalms", family="psalms", mood=0.20,
            defaultInstrument="strings", key="C major", transpose=0, bpm=56, timeSignature=[4, 4],
            description="Pure, serene white-note Allelujah framing the third movement in hushed reverence.",
            parts_spec=[
                [(["C3", "G3", "C4", "E4"], 2.0), (["F3", "C4", "F4", "A4"], 2.0),
                 (["D3", "A3", "D4", "F4"], 2.0), (["C3", "G3", "C4", "E4"], 2.0)],
            ],
            ring="inner", group="psalms",
        ),
        make_motif(
            id="strav-psalms-hymn", exNumber="Psalms III.2", name="Laudate Dominum (Hushed Hymn)",
            opera="Symphony of Psalms", family="psalms", mood=0.22,
            defaultInstrument="woodwinds", key="C major", transpose=0, bpm=58, timeSignature=[4, 4],
            description="The slow, glowing chordal invocation immediately following the opening Allelujah.",
            parts_spec=[
                [(["C4", "E4", "G4"], 1.5), (["D4", "F4", "A4"], 0.5), (["E4", "G4", "B4"], 2.0),
                 (["F4", "A4", "C5"], 1.5), (["E4", "G4", "C5"], 0.5), (["D4", "G4", "B4"], 2.0)],
                [("C3", 4.0), ("F2", 2.0), ("G2", 2.0)],
            ],
            ring="outer", group="psalms",
        ),
        make_motif(
            id="strav-psalms-tubae", exNumber="Psalms III.3", name="In Sono Tubae (Horns & Timpani)",
            opera="Symphony of Psalms", family="psalms", mood=0.68,
            defaultInstrument="brass", key="C major", transpose=0, bpm=124, timeSignature=[3, 4],
            description="Exuberant, syncopated triple-time brass jubilation ('Praise him with the sound of the trumpet!').",
            parts_spec=[
                [(["C4", "G4", "C5"], 1.0), (["D4", "A4", "D5"], 0.5), (["E4", "B4", "E5"], 1.5),
                 (["G4", "C5", "G5"], 1.0), (["F4", "A4", "F5"], 0.5), (["E4", "G4", "E5"], 1.5)],
                [("C3", 1.5), ("G2", 1.5), ("C3", 1.5), ("G2", 1.5)],
            ],
            ring="outer", group="psalms",
        ),
        make_motif(
            id="strav-psalms-cymbalis", exNumber="Psalms III.4", name="Cymbalis Benesonantibus (Bells)",
            opera="Symphony of Psalms", family="psalms", mood=0.52,
            defaultInstrument="harp", key="C major", transpose=0, bpm=108, timeSignature=[3, 4],
            description="Shimmering bell-like polyrhythmic triads celebrating 'high-sounding cymbals'.",
            parts_spec=[
                [(["E4", "G4", "C5"], 0.75), (["F4", "A4", "D5"], 0.75), (["G4", "B4", "E5"], 1.5),
                 (["A4", "C5", "F5"], 0.75), (["G4", "B4", "E5"], 0.75), (["E4", "G4", "C5"], 1.5)],
                [("C3", 3.0), ("G2", 3.0)],
            ],
            ring="outer", group="psalms",
        ),
        make_motif(
            id="strav-psalms-laudate", exNumber="Psalms III.5", name="Laudate Dominum (Cathedral Ostinato)",
            opera="Symphony of Psalms", family="psalms", mood=0.14,
            defaultInstrument="harp", key="C major", transpose=0, bpm=54, timeSignature=[4, 4],
            description="The transcendent, bell-like four-note rocking ostinato closing Symphony of Psalms in timeless peace.",
            parts_spec=[
                [(["C4", "G4", "E5"], 2.0), (["D4", "G4", "D5"], 2.0), (["Eb4", "G4", "C5"], 2.0), (["C4", "G4", "E5"], 2.0)],
                [("C2", 1.0), ("G2", 1.0), ("C2", 1.0), ("G2", 1.0), ("Eb2", 1.0), ("Bb2", 1.0), ("C2", 2.0)],
            ],
            ring="inner", group="psalms",
        ),

        # =====================================================================
        # THE RITE OF SPRING (1913) — 12 motifs
        # =====================================================================
        make_motif(
            id="strav-rite-bassoon", exNumber="Rite I.1", name="Opening Bassoon Cry",
            opera="The Rite of Spring", family="rite", mood=0.35,
            defaultInstrument="woodwinds", key="A minor", transpose=9, bpm=58, timeSignature=[4, 4],
            description="The haunting high-register Lithuanian folk melody opening The Rite of Spring.",
            parts_spec=[
                [("C5", 1.5), ("B4", 0.25), ("G4", 0.25), ("E4", 0.5), ("B4", 0.5), ("A4", 1.0),
                 ("C5", 1.0), ("B4", 0.25), ("G4", 0.25), ("E4", 0.5), ("A4", 2.0)],
            ],
            ring="inner", group="rite",
        ),
        make_motif(
            id="strav-rite-augurs", exNumber="Rite I.2", name="Augurs of Spring Polychord",
            opera="The Rite of Spring", family="rite", mood=0.92,
            defaultInstrument="strings", key="E minor", transpose=4, bpm=118, timeSignature=[2, 4],
            description="The seismic bitonal chord (E♭7 over F♭ major) pounding with irregular accents.",
            parts_spec=[
                [(["E2", "B2", "E3", "G#3", "Db4", "Eb4", "G4", "Bb4"], 0.5)] * 8,
            ],
            ring="inner", group="rite",
        ),
        make_motif(
            id="strav-rite-abduction", exNumber="Rite I.3", name="Ritual of Abduction",
            opera="The Rite of Spring", family="rite", mood=0.88,
            defaultInstrument="brass", key="C minor", transpose=0, bpm=132, timeSignature=[6, 8],
            description="Whip-crack horn fanfares and racing triplets in wild compound meter.",
            parts_spec=[
                [("C5", 0.5), ("Eb5", 0.5), ("Gb5", 0.5), ("F5", 0.5), ("Db5", 0.5), ("C5", 0.5),
                 ("Bb4", 0.5), ("G4", 0.5), ("C5", 1.0), (None, 2.0)],
                [(["C3", "Gb3"], 1.5), (["Db3", "G3"], 1.5), (["C3", "Gb3"], 3.0)],
            ],
            ring="outer", group="rite",
        ),
        make_motif(
            id="strav-rite-rounds", exNumber="Rite I.4", name="Spring Rounds (Khorovod)",
            opera="The Rite of Spring", family="rite", mood=0.42,
            defaultInstrument="woodwinds", key="Eb major", transpose=3, bpm=64, timeSignature=[4, 4],
            description="Archaic parallel-chord folk chant swaying beneath high trills.",
            parts_spec=[
                [("Eb4", 0.5), ("F4", 0.5), ("Ab4", 1.0), ("Gb4", 0.5), ("F4", 0.5), ("Eb4", 1.0),
                 ("Db4", 1.0), ("Eb4", 1.0), ("Ab3", 2.0)],
                [(["Ab2", "Eb3"], 4.0), (["Db3", "Ab3"], 4.0)],
            ],
            ring="inner", group="rite",
        ),
        make_motif(
            id="strav-rite-tribes", exNumber="Rite I.5", name="Games of the Rival Tribes",
            opera="The Rite of Spring", family="rite", mood=0.82,
            defaultInstrument="brass", key="G minor", transpose=7, bpm=120, timeSignature=[3, 4],
            description="Colliding brass fanfares pitting two opposing clans against each other.",
            parts_spec=[
                [(["G3", "D4", "Bb4"], 1.0), (["A3", "Eb4", "C5"], 1.0), (["G3", "D4", "Bb4"], 1.0),
                 (["F3", "C4", "A4"], 1.0), (["G3", "D4", "Bb4"], 2.0)],
                [("G2", 1.5), ("C2", 1.5), ("G2", 3.0)],
            ],
            ring="outer", group="rite",
        ),
        make_motif(
            id="strav-rite-sage", exNumber="Rite I.6", name="Procession of the Sage",
            opera="The Rite of Spring", family="rite", mood=0.78,
            defaultInstrument="brass", key="D minor", transpose=2, bpm=96, timeSignature=[4, 4],
            description="Lumbering, earth-shaking tuba and trombone ostinato announcing the Elder.",
            parts_spec=[
                [("D2", 0.5), ("F2", 0.5), ("G2", 0.5), ("Ab2", 0.5), ("G2", 0.5), ("F2", 0.5), ("D2", 1.0),
                 ("D2", 0.5), ("F2", 0.5), ("A2", 1.0), ("G2", 1.0), ("D2", 1.0)],
                [(["D3", "A3", "Eb4"], 4.0), (["C3", "G3", "Db4"], 4.0)],
            ],
            ring="outer", group="rite",
        ),
        make_motif(
            id="strav-rite-earth", exNumber="Rite I.7", name="Dance of the Earth",
            opera="The Rite of Spring", family="rite", mood=0.95,
            defaultInstrument="strings", key="C major", transpose=0, bpm=136, timeSignature=[3, 4],
            description="Seismic surging bass ostinato closing Part I in volcanic energy.",
            parts_spec=[
                [("C3", 0.5), ("D3", 0.5), ("E3", 0.5), ("F#3", 0.5), ("G3", 0.5), ("A3", 0.5),
                 ("C4", 0.5), ("Bb3", 0.5), ("G3", 0.5), ("F#3", 0.5), ("E3", 0.5), ("D3", 0.5)],
                [(["C2", "G2", "C3"], 3.0), (["C2", "F#2", "C3"], 3.0)],
            ],
            ring="outer", group="rite",
        ),
        make_motif(
            id="strav-rite-night", exNumber="Rite II.1", name="Introduction: Pagan Night",
            opera="The Rite of Spring", family="rite", mood=0.26,
            defaultInstrument="strings", key="D minor", transpose=2, bpm=52, timeSignature=[4, 4],
            description="Eerie, misty bitonal string haze opening Part II under a pale pagan moon.",
            parts_spec=[
                [(["D3", "F3", "A3", "C#4", "E4"], 4.0), (["Eb3", "G3", "Bb3", "D4", "F#4"], 4.0)],
            ],
            ring="outer", group="rite",
        ),
        make_motif(
            id="strav-rite-mystic", exNumber="Rite II.2", name="Mystic Circles of the Young Girls",
            opera="The Rite of Spring", family="rite", mood=0.30,
            defaultInstrument="strings", key="B minor", transpose=11, bpm=62, timeSignature=[4, 4],
            description="Nocturnal, hypnotic string choir moving in parallel dissonant triads.",
            parts_spec=[
                [(["B3", "D4", "F#4"], 1.5), (["C#4", "E4", "G4"], 0.5), (["D4", "F#4", "A4"], 1.0), (["B3", "D4", "F#4"], 1.0),
                 (["A3", "C#4", "E4"], 2.0), (["B3", "D4", "F#4"], 2.0)],
                [("B2", 4.0), ("F#2", 2.0), ("B2", 2.0)],
            ],
            ring="inner", group="rite",
        ),
        make_motif(
            id="strav-rite-glorification", exNumber="Rite II.3", name="Glorification of the Chosen One",
            opera="The Rite of Spring", family="rite", mood=0.90,
            defaultInstrument="brass", key="E minor", transpose=4, bpm=134, timeSignature=[2, 4],
            description="Fierce hammered accents and swooping woodwind shrieks.",
            parts_spec=[
                [(["E4", "G4", "Bb4", "D5"], 0.5), (None, 0.5), (["F4", "A4", "C5"], 0.5), (["E4", "G4", "Bb4"], 0.5),
                 (["E4", "G4", "Bb4", "D5"], 0.5), (["E4", "G4", "Bb4", "D5"], 0.5), (None, 1.0)],
                [("E2", 1.0), ("Bb2", 1.0), ("E2", 1.0), ("A2", 1.0)],
            ],
            ring="outer", group="rite",
        ),
        make_motif(
            id="strav-rite-ancestors", exNumber="Rite II.4", name="Evocation of the Ancestors",
            opera="The Rite of Spring", family="rite", mood=0.76,
            defaultInstrument="brass", key="F minor", transpose=5, bpm=76, timeSignature=[3, 4],
            description="Solemn, menacing brass summons answered by low woodwind growls.",
            parts_spec=[
                [(["F3", "Ab3", "C4", "E4"], 2.0), (["G3", "Bb3", "Db4"], 1.0),
                 (["F3", "Ab3", "C4", "E4"], 3.0)],
                [("F2", 3.0), ("C2", 3.0)],
            ],
            ring="outer", group="rite",
        ),
        make_motif(
            id="strav-rite-sacrifice", exNumber="Rite II.5", name="Sacrificial Dance",
            opera="The Rite of Spring", family="rite", mood=0.96,
            defaultInstrument="brass", key="D minor", transpose=2, bpm=126, timeSignature=[3, 8],
            description="Razor-sharp jagged brass stabs from the ecstatic final dance.",
            parts_spec=[
                [(["D4", "F4", "Ab4", "C5"], 0.5), (None, 0.5), (["D4", "F4", "Ab4", "C5"], 0.5),
                 (["Eb4", "G4", "A4"], 0.5), (None, 0.5), (["D4", "F4", "Ab4", "C5"], 0.5),
                 (["D4", "F4", "Ab4", "C5"], 0.5), (None, 0.5), (["C4", "E4", "G4", "Bb4"], 1.0)],
                [("D2", 0.5), (None, 0.5), ("A2", 0.5), ("D2", 1.0), ("A2", 0.5), ("D2", 1.5)],
            ],
            ring="inner", group="rite",
        ),

        # =====================================================================
        # THE FIREBIRD (1910) — 8 motifs
        # =====================================================================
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
            ring="inner", group="ballets",
        ),
        make_motif(
            id="strav-firebird-dance", exNumber="Fire II", name="Dance of the Firebird",
            opera="The Firebird", family="firebird", mood=0.58,
            defaultInstrument="woodwinds", key="E minor", transpose=4, bpm=122, timeSignature=[6, 8],
            description="Glittering, darting chromatic arabesques of fire and gold.",
            parts_spec=[
                [("E5", 0.5), ("G5", 0.5), ("Bb5", 0.5), ("A5", 0.5), ("F#5", 0.5), ("Eb5", 0.5),
                 ("E5", 0.5), ("B5", 0.5), ("G5", 0.5), ("E5", 1.5)],
                [(["E3", "Bb3"], 3.0), (["E3", "B3"], 3.0)],
            ],
            ring="outer", group="ballets",
        ),
        make_motif(
            id="strav-firebird-supplication", exNumber="Fire III", name="Supplication of the Firebird",
            opera="The Firebird", family="firebird", mood=0.34,
            defaultInstrument="woodwinds", key="F# minor", transpose=6, bpm=64, timeSignature=[3, 4],
            description="Pleading, shimmering oboe-and-harp lament.",
            parts_spec=[
                [("C#5", 1.0), ("D5", 0.5), ("C#5", 0.5), ("A4", 1.0),
                 ("G#4", 1.0), ("A4", 0.5), ("B4", 0.5), ("F#4", 1.0)],
                [(["F#3", "C#4"], 3.0), (["C#3", "G#3"], 3.0)],
            ],
            ring="outer", group="ballets",
        ),
        make_motif(
            id="strav-firebird-khorovod", exNumber="Fire IV", name="Round Dance of the Princesses",
            opera="The Firebird", family="firebird", mood=0.22,
            defaultInstrument="woodwinds", key="G major", transpose=7, bpm=60, timeSignature=[4, 4],
            description="Tender, lyrical Russian folk melody for solo oboe over warm strings.",
            parts_spec=[
                [("D5", 1.0), ("E5", 0.5), ("D5", 0.5), ("B4", 1.0), ("G4", 1.0),
                 ("A4", 1.0), ("B4", 1.0), ("D5", 2.0)],
                [(["G3", "D4"], 4.0), (["E3", "B3"], 2.0), (["D3", "A3"], 2.0)],
            ],
            ring="outer", group="ballets",
        ),
        make_motif(
            id="strav-firebird-infernal", exNumber="Fire V", name="Infernal Dance of King Kashchei",
            opera="The Firebird", family="firebird", mood=0.90,
            defaultInstrument="brass", key="A minor", transpose=9, bpm=128, timeSignature=[3, 4],
            description="Explosive syncopated brass-and-woodwind frenzy.",
            parts_spec=[
                [(["A3", "Eb4", "G4"], 0.5), (None, 0.5), ("A4", 0.5), ("Bb4", 0.5), ("C#5", 0.5), ("D5", 0.5),
                 ("Eb5", 0.5), ("D5", 0.5), ("C#5", 0.5), ("Bb4", 0.5), ("A4", 1.0)],
                [("A2", 1.5), ("Eb2", 1.5), ("A2", 1.5), ("E2", 1.5)],
            ],
            ring="inner", group="ballets",
        ),
        make_motif(
            id="strav-firebird-berceuse", exNumber="Fire VI", name="Firebird Berceuse (Lullaby)",
            opera="The Firebird", family="firebird", mood=0.18,
            defaultInstrument="woodwinds", key="Eb minor", transpose=3, bpm=58, timeSignature=[4, 4],
            description="Hypnotic chromatic lullaby swaying in the solo bassoon over muted harp.",
            parts_spec=[
                [("Gb4", 1.0), ("F4", 0.5), ("Eb4", 0.5), ("D4", 1.0), ("Eb4", 1.0),
                 ("Gb4", 1.0), ("F4", 0.5), ("Eb4", 0.5), ("Bb3", 2.0)],
                [(["Eb3", "Bb3"], 2.0), (["Eb3", "Cb4"], 2.0), (["Eb3", "Bb3"], 2.0), (["Eb3", "Ab3"], 2.0)],
            ],
            ring="inner", group="ballets",
        ),
        make_motif(
            id="strav-firebird-collapse", exNumber="Fire VII", name="Disappearance of Kashchei's Palace",
            opera="The Firebird", family="firebird", mood=0.62,
            defaultInstrument="harp", key="B major", transpose=11, bpm=74, timeSignature=[4, 4],
            description="Shimmering harp and string tremolos clearing the darkness before dawn.",
            parts_spec=[
                [("B3", 0.5), ("D#4", 0.5), ("F#4", 0.5), ("A#4", 0.5), ("B4", 0.5), ("F#4", 0.5), ("D#4", 0.5), ("B3", 0.5),
                 ("C#4", 0.5), ("E4", 0.5), ("G#4", 0.5), ("B4", 0.5), ("C#5", 2.0)],
                [(["B2", "F#3"], 4.0), (["F#2", "C#3"], 4.0)],
            ],
            ring="outer", group="ballets",
        ),
        make_motif(
            id="strav-firebird-finale", exNumber="Fire VIII", name="Firebird Finale Hymn",
            opera="The Firebird", family="firebird", mood=0.46,
            defaultInstrument="brass", key="B major", transpose=11, bpm=66, timeSignature=[4, 4],
            description="The radiant, glowing Russian folk hymn rising from solo horn to golden splendor.",
            parts_spec=[
                [("B4", 1.0), ("C#5", 1.0), ("D#5", 1.0), ("B4", 1.0),
                 ("F#4", 1.0), ("G#4", 1.0), ("A#4", 1.0), ("F#4", 1.0),
                 ("B4", 1.0), ("C#5", 1.0), ("D#5", 2.0)],
                [(["B2", "F#3"], 4.0), (["F#2", "C#3"], 4.0), (["B2", "F#3", "B3"], 4.0)],
            ],
            ring="inner", group="ballets",
        ),

        # =====================================================================
        # PETRUSHKA (1911) — 8 motifs
        # =====================================================================
        make_motif(
            id="strav-petrushka-fair", exNumber="Pet I", name="Shrovetide Fair Ostinato",
            opera="Petrushka", family="petrushka", mood=0.52,
            defaultInstrument="woodwinds", key="D minor", transpose=2, bpm=122, timeSignature=[3, 4],
            description="Bustling, shimmering crowd ostinato of flutes and accordions at the winter fair.",
            parts_spec=[
                [("D5", 0.5), ("E5", 0.5), ("G5", 0.5), ("E5", 0.5), ("D5", 0.5), ("A4", 0.5),
                 ("D5", 0.5), ("E5", 0.5), ("A5", 0.5), ("G5", 0.5), ("E5", 0.5), ("D5", 0.5)],
                [(["D3", "A3"], 3.0), (["G3", "D4"], 3.0)],
            ],
            ring="inner", group="ballets",
        ),
        make_motif(
            id="strav-petrushka-flute", exNumber="Pet II", name="The Charlatan's Flute Spell",
            opera="Petrushka", family="petrushka", mood=0.36,
            defaultInstrument="woodwinds", key="C major", transpose=0, bpm=86, timeSignature=[4, 4],
            description="Hypnotic solo flute arabesque awakening the three puppets.",
            parts_spec=[
                [("G5", 1.0), ("Ab5", 0.5), ("G5", 0.5), ("F#5", 0.5), ("G5", 0.5), ("E5", 1.0),
                 ("D5", 0.5), ("Eb5", 0.5), ("C5", 1.0), ("G4", 2.0)],
                [(["C3", "G3"], 4.0), (["Db3", "Ab3"], 4.0)],
            ],
            ring="outer", group="ballets",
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
            ring="inner", group="ballets",
        ),
        make_motif(
            id="strav-petrushka-chord", exNumber="Pet IV", name="The Petrushka Polychord",
            opera="Petrushka", family="petrushka", mood=0.74,
            defaultInstrument="brass", key="C major", transpose=0, bpm=112, timeSignature=[2, 4],
            description="Stravinsky's famous tritone clash: bright C major colliding directly with F♯ major.",
            parts_spec=[
                [(["C4", "E4", "G4"], 0.5), (["F#4", "A#4", "C#5"], 0.5),
                 (["C4", "E4", "G4"], 0.5), (["F#4", "A#4", "C#5"], 0.5),
                 (["C4", "E4", "G4", "F#4", "A#4", "C#5"], 2.0)],
                [("C3", 1.0), ("F#2", 1.0), (["C3", "F#3"], 2.0)],
            ],
            ring="inner", group="ballets",
        ),
        make_motif(
            id="strav-petrushka-ballerina", exNumber="Pet V", name="Ballerina's Cornet Dance",
            opera="Petrushka", family="petrushka", mood=0.46,
            defaultInstrument="brass", key="G major", transpose=7, bpm=118, timeSignature=[2, 4],
            description="Perky, mechanical cornet tune strutting in crisp staccato.",
            parts_spec=[
                [("D5", 0.5), ("B4", 0.5), ("G4", 0.5), ("B4", 0.5),
                 ("D5", 0.5), ("G5", 0.5), ("F#5", 0.5), ("D5", 0.5)],
                [("G3", 1.0), ("D3", 1.0), ("G3", 1.0), ("D3", 1.0)],
            ],
            ring="outer", group="ballets",
        ),
        make_motif(
            id="strav-petrushka-waltz", exNumber="Pet VI", name="Waltz of the Ballerina & Moor",
            opera="Petrushka", family="petrushka", mood=0.38,
            defaultInstrument="woodwinds", key="Eb major", transpose=3, bpm=104, timeSignature=[3, 4],
            description="Slightly off-kilter Viennese barrel-organ waltz in bitonal harmony.",
            parts_spec=[
                [("Bb4", 1.0), ("Eb5", 1.0), ("G5", 1.0), ("F5", 1.0), ("Eb5", 1.0), ("D5", 1.0)],
                [("Eb3", 1.0), (["G3", "Bb3"], 1.0), (["G3", "Bb3"], 1.0),
                 ("Bb2", 1.0), (["F3", "Ab3"], 1.0), (["F3", "Ab3"], 1.0)],
            ],
            ring="outer", group="ballets",
        ),
        make_motif(
            id="strav-petrushka-wetnurses", exNumber="Pet VII", name="Dance of the Wet-Nurses",
            opera="Petrushka", family="petrushka", mood=0.48,
            defaultInstrument="woodwinds", key="A major", transpose=9, bpm=106, timeSignature=[2, 4],
            description="Hearty Russian folk melody ('Down the Petersky Road') in bright reeds.",
            parts_spec=[
                [("E5", 0.5), ("E5", 0.5), ("C#5", 0.5), ("A4", 0.5),
                 ("B4", 0.5), ("C#5", 0.5), ("D5", 0.5), ("B4", 0.5)],
                [("A3", 1.0), ("E3", 1.0), ("D3", 1.0), ("E3", 1.0)],
            ],
            ring="outer", group="ballets",
        ),
        make_motif(
            id="strav-petrushka-ghost", exNumber="Pet VIII", name="Petrushka's Ghost (Final Jeer)",
            opera="Petrushka", family="petrushka", mood=0.80,
            defaultInstrument="brass", key="C major", transpose=0, bpm=94, timeSignature=[2, 4],
            description="Petrushka's mocking bitonal trumpet apparition above the puppet theater.",
            parts_spec=[
                [(["C5", "F#5"], 0.5), (["E5", "A#5"], 0.5), (["G5", "C#6"], 1.0),
                 (["F#5", "C5"], 0.5), (None, 0.5), (["C4", "F#4"], 1.0)],
                [("C2", 2.0), ("F#2", 2.0)],
            ],
            ring="outer", group="ballets",
        ),

        # =====================================================================
        # L'HISTOIRE DU SOLDAT (1918) — 7 motifs
        # =====================================================================
        make_motif(
            id="strav-soldat-march", exNumber="Soldat I", name="The Soldier's March",
            opera="L'Histoire du Soldat", family="chamber", mood=0.58,
            defaultInstrument="strings", key="G major", transpose=7, bpm=114, timeSignature=[2, 4],
            description="Wry, off-kilter walking bass beneath jagged violin-and-cornet march phrases.",
            parts_spec=[
                [("G4", 0.5), ("B4", 0.5), ("D5", 0.5), ("C#5", 0.5), ("B4", 0.5), ("G4", 0.5), ("A4", 1.0)],
                [("G2", 0.5), ("D3", 0.5), ("G2", 0.5), ("D3", 0.5), ("A2", 0.5), ("E3", 0.5), ("G2", 1.0)],
            ],
            ring="inner", group="neoclassical",
        ),
        make_motif(
            id="strav-soldat-brook", exNumber="Soldat II", name="Airs by a Stream",
            opera="L'Histoire du Soldat", family="chamber", mood=0.28,
            defaultInstrument="strings", key="D major", transpose=2, bpm=76, timeSignature=[4, 4],
            description="Rustic solo violin fiddling beside the brook before the Devil appears.",
            parts_spec=[
                [("D4", 0.5), ("A4", 0.5), ("F#4", 0.5), ("A4", 0.5), ("G4", 0.5), ("B4", 0.5), ("A4", 1.0),
                 ("F#4", 0.5), ("E4", 0.5), ("D4", 1.0), ("A3", 2.0)],
                [("D3", 2.0), ("G2", 2.0), ("A2", 2.0), ("D3", 2.0)],
            ],
            ring="outer", group="neoclassical",
        ),
        make_motif(
            id="strav-soldat-royal", exNumber="Soldat III", name="Royal March (Trombone & Cornet)",
            opera="L'Histoire du Soldat", family="chamber", mood=0.68,
            defaultInstrument="brass", key="Bb major", transpose=10, bpm=118, timeSignature=[4, 4],
            description="Biting, swaggering pasodoble fanfare for cornet and trombone.",
            parts_spec=[
                [("F4", 0.5), ("Bb4", 0.5), ("D5", 1.0), ("C5", 0.5), ("Bb4", 0.5), ("A4", 1.0),
                 ("G4", 0.5), ("A4", 0.5), ("Bb4", 1.0), ("F4", 1.0), (None, 1.0)],
                [("Bb2", 1.0), ("F2", 1.0), ("Bb2", 1.0), ("F2", 1.0), ("Eb2", 1.0), ("F2", 1.0), ("Bb2", 2.0)],
            ],
            ring="inner", group="neoclassical",
        ),
        make_motif(
            id="strav-soldat-tango", exNumber="Soldat IV", name="Soldier's Tango",
            opera="L'Histoire du Soldat", family="chamber", mood=0.44,
            defaultInstrument="strings", key="E minor", transpose=4, bpm=86, timeSignature=[4, 4],
            description="Sinuous, angular modernist tango for solo violin and dry percussion.",
            parts_spec=[
                [("E4", 0.75), ("G4", 0.25), ("B4", 0.5), ("C5", 0.5), ("B4", 1.0), ("A#4", 1.0),
                 ("B4", 0.75), ("G4", 0.25), ("F#4", 1.0), ("E4", 2.0)],
                [("E2", 1.5), ("B2", 0.5), ("E2", 1.0), ("B2", 1.0), ("E2", 1.5), ("B2", 0.5), ("E2", 2.0)],
            ],
            ring="outer", group="neoclassical",
        ),
        make_motif(
            id="strav-soldat-ragtime", exNumber="Soldat V", name="Soldier's Ragtime",
            opera="L'Histoire du Soldat", family="chamber", mood=0.64,
            defaultInstrument="woodwinds", key="C major", transpose=0, bpm=116, timeSignature=[2, 4],
            description="Syncopated jazz-age clarinet & violin ragtime.",
            parts_spec=[
                [("E4", 0.25), ("G4", 0.5), ("A4", 0.25), ("C5", 0.5), ("Bb4", 0.5),
                 ("A4", 0.25), ("G4", 0.5), ("E4", 0.25), ("C4", 1.0)],
                [("C3", 0.5), ("G3", 0.5), ("C3", 0.5), ("G3", 0.5), ("F2", 0.5), ("C3", 0.5), ("G2", 1.0)],
            ],
            ring="outer", group="neoclassical",
        ),
        make_motif(
            id="strav-soldat-chorale", exNumber="Soldat VI", name="Great Chorale",
            opera="L'Histoire du Soldat", family="chamber", mood=0.40,
            defaultInstrument="brass", key="A minor", transpose=9, bpm=56, timeSignature=[4, 4],
            description="Refracted, modernist Bach-style chorale with bittersweet cross-relations.",
            parts_spec=[
                [(["A3", "E4", "C5"], 2.0), (["G3", "D4", "B4"], 2.0), (["F3", "C4", "A4"], 2.0), (["E3", "B3", "G#4"], 2.0)],
            ],
            ring="inner", group="neoclassical",
        ),
        make_motif(
            id="strav-soldat-devil", exNumber="Soldat VII", name="Triumphal March of the Devil",
            opera="L'Histoire du Soldat", family="chamber", mood=0.86,
            defaultInstrument="brass", key="D minor", transpose=2, bpm=124, timeSignature=[2, 4],
            description="Relentless, sneering closing march as the Devil claims the Soldier.",
            parts_spec=[
                [("D4", 0.5), ("F4", 0.5), ("Ab4", 0.5), ("G4", 0.5), ("F4", 0.5), ("E4", 0.5), ("D4", 1.0)],
                [("D2", 0.5), ("A2", 0.5), ("D2", 0.5), ("Ab2", 0.5), ("D2", 0.5), ("A2", 0.5), ("D2", 1.0)],
            ],
            ring="outer", group="neoclassical",
        ),

        # =====================================================================
        # LES NOCES (1923), PULCINELLA (1920), OCTET (1923) & APOLLO (1928) — 11 motifs
        # =====================================================================
        make_motif(
            id="strav-noces-tresses", exNumber="Noces I", name="Les Noces: The Tresses",
            opera="Les Noces", family="neoclassical", mood=0.72,
            defaultInstrument="harp", key="E minor", transpose=4, bpm=116, timeSignature=[3, 4],
            description="Percussive four-piano wedding chant hammering around a narrow Russian folk fourth.",
            parts_spec=[
                [("E4", 0.5), ("B4", 0.5), ("D5", 0.5), ("B4", 0.5), ("E4", 0.5), ("B4", 0.5),
                 ("D5", 0.5), ("E5", 0.5), ("D5", 0.5), ("B4", 1.5)],
                [(["E2", "B2"], 1.5), (["E2", "D3"], 1.5), (["E2", "B2"], 3.0)],
            ],
            ring="inner", group="neoclassical",
        ),
        make_motif(
            id="strav-noces-bells", exNumber="Noces II", name="Les Noces: Bridal Bells",
            opera="Les Noces", family="neoclassical", mood=0.26,
            defaultInstrument="harp", key="C major", transpose=0, bpm=58, timeSignature=[4, 4],
            description="The unforgettable, suspended final bell-chords tolling into quiet eternity.",
            parts_spec=[
                [(["C3", "G3", "B3", "D4", "G4"], 3.0), (None, 1.0),
                 (["C3", "G3", "B3", "D4", "G4"], 4.0)],
            ],
            ring="outer", group="neoclassical",
        ),
        make_motif(
            id="strav-pulcinella-overture", exNumber="Pulc I", name="Pulcinella Overture",
            opera="Pulcinella", family="neoclassical", mood=0.38,
            defaultInstrument="strings", key="G major", transpose=7, bpm=108, timeSignature=[4, 4],
            description="Crisp, sparkling neoclassical string ouverture winking at Pergolesi.",
            parts_spec=[
                [("G4", 0.5), ("B4", 0.5), ("D5", 1.0), ("C5", 0.5), ("B4", 0.5), ("A4", 1.0),
                 ("B4", 0.5), ("G4", 0.5), ("A4", 0.5), ("F#4", 0.5), ("G4", 2.0)],
                [("G3", 1.0), ("B3", 1.0), ("C3", 1.0), ("D3", 1.0), ("G3", 1.0), ("D3", 1.0), ("G2", 2.0)],
            ],
            ring="inner", group="neoclassical",
        ),
        make_motif(
            id="strav-pulcinella-gavotte", exNumber="Pulc II", name="Pulcinella Gavotte",
            opera="Pulcinella", family="neoclassical", mood=0.32,
            defaultInstrument="woodwinds", key="D major", transpose=2, bpm=96, timeSignature=[2, 4],
            description="Poised, witty wind gavotte with dry neoclassical spice.",
            parts_spec=[
                [("A4", 0.5), ("D5", 0.5), ("F#5", 0.5), ("E5", 0.5),
                 ("D5", 0.5), ("C#5", 0.5), ("B4", 0.5), ("A4", 0.5)],
                [("D3", 1.0), ("A2", 1.0), ("B2", 1.0), ("F#2", 1.0)],
            ],
            ring="outer", group="neoclassical",
        ),
        make_motif(
            id="strav-pulcinella-tarantella", exNumber="Pulc III", name="Pulcinella Tarantella",
            opera="Pulcinella", family="neoclassical", mood=0.66,
            defaultInstrument="strings", key="Bb major", transpose=10, bpm=132, timeSignature=[6, 8],
            description="Whirling Neapolitan 6/8 romp punctuated by cheeky bass bursts.",
            parts_spec=[
                [("Bb4", 0.5), ("D5", 0.5), ("F5", 0.5), ("D5", 0.5), ("C5", 0.5), ("Bb4", 0.5),
                 ("A4", 0.5), ("C5", 0.5), ("F5", 0.5), ("Eb5", 0.5), ("D5", 0.5), ("C5", 0.5)],
                [("Bb2", 1.5), ("F2", 1.5), ("F2", 1.5), ("Bb2", 1.5)],
            ],
            ring="outer", group="neoclassical",
        ),
        make_motif(
            id="strav-octet-sinfonia", exNumber="Octet I", name="Octet: Sinfonia (Lento)",
            opera="Octet for Wind Instruments", family="neoclassical", mood=0.34,
            defaultInstrument="woodwinds", key="Eb major", transpose=3, bpm=66, timeSignature=[4, 4],
            description="Cool, architectural wind-octet chords opening Stravinsky's neoclassical manifesto.",
            parts_spec=[
                [(["Eb3", "Bb3", "G4"], 1.5), (["F3", "C4", "Ab4"], 0.5), (["G3", "D4", "Bb4"], 2.0),
                 (["Ab3", "Eb4", "C5"], 1.0), (["G3", "D4", "B4"], 1.0), (["Eb3", "Bb3", "G4"], 2.0)],
            ],
            ring="outer", group="neoclassical",
        ),
        make_motif(
            id="strav-octet-waltz", exNumber="Octet II", name="Octet: Tema con Variazioni",
            opera="Octet for Wind Instruments", family="neoclassical", mood=0.46,
            defaultInstrument="woodwinds", key="D minor", transpose=2, bpm=94, timeSignature=[3, 4],
            description="Dry, geometric wind theme turning gracefully in three-quarter time.",
            parts_spec=[
                [("D5", 1.0), ("A4", 0.5), ("Bb4", 0.5), ("C5", 1.0),
                 ("Bb4", 1.0), ("A4", 1.0), ("G4", 1.0)],
                [("D3", 1.0), ("A3", 2.0), ("G3", 1.0), ("D3", 2.0)],
            ],
            ring="outer", group="neoclassical",
        ),
        make_motif(
            id="strav-apollo-birth", exNumber="Apollo I", name="Birth of Apollo (Prologue)",
            opera="Apollon musagète", family="neoclassical", mood=0.30,
            defaultInstrument="strings", key="C major", transpose=0, bpm=62, timeSignature=[4, 4],
            description="Dignified French-overture dotted rhythms for luminous string orchestra.",
            parts_spec=[
                [("C4", 1.5), ("G4", 0.5), ("E5", 1.5), ("D5", 0.5),
                 ("C5", 1.0), ("B4", 0.5), ("A4", 0.5), ("G4", 2.0)],
                [(["C3", "G3"], 2.0), (["E3", "C4"], 2.0), (["F3", "C4"], 2.0), (["G2", "D3"], 2.0)],
            ],
            ring="inner", group="neoclassical",
        ),
        make_motif(
            id="strav-apollo-calliope", exNumber="Apollo II", name="Variation of Calliope",
            opera="Apollon musagète", family="neoclassical", mood=0.24,
            defaultInstrument="strings", key="A minor", transpose=9, bpm=72, timeSignature=[6, 8],
            description="Poetic alexandrine cadence in flowing compound string lines.",
            parts_spec=[
                [("E5", 1.0), ("C5", 0.5), ("B4", 1.0), ("A4", 0.5),
                 ("G#4", 1.0), ("A4", 0.5), ("B4", 1.5)],
                [("A3", 1.5), ("F3", 1.5), ("E3", 3.0)],
            ],
            ring="outer", group="neoclassical",
        ),
        make_motif(
            id="strav-apollo-terpsichore", exNumber="Apollo III", name="Variation of Terpsichore",
            opera="Apollon musagète", family="neoclassical", mood=0.36,
            defaultInstrument="strings", key="F major", transpose=5, bpm=98, timeSignature=[4, 4],
            description="Graceful, airy dance of the Muse of Dance in plucked and bowed strings.",
            parts_spec=[
                [("A4", 0.5), ("C5", 0.5), ("F5", 1.0), ("E5", 0.5), ("D5", 0.5), ("C5", 1.0),
                 ("Bb4", 0.5), ("A4", 0.5), ("G4", 1.0), ("F4", 2.0)],
                [("F3", 2.0), ("C3", 2.0), ("G3", 2.0), ("F3", 2.0)],
            ],
            ring="outer", group="neoclassical",
        ),
        make_motif(
            id="strav-apollo-apotheosis", exNumber="Apollo IV", name="Apotheosis (Ascent to Parnassus)",
            opera="Apollon musagète", family="neoclassical", mood=0.14,
            defaultInstrument="strings", key="B minor", transpose=11, bpm=52, timeSignature=[4, 4],
            description="Serene, marble-pure ascending string chords closing Apollo in timeless calm.",
            parts_spec=[
                [(["B2", "F#3", "D4", "B4"], 2.0), (["C#3", "G3", "E4", "A4"], 2.0),
                 (["D3", "A3", "F#4", "D5"], 2.0), (["B2", "F#3", "D4", "F#4"], 2.0)],
            ],
            ring="outer", group="neoclassical",
        ),
    ]


def build_transitions(motives):
    by_id = {m["id"]: m for m in motives}
    full = {m["id"]: {} for m in motives}
    cooc = {m["id"]: {} for m in motives}

    # Narrative / movement-order arcs get strong sequential priority
    curated_arcs = [
        # Symphony of Psalms complete 3-movement arc
        ("strav-psalms-chord", "strav-psalms-ostinato", 5.0),
        ("strav-psalms-ostinato", "strav-psalms-auribus", 4.6),
        ("strav-psalms-auribus", "strav-psalms-nesileas", 4.6),
        ("strav-psalms-nesileas", "strav-psalms-fugue", 5.0),
        ("strav-psalms-fugue", "strav-psalms-counter", 4.8),
        ("strav-psalms-counter", "strav-psalms-expectans", 4.8),
        ("strav-psalms-expectans", "strav-psalms-canticum", 4.6),
        ("strav-psalms-canticum", "strav-psalms-sperabunt", 4.8),
        ("strav-psalms-sperabunt", "strav-psalms-alleluia", 5.0),
        ("strav-psalms-alleluia", "strav-psalms-hymn", 4.8),
        ("strav-psalms-hymn", "strav-psalms-tubae", 4.2),
        ("strav-psalms-tubae", "strav-psalms-cymbalis", 4.6),
        ("strav-psalms-cymbalis", "strav-psalms-laudate", 5.0),
        ("strav-psalms-laudate", "strav-psalms-alleluia", 4.5),
        # Rite of Spring arc
        ("strav-rite-bassoon", "strav-rite-augurs", 4.8),
        ("strav-rite-augurs", "strav-rite-abduction", 4.2),
        ("strav-rite-abduction", "strav-rite-rounds", 4.2),
        ("strav-rite-rounds", "strav-rite-tribes", 4.2),
        ("strav-rite-tribes", "strav-rite-sage", 4.4),
        ("strav-rite-sage", "strav-rite-earth", 4.6),
        ("strav-rite-earth", "strav-rite-night", 4.4),
        ("strav-rite-night", "strav-rite-mystic", 4.8),
        ("strav-rite-mystic", "strav-rite-glorification", 4.4),
        ("strav-rite-glorification", "strav-rite-ancestors", 4.4),
        ("strav-rite-ancestors", "strav-rite-sacrifice", 5.0),
        # Firebird arc
        ("strav-firebird-intro", "strav-firebird-dance", 4.5),
        ("strav-firebird-dance", "strav-firebird-supplication", 4.2),
        ("strav-firebird-supplication", "strav-firebird-khorovod", 4.4),
        ("strav-firebird-khorovod", "strav-firebird-infernal", 4.6),
        ("strav-firebird-infernal", "strav-firebird-berceuse", 4.8),
        ("strav-firebird-berceuse", "strav-firebird-collapse", 4.6),
        ("strav-firebird-collapse", "strav-firebird-finale", 5.0),
        # Petrushka arc
        ("strav-petrushka-fair", "strav-petrushka-flute", 4.4),
        ("strav-petrushka-flute", "strav-petrushka-russian", 4.6),
        ("strav-petrushka-russian", "strav-petrushka-chord", 4.8),
        ("strav-petrushka-chord", "strav-petrushka-ballerina", 4.4),
        ("strav-petrushka-ballerina", "strav-petrushka-waltz", 4.4),
        ("strav-petrushka-waltz", "strav-petrushka-wetnurses", 4.4),
        ("strav-petrushka-wetnurses", "strav-petrushka-ghost", 4.8),
        # Soldat & Neoclassical arcs
        ("strav-soldat-march", "strav-soldat-brook", 4.4),
        ("strav-soldat-brook", "strav-soldat-royal", 4.4),
        ("strav-soldat-royal", "strav-soldat-tango", 4.4),
        ("strav-soldat-tango", "strav-soldat-ragtime", 4.4),
        ("strav-soldat-ragtime", "strav-soldat-chorale", 4.4),
        ("strav-soldat-chorale", "strav-soldat-devil", 4.6),
        ("strav-noces-tresses", "strav-noces-bells", 4.8),
        ("strav-pulcinella-overture", "strav-pulcinella-gavotte", 4.4),
        ("strav-pulcinella-gavotte", "strav-pulcinella-tarantella", 4.4),
        ("strav-octet-sinfonia", "strav-octet-waltz", 4.4),
        ("strav-apollo-birth", "strav-apollo-calliope", 4.5),
        ("strav-apollo-calliope", "strav-apollo-terpsichore", 4.5),
        ("strav-apollo-terpsichore", "strav-apollo-apotheosis", 4.8),
        # Cross-work poetic bridges
        ("strav-psalms-laudate", "strav-apollo-apotheosis", 3.6),
        ("strav-psalms-laudate", "strav-noces-bells", 3.8),
        ("strav-psalms-laudate", "strav-firebird-finale", 3.4),
        ("strav-apollo-apotheosis", "strav-psalms-alleluia", 3.8),
    ]

    curated_map = {}
    for a, b, w in curated_arcs:
        curated_map[(a, b)] = w

    for i, a in enumerate(motives):
        trans_scored = []
        cooc_scored = []
        for j, b in enumerate(motives):
            if i == j:
                continue
            same_meter = a["meterGroup"] == b["meterGroup"]
            same_ts = a["timeSignature"] == b["timeSignature"]
            same_work = a["opera"] == b["opera"]
            same_fam = a["family"] == b["family"]
            mood_diff = abs(a["mood"] - b["mood"])
            dens_diff = abs(a["rhythmicDensity"] - b["rhythmicDensity"])

            tw = curated_map.get((a["id"], b["id"]), 0.0)
            if same_work:
                tw += 2.2
            elif same_fam:
                tw += 1.3
            if same_ts:
                tw += 1.8
            elif same_meter:
                tw += 1.1
            elif tw == 0.0 and mood_diff < 0.2:
                tw += 0.35
            if tw > 0:
                tw += max(0.0, 0.9 - mood_diff * 1.8)
                trans_scored.append((tw, b["id"]))

            # Simultaneous ostinato layering: strictly match meterGroup!
            if same_meter:
                cw = 1.6 if same_ts else 1.0
                if same_work:
                    cw += 2.0
                elif same_fam:
                    cw += 1.0
                if 0.6 <= dens_diff <= 3.5:
                    cw += 1.8
                if a["defaultInstrument"] != b["defaultInstrument"]:
                    cw += 0.8
                cooc_scored.append((cw, b["id"]))

        trans_scored.sort(reverse=True)
        for w, dst in trans_scored[:14]:
            full[a["id"]][dst] = round(w, 2)

        cooc_scored.sort(reverse=True)
        for w, dst in cooc_scored[:10]:
            cooc[a["id"]][dst] = round(w, 2)

    journeys_map = {
        "psalms": [m["id"] for m in motives if m["family"] == "psalms"],
        "rite": [m["id"] for m in motives if m["family"] == "rite"],
        "ballets": [m["id"] for m in motives if m["family"] in ("rite", "firebird", "petrushka")],
        "neoclassical": [m["id"] for m in motives if m["family"] in ("chamber", "neoclassical", "psalms")],
    }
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
            "scenes": len(journeys_map) * 5,
            "steps": unique_edges,
            "uniqueTransitions": unique_edges,
            "connectedMotifs": len(motives),
        },
        "full": full,
        "cooccurrence": cooc,
        "operas": operas,
    }


def main():
    motives = build_stravinsky_motives()
    transitions = build_transitions(motives)
    for m in motives:
        m.pop("_group", None)

    pack = {
        "id": "stravinsky",
        "title": "Endless Stravinsky",
        "tagline": "Symphony of Psalms, Rite, Firebird, Petrushka & Apollo—in perpetual motion",
        "composer": "Igor Stravinsky",
        "benchmarkHours": 5,
        "benchmarkLabel": "of Stravinsky's ballets & Psalms",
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
            {"id": "psalms", "label": "Symphony of Psalms", "color": "#5b8c8e"},
            {"id": "rite", "label": "Rite of Spring", "color": "#a84239"},
            {"id": "firebird", "label": "The Firebird", "color": "#c86d44"},
            {"id": "petrushka", "label": "Petrushka", "color": "#d4a84f"},
            {"id": "chamber", "label": "Soldier's Tale", "color": "#789c68"},
            {"id": "neoclassical", "label": "Noces, Pulcinella & Apollo", "color": "#9b7cb8"},
        ],
        "journeys": [
            {"id": "markov", "label": "Full Stravinsky Markov"},
            {"id": "psalms", "label": "Symphony of Psalms (14)"},
            {"id": "rite", "label": "The Rite of Spring"},
            {"id": "ballets", "label": "Russian Ballets"},
            {"id": "neoclassical", "label": "Psalms & Neoclassical"},
            {"id": "free", "label": "Free Atmosphere"},
        ],
        "openers": {
            "default": ["strav-psalms-chord", "strav-psalms-laudate", "strav-rite-bassoon", "strav-firebird-berceuse"],
            "psalms": ["strav-psalms-chord", "strav-psalms-fugue", "strav-psalms-alleluia", "strav-psalms-laudate"],
            "rite": ["strav-rite-bassoon", "strav-rite-night", "strav-rite-rounds"],
            "ballets": ["strav-rite-bassoon", "strav-firebird-intro", "strav-petrushka-fair"],
            "neoclassical": ["strav-psalms-chord", "strav-apollo-birth", "strav-pulcinella-overture", "strav-soldat-march"],
        },
    }

    PACK_DIR.mkdir(parents=True, exist_ok=True)
    (PACK_DIR / "pack.json").write_text(json.dumps(pack, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (PACK_DIR / "motives.json").write_text(json.dumps(motives, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (PACK_DIR / "transitions.json").write_text(json.dumps(transitions, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    idx = json.loads(PACKS_INDEX.read_text(encoding="utf-8"))
    for entry in idx:
        if entry["id"] == "stravinsky":
            entry["name"] = f"Stravinsky · Psalms, Ballets & Apollo ({len(motives)})"
    PACKS_INDEX.write_text(json.dumps(idx, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    inner = sum(1 for m in motives if m.get("ring") == "inner")
    psalms = sum(1 for m in motives if m["family"] == "psalms")
    print(f"Built Stravinsky pack: {len(motives)} motifs ({inner} inner, {len(motives)-inner} outer, {psalms} Symphony of Psalms), {transitions['stats']['uniqueTransitions']} transitions")


if __name__ == "__main__":
    main()
