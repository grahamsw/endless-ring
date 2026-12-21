#!/usr/bin/env python3
"""
Builds the expanded 60-motif Endless Mahler pack (all 100% public domain, d. 1911):
  - Symphony No. 1 (Titan)          — 6 motifs
  - Symphony No. 2 (Resurrection)   — 6 motifs
  - Symphony No. 3                  — 5 motifs
  - Symphony No. 4                  — 5 motifs
  - Symphony No. 5                  — 6 motifs
  - Symphony No. 6 (Tragic)         — 5 motifs
  - Symphony No. 7 (Song of Night)  — 5 motifs
  - Symphony No. 8                  — 4 motifs
  - Das Lied von der Erde           — 6 motifs
  - Symphony No. 9 & No. 10 Adagio  — 6 motifs
  - Orchestral Lieder (Wayfarer,
    Kindertotenlieder, Rückert)     — 6 motifs

Outputs:
  - public/data/packs/mahler/pack.json
  - public/data/packs/mahler/motives.json
  - public/data/packs/mahler/transitions.json
  - updates Mahler entry in public/data/packs/index.json
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK_DIR = ROOT / "public" / "data" / "packs" / "mahler"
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
    era: str = "early",
    is_adagio: bool = False,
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
        "source": "mahler",
        "ring": ring,
        "rhythmicDensity": round(total_events / total_beats, 2),
        "_era": era,
        "_adagio": is_adagio,
    }


def build_mahler_motives():
    return [
        # =====================================================================
        # SYMPHONY NO. 1 ("TITAN") — 6 motifs
        # =====================================================================
        make_motif(
            id="mahler-1-naturlaut", exNumber="Sym. 1.I", name="Naturlaut (Falling Fourths)",
            opera="Symphony No. 1", family="nature", mood=0.16,
            defaultInstrument="woodwinds", key="D major", transpose=2, bpm=60, timeSignature=[4, 4],
            description="Primeval descending fourths emerging out of a 7-octave sustained A pedal.",
            parts_spec=[
                [("A5", 1.5), ("E5", 2.5), ("A4", 1.5), ("E4", 2.5)],
                [("A3", 4.0), ("A2", 4.0)],
            ],
            ring="inner", era="early", is_adagio=True,
        ),
        make_motif(
            id="mahler-1-fanfare", exNumber="Sym. 1.I", name="Distant Clarinet & Brass Call",
            opera="Symphony No. 1", family="nature", mood=0.36,
            defaultInstrument="brass", key="D major", transpose=2, bpm=76, timeSignature=[4, 4],
            description="Offstage-style trumpet fanfare rising over the misty opening landscape.",
            parts_spec=[
                [("A4", 0.5), ("D5", 0.5), ("F#5", 1.5), ("E5", 0.5), ("D5", 1.0), ("A4", 2.0)],
                [(["D3", "A3"], 4.0), (["A2", "E3"], 2.0)],
            ],
            ring="inner", era="early",
        ),
        make_motif(
            id="mahler-1-landler", exNumber="Sym. 1.II", name="Titan Ländler (Kräftig bewegt)",
            opera="Symphony No. 1", family="nature", mood=0.46,
            defaultInstrument="strings", key="A major", transpose=9, bpm=112, timeSignature=[3, 4],
            description="Stomping Austrian country dance driven by a booming open-fifth bass.",
            parts_spec=[
                [("E4", 1.0), ("A4", 1.0), ("C#5", 1.0), ("B4", 1.0), ("A4", 1.0), ("F#4", 1.0),
                 ("E4", 1.0), ("A4", 1.0), ("C#5", 1.0), ("E5", 3.0)],
                [("A2", 1.0), ("E3", 2.0), ("D2", 1.0), ("A2", 2.0), ("A2", 1.0), ("E3", 2.0), ("A2", 3.0)],
            ],
            ring="outer", era="early",
        ),
        make_motif(
            id="mahler-1-funeral", exNumber="Sym. 1.III", name="Hunter's Funeral March",
            opera="Symphony No. 1", family="fate", mood=0.68,
            defaultInstrument="strings", key="D minor", transpose=2, bpm=66, timeSignature=[4, 4],
            description="Haunting minor-key canon on 'Frère Jacques' led by solo contrabass.",
            parts_spec=[
                [("D3", 1.0), ("E3", 1.0), ("F3", 1.0), ("D3", 1.0),
                 ("D3", 1.0), ("E3", 1.0), ("F3", 1.0), ("D3", 1.0),
                 ("F3", 1.0), ("G3", 1.0), ("A3", 2.0)],
                [("D2", 2.0), ("A1", 2.0), ("D2", 2.0), ("A1", 2.0), ("D2", 2.0), ("A1", 2.0)],
            ],
            ring="inner", era="early",
        ),
        make_motif(
            id="mahler-1-klezmer", exNumber="Sym. 1.III", name="Bohemian Street Band",
            opera="Symphony No. 1", family="nature", mood=0.58,
            defaultInstrument="woodwinds", key="D minor", transpose=2, bpm=94, timeSignature=[2, 4],
            description="Wry, nasal oboe-and-clarinet klezmer band interrupting the funeral march.",
            parts_spec=[
                [("A4", 0.5), ("Bb4", 0.5), ("C#5", 0.5), ("D5", 0.5),
                 ("C#5", 0.5), ("Bb4", 0.5), ("A4", 1.0)],
                [("D3", 0.5), ("A3", 0.5), ("D3", 0.5), ("A3", 0.5), ("G2", 0.5), ("A2", 0.5), ("D3", 1.0)],
            ],
            ring="outer", era="early",
        ),
        make_motif(
            id="mahler-1-triumph", exNumber="Sym. 1.IV", name="Titan Finale: Standing Horns",
            opera="Symphony No. 1", family="heroic", mood=0.80,
            defaultInstrument="brass", key="D major", transpose=2, bpm=104, timeSignature=[4, 4],
            description="Blazing D-major horn chorale triumphing over the opening storm.",
            parts_spec=[
                [(["D4", "A4", "D5"], 2.0), (["E4", "A4", "C#5"], 1.0), (["F#4", "A4", "D5"], 1.0),
                 (["G4", "B4", "E5"], 2.0), (["F#4", "A4", "D5"], 2.0)],
                [("D2", 4.0), ("A2", 2.0), ("D2", 2.0)],
            ],
            ring="outer", era="early",
        ),

        # =====================================================================
        # SYMPHONY NO. 2 ("RESURRECTION") — 6 motifs
        # =====================================================================
        make_motif(
            id="mahler-2-totenfeier", exNumber="Sym. 2.I", name="Totenfeier (Funeral Rites)",
            opera="Symphony No. 2", family="fate", mood=0.86,
            defaultInstrument="strings", key="C minor", transpose=0, bpm=84, timeSignature=[4, 4],
            description="Fierce, surging low-string eruption launching the Resurrection Symphony.",
            parts_spec=[
                [("C3", 0.25), ("D3", 0.25), ("Eb3", 0.5), ("F3", 0.5), ("G3", 0.5), ("Ab3", 1.0), ("G3", 0.5), ("F3", 0.5), ("Eb3", 1.0), ("D3", 1.0), ("C3", 2.0)],
                [(["C2", "G2"], 4.0), (["Ab1", "Eb2"], 2.0), (["G1", "D2"], 2.0)],
            ],
            ring="inner", era="early",
        ),
        make_motif(
            id="mahler-2-landler", exNumber="Sym. 2.II", name="Andante Moderato (Sunlit Memory)",
            opera="Symphony No. 2", family="nature", mood=0.28,
            defaultInstrument="strings", key="Ab major", transpose=8, bpm=82, timeSignature=[3, 4],
            description="Graceful, nostalgic Ländler recalling a sunlit hour from the hero's life.",
            parts_spec=[
                [("C5", 1.0), ("Eb5", 1.5), ("Db5", 0.5), ("C5", 1.0), ("Bb4", 1.0), ("Ab4", 1.0),
                 ("Bb4", 1.5), ("C5", 0.5), ("Ab4", 1.0), ("Eb4", 3.0)],
                [("Ab2", 3.0), ("Eb3", 3.0), ("Eb2", 3.0), ("Ab2", 3.0)],
            ],
            ring="outer", era="early",
        ),
        make_motif(
            id="mahler-2-fish", exNumber="Sym. 2.III", name="St. Anthony's Sermon to the Fishes",
            opera="Symphony No. 2", family="fate", mood=0.64,
            defaultInstrument="woodwinds", key="C minor", transpose=0, bpm=108, timeSignature=[3, 8],
            description="Swirling, ironic perpetuum mobile of winds and strings.",
            parts_spec=[
                [("G4", 0.5), ("C5", 0.5), ("Eb5", 0.5), ("D5", 0.5), ("C5", 0.5), ("B4", 0.5),
                 ("C5", 0.5), ("G4", 0.5), ("Ab4", 0.5), ("G4", 1.5)],
                [("C3", 1.5), ("G2", 1.5), ("C3", 1.5), ("G2", 1.5)],
            ],
            ring="outer", era="early",
        ),
        make_motif(
            id="mahler-2-urlicht", exNumber="Sym. 2.IV", name="Urlicht (Primeval Light)",
            opera="Symphony No. 2", family="transcendence", mood=0.24,
            defaultInstrument="brass", key="Db major", transpose=1, bpm=54, timeSignature=[4, 4],
            description="Radiant, hymn-like brass chorale: 'O Röschen rot!'",
            parts_spec=[
                [(["Db3", "Ab3", "F4"], 2.0), (["Eb3", "Bb3", "Gb4"], 2.0), (["F3", "C4", "Ab4"], 2.0), (["Gb3", "Db4", "Bb4"], 2.0),
                 (["Ab3", "Eb4", "Ab4"], 2.0), (["Db3", "Ab3", "F4"], 2.0)],
            ],
            ring="inner", era="early", is_adagio=True,
        ),
        make_motif(
            id="mahler-2-judgment", exNumber="Sym. 2.V", name="The Great Summons (Offstage Horns)",
            opera="Symphony No. 2", family="heroic", mood=0.74,
            defaultInstrument="brass", key="Eb major", transpose=3, bpm=68, timeSignature=[4, 4],
            description="Distant apocalyptic horn call echoing across empty space before the Resurrection.",
            parts_spec=[
                [("Bb4", 1.5), ("Eb5", 0.5), ("G5", 2.0), ("F5", 1.0), ("Eb5", 1.0), ("Bb4", 2.0)],
                [(["Eb2", "Bb2"], 4.0), (["Bb2", "F3"], 4.0)],
            ],
            ring="outer", era="early",
        ),
        make_motif(
            id="mahler-2-resurrection", exNumber="Sym. 2.V", name="Resurrection Chorale",
            opera="Symphony No. 2", family="transcendence", mood=0.52,
            defaultInstrument="brass", key="Eb major", transpose=3, bpm=60, timeSignature=[4, 4],
            description="The soaring chorale of triumph: 'Aufersteh'n, ja aufersteh'n wirst du!'",
            parts_spec=[
                [(["Eb3", "Bb3", "G4"], 2.0), (["Eb3", "Bb3", "G4"], 1.0), (["F3", "C4", "Ab4"], 1.0),
                 (["G3", "Eb4", "Bb4"], 2.0), (["Ab3", "Eb4", "C5"], 2.0), (["G3", "Eb4", "Bb4"], 4.0)],
            ],
            ring="inner", era="early", is_adagio=True,
        ),

        # =====================================================================
        # SYMPHONY NO. 3 — 5 motifs
        # =====================================================================
        make_motif(
            id="mahler-3-horns", exNumber="Sym. 3.I", name="Eight Horns of Pan",
            opera="Symphony No. 3", family="heroic", mood=0.72,
            defaultInstrument="brass", key="D minor", transpose=2, bpm=78, timeSignature=[4, 4],
            description="Stentorian unison horn anthem opening the monumental Third Symphony.",
            parts_spec=[
                [("A3", 0.5), ("D4", 1.5), ("E4", 0.5), ("F4", 1.5), ("E4", 0.5), ("D4", 0.5), ("C4", 1.0), ("Bb3", 2.0)],
                [("D2", 4.0), ("G2", 2.0), ("A2", 2.0)],
            ],
            ring="inner", era="early",
        ),
        make_motif(
            id="mahler-3-summer", exNumber="Sym. 3.I", name="Summer Marches In",
            opera="Symphony No. 3", family="heroic", mood=0.62,
            defaultInstrument="brass", key="F major", transpose=5, bpm=108, timeSignature=[4, 4],
            description="Striding, exuberant parade march bursting out of winter's slumber.",
            parts_spec=[
                [("C5", 0.5), ("F5", 0.5), ("A5", 1.0), ("G5", 0.5), ("F5", 0.5), ("D5", 1.0),
                 ("C5", 0.5), ("D5", 0.5), ("F5", 1.0), ("C5", 2.0)],
                [("F2", 1.0), ("C3", 1.0), ("F2", 1.0), ("C3", 1.0), ("Bb2", 1.0), ("C3", 1.0), ("F2", 2.0)],
            ],
            ring="outer", era="early",
        ),
        make_motif(
            id="mahler-3-posthorn", exNumber="Sym. 3.III", name="Distant Posthorn Solo",
            opera="Symphony No. 3", family="nature", mood=0.22,
            defaultInstrument="brass", key="F major", transpose=5, bpm=64, timeSignature=[2, 4],
            description="Wistful offstage posthorn floating serenely over shimmering muted strings.",
            parts_spec=[
                [("C5", 1.0), ("A4", 0.5), ("F4", 0.5), ("G4", 1.0), ("A4", 1.0),
                 ("C5", 1.0), ("D5", 0.5), ("C5", 0.5), ("A4", 2.0)],
                [(["F3", "A3", "C4"], 4.0), (["F3", "Bb3", "D4"], 2.0), (["F3", "A3", "C4"], 2.0)],
            ],
            ring="inner", era="early", is_adagio=True,
        ),
        make_motif(
            id="mahler-3-mensch", exNumber="Sym. 3.IV", name="O Mensch! Midnight Bell",
            opera="Symphony No. 3", family="farewell", mood=0.22,
            defaultInstrument="harp", key="D major", transpose=2, bpm=50, timeSignature=[4, 4],
            description="Hypnotic oscillating pendulum beneath Nietzsche's Midnight Song.",
            parts_spec=[
                [("A3", 2.0), ("B3", 2.0), ("A3", 2.0), ("B3", 2.0)],
                [("D2", 4.0), ("A2", 4.0)],
            ],
            ring="inner", era="early", is_adagio=True,
        ),
        make_motif(
            id="mahler-3-love", exNumber="Sym. 3.VI", name="What Love Tells Me (Finale Adagio)",
            opera="Symphony No. 3", family="transcendence", mood=0.16,
            defaultInstrument="strings", key="D major", transpose=2, bpm=48, timeSignature=[4, 4],
            description="Deep, hymn-like string choir unfolding in oceanic serenity.",
            parts_spec=[
                [(["D3", "A3", "F#4"], 2.0), (["E3", "A3", "G4"], 1.0), (["F#3", "A3", "A4"], 1.0),
                 (["G3", "D4", "B4"], 2.0), (["F#3", "D4", "A4"], 2.0)],
            ],
            ring="inner", era="early", is_adagio=True,
        ),

        # =====================================================================
        # SYMPHONY NO. 4 — 5 motifs
        # =====================================================================
        make_motif(
            id="mahler-4-bells", exNumber="Sym. 4.I", name="Sleigh Bells & Flutes",
            opera="Symphony No. 4", family="nature", mood=0.28,
            defaultInstrument="woodwinds", key="G major", transpose=7, bpm=102, timeSignature=[4, 4],
            description="Quirky, bright flute-and-bell motto opening the childlike Fourth Symphony.",
            parts_spec=[
                [("B5", 0.5), ("B5", 0.5), ("B5", 0.5), ("B5", 0.5), ("D5", 0.5), ("G5", 0.5), ("B5", 1.0),
                 ("A5", 0.5), ("G5", 0.5), ("F#5", 0.5), ("E5", 0.5), ("D5", 2.0)],
                [(["G3", "B3"], 2.0), (["G3", "D4"], 2.0), (["D3", "A3"], 4.0)],
            ],
            ring="inner", era="early",
        ),
        make_motif(
            id="mahler-4-pastoral", exNumber="Sym. 4.I", name="Bedächtig (Pastoral First Theme)",
            opera="Symphony No. 4", family="nature", mood=0.24,
            defaultInstrument="strings", key="G major", transpose=7, bpm=94, timeSignature=[4, 4],
            description="Sunny, Haydn-inflected violin melody skipping down from the opening bells.",
            parts_spec=[
                [("D5", 0.5), ("B4", 0.5), ("G4", 1.0), ("A4", 0.5), ("B4", 0.5), ("C5", 1.0),
                 ("B4", 0.5), ("A4", 0.5), ("G4", 1.0), ("D4", 2.0)],
                [("G3", 2.0), ("C3", 2.0), ("D3", 2.0), ("G2", 2.0)],
            ],
            ring="outer", era="early",
        ),
        make_motif(
            id="mahler-4-hein", exNumber="Sym. 4.II", name="Freund Hein (Scordatura Fiddle)",
            opera="Symphony No. 4", family="fate", mood=0.66,
            defaultInstrument="strings", key="C minor", transpose=0, bpm=92, timeSignature=[3, 8],
            description="Macabre, high-tuned solo violin dance of Death as a friendly fiddler.",
            parts_spec=[
                [("A4", 0.5), ("Eb5", 0.5), ("D5", 0.5), ("C5", 0.5), ("B4", 0.5), ("G4", 0.5),
                 ("Ab4", 0.5), ("F4", 0.5), ("G4", 1.0)],
                [("C3", 1.5), ("G2", 1.5), ("C3", 1.5)],
            ],
            ring="outer", era="early",
        ),
        make_motif(
            id="mahler-4-ruhevoll", exNumber="Sym. 4.III", name="Ruhevoll (Gates of Heaven)",
            opera="Symphony No. 4", family="transcendence", mood=0.14,
            defaultInstrument="strings", key="G major", transpose=7, bpm=52, timeSignature=[4, 4],
            description="Calm, timeless double-variation melody over slow pizzicato bass.",
            parts_spec=[
                [("D4", 2.0), ("E4", 1.0), ("F#4", 1.0), ("G4", 2.0), ("B4", 2.0),
                 ("A4", 2.0), ("G4", 1.0), ("F#4", 1.0), ("E4", 2.0), ("D4", 2.0)],
                [("G2", 2.0), ("D3", 2.0), ("E2", 2.0), ("B2", 2.0), ("C3", 2.0), ("G2", 2.0), ("D2", 4.0)],
            ],
            ring="outer", era="early", is_adagio=True,
        ),
        make_motif(
            id="mahler-4-heaven", exNumber="Sym. 4.IV", name="Das himmlische Leben",
            opera="Symphony No. 4", family="transcendence", mood=0.20,
            defaultInstrument="harp", key="E major", transpose=4, bpm=76, timeSignature=[4, 4],
            description="Child's-eye vision of paradise closing in tranquil E-major harp and strings.",
            parts_spec=[
                [("B4", 1.0), ("E5", 1.0), ("G#5", 1.0), ("F#5", 1.0),
                 ("E5", 1.0), ("C#5", 1.0), ("B4", 2.0)],
                [(["E3", "B3"], 4.0), (["A2", "E3"], 2.0), (["E2", "B2"], 2.0)],
            ],
            ring="outer", era="early", is_adagio=True,
        ),

        # =====================================================================
        # SYMPHONY NO. 5 — 6 motifs
        # =====================================================================
        make_motif(
            id="mahler-5-fanfare", exNumber="Sym. 5.I", name="Trauermarsch Trumpet Call",
            opera="Symphony No. 5", family="heroic", mood=0.84,
            defaultInstrument="brass", key="C# minor", transpose=1, bpm=68, timeSignature=[2, 2],
            description="The iconic triplet solo trumpet fanfare echoing Beethoven's Fifth.",
            parts_spec=[
                [("G#4", 0.33), ("G#4", 0.33), ("G#4", 0.34), ("G#4", 2.0),
                 ("G#4", 0.33), ("G#4", 0.33), ("G#4", 0.34), ("C#5", 1.5), ("G#4", 0.5), ("E4", 2.0)],
                [(None, 3.0), (["C#2", "G#2", "C#3"], 4.0)],
            ],
            ring="inner", era="middle",
        ),
        make_motif(
            id="mahler-5-lament", exNumber="Sym. 5.I", name="Funeral March Lament",
            opera="Symphony No. 5", family="fate", mood=0.72,
            defaultInstrument="strings", key="C# minor", transpose=1, bpm=62, timeSignature=[2, 2],
            description="Heavy, measured string procession following the solo trumpet call.",
            parts_spec=[
                [("E4", 1.5), ("D#4", 0.5), ("C#4", 1.0), ("G#4", 1.0),
                 ("A4", 1.5), ("G#4", 0.5), ("F#4", 1.0), ("E4", 1.0)],
                [("C#2", 2.0), ("G#2", 2.0), ("F#2", 2.0), ("C#2", 2.0)],
            ],
            ring="outer", era="middle",
        ),
        make_motif(
            id="mahler-5-storm", exNumber="Sym. 5.II", name="Stürmisch bewegt (Tempest)",
            opera="Symphony No. 5", family="fate", mood=0.90,
            defaultInstrument="strings", key="A minor", transpose=9, bpm=118, timeSignature=[2, 2],
            description="Tormented low-string outburst tearing open the second movement.",
            parts_spec=[
                [("A3", 0.5), ("C4", 0.5), ("E4", 0.5), ("F4", 0.5), ("E4", 0.5), ("D4", 0.5), ("C4", 0.5), ("B3", 0.5),
                 ("A3", 2.0), ("E3", 2.0)],
                [(["A2", "E3"], 4.0), (["F2", "C3"], 2.0), (["E2", "B2"], 2.0)],
            ],
            ring="outer", era="middle",
        ),
        make_motif(
            id="mahler-5-scherzo", exNumber="Sym. 5.III", name="Scherzo: Corno Obligato",
            opera="Symphony No. 5", family="heroic", mood=0.52,
            defaultInstrument="brass", key="D major", transpose=2, bpm=114, timeSignature=[3, 4],
            description="Joyful, swaggering solo horn waltz-call at the center of Symphony No. 5.",
            parts_spec=[
                [("A4", 1.0), ("D5", 1.5), ("F#5", 0.5), ("E5", 1.0), ("D5", 1.0), ("B4", 1.0),
                 ("A4", 2.0), ("F#4", 1.0)],
                [("D3", 3.0), ("G2", 3.0), ("A2", 3.0)],
            ],
            ring="inner", era="middle",
        ),
        make_motif(
            id="mahler-5-adagietto", exNumber="Sym. 5.IV", name="Adagietto (Love Letter)",
            opera="Symphony No. 5", family="transcendence", mood=0.14,
            defaultInstrument="strings", key="F major", transpose=5, bpm=52, timeSignature=[4, 4],
            description="Yearning rising appoggiatura for strings and harp—Mahler's song to Alma.",
            parts_spec=[
                [(None, 1.0), ("G4", 1.0), ("A4", 2.5), ("G4", 0.5), ("F4", 1.0), ("E4", 2.0),
                 ("A4", 1.0), ("C5", 2.0), ("Bb4", 1.0), ("A4", 2.0), ("G4", 2.0)],
                [("F3", 0.5), ("C4", 0.5), ("A3", 1.0), ("F3", 2.0), ("C3", 2.0), ("G3", 2.0),
                 ("F3", 2.0), ("D3", 2.0), ("G3", 2.0), ("C3", 2.0)],
            ],
            ring="inner", era="middle", is_adagio=True,
        ),
        make_motif(
            id="mahler-5-rondo", exNumber="Sym. 5.V", name="Rondo-Finale Horn Motto",
            opera="Symphony No. 5", family="heroic", mood=0.58,
            defaultInstrument="brass", key="D major", transpose=2, bpm=116, timeSignature=[2, 2],
            description="Buoyant, affirmative horn call launching the contrapuntal Finale.",
            parts_spec=[
                [("A4", 0.5), ("F#4", 0.5), ("D4", 1.0), ("A4", 0.5), ("B4", 0.5), ("A4", 1.0),
                 ("G4", 0.5), ("F#4", 0.5), ("E4", 1.0), ("D4", 2.0)],
                [("D3", 2.0), ("A2", 2.0), ("G2", 2.0), ("D3", 2.0)],
            ],
            ring="inner", era="middle",
        ),

        # =====================================================================
        # SYMPHONY NO. 6 ("TRAGIC") — 5 motifs
        # =====================================================================
        make_motif(
            id="mahler-6-march", exNumber="Sym. 6.I", name="Tragic March (Allegro energico)",
            opera="Symphony No. 6", family="fate", mood=0.88,
            defaultInstrument="strings", key="A minor", transpose=9, bpm=112, timeSignature=[4, 4],
            description="Relentless, hammering A-minor march launching the Tragic Symphony.",
            parts_spec=[
                [("A3", 1.0), ("B3", 0.5), ("C4", 0.5), ("E4", 1.0), ("D4", 1.0),
                 ("C4", 0.5), ("B3", 0.5), ("A3", 1.0), ("E3", 2.0)],
                [("A2", 1.0), ("A2", 1.0), ("A2", 1.0), ("A2", 1.0), ("F2", 1.0), ("E2", 1.0), ("A2", 2.0)],
            ],
            ring="outer", era="middle",
        ),
        make_motif(
            id="mahler-6-fate", exNumber="Sym. 6.I", name="Fate Chord (Major → Minor)",
            opera="Symphony No. 6", family="fate", mood=0.92,
            defaultInstrument="brass", key="A minor", transpose=9, bpm=76, timeSignature=[4, 4],
            description="The tragic emblem of Symphony No. 6: bright A major darkening inexorably into A minor.",
            parts_spec=[
                [(["A3", "E4", "A4", "C#5"], 2.0), (["A3", "E4", "A4", "C5"], 2.0),
                 (["A3", "E4", "A4", "C5"], 1.5), (["G3", "D4", "B4"], 0.5), (["A3", "E4", "A4", "C5"], 2.0)],
                [("A2", 4.0), ("E2", 2.0), ("A2", 2.0)],
            ],
            ring="inner", era="middle",
        ),
        make_motif(
            id="mahler-6-alma", exNumber="Sym. 6.I", name="Alma Theme",
            opera="Symphony No. 6", family="transcendence", mood=0.45,
            defaultInstrument="strings", key="F major", transpose=5, bpm=96, timeSignature=[4, 4],
            description="Sweeping, incandescent string melody surging upward in sixths.",
            parts_spec=[
                [("C5", 1.0), ("A5", 2.0), ("G5", 0.5), ("F5", 0.5), ("E5", 1.0), ("D5", 1.0), ("C5", 2.0)],
                [(["F3", "C4"], 2.0), (["Bb2", "F3"], 2.0), (["C3", "G3"], 2.0), (["F2", "C3"], 2.0)],
            ],
            ring="inner", era="middle",
        ),
        make_motif(
            id="mahler-6-cowbells", exNumber="Sym. 6.I", name="Alpine Cowbell Stillness",
            opera="Symphony No. 6", family="nature", mood=0.16,
            defaultInstrument="harp", key="Eb major", transpose=3, bpm=56, timeSignature=[4, 4],
            description="High-altitude pastoral vision suspended far above the valley.",
            parts_spec=[
                [(["Eb4", "G4", "Bb4"], 2.0), (["F4", "Ab4", "C5"], 2.0),
                 (["G4", "Bb4", "Eb5"], 2.0), (["Eb4", "G4", "Bb4"], 2.0)],
                [("Eb3", 4.0), ("Bb2", 4.0)],
            ],
            ring="outer", era="middle", is_adagio=True,
        ),
        make_motif(
            id="mahler-6-andante", exNumber="Sym. 6.III", name="Andante Moderato (Solace)",
            opera="Symphony No. 6", family="transcendence", mood=0.20,
            defaultInstrument="strings", key="Eb major", transpose=3, bpm=58, timeSignature=[4, 4],
            description="Tender, bittersweet E♭-major oasis of calm amidst tragedy.",
            parts_spec=[
                [("G4", 1.0), ("Bb4", 1.5), ("Ab4", 0.5), ("G4", 1.0), ("F4", 1.0),
                 ("Eb4", 1.0), ("C5", 1.5), ("Bb4", 0.5), ("G4", 2.0)],
                [(["Eb3", "Bb3"], 4.0), (["Ab2", "Eb3"], 2.0), (["Eb3", "Bb3"], 2.0)],
            ],
            ring="outer", era="middle", is_adagio=True,
        ),

        # =====================================================================
        # SYMPHONY NO. 7 ("SONG OF THE NIGHT") — 5 motifs
        # =====================================================================
        make_motif(
            id="mahler-7-tenorhorn", exNumber="Sym. 7.I", name="Tenor Horn Nocturnal Call",
            opera="Symphony No. 7", family="fate", mood=0.70,
            defaultInstrument="brass", key="B minor", transpose=11, bpm=64, timeSignature=[4, 4],
            description="Dark, craggy tenor-horn melody rowing across the midnight water.",
            parts_spec=[
                [("F#3", 0.75), ("B3", 0.25), ("D4", 1.5), ("C#4", 0.5), ("B3", 1.0), ("A#3", 1.0), ("B3", 2.0)],
                [(["B1", "F#2"], 4.0), (["E2", "B2"], 2.0), (["F#2", "C#3"], 2.0)],
            ],
            ring="outer", era="middle",
        ),
        make_motif(
            id="mahler-7-nachtmusik1", exNumber="Sym. 7.II", name="Nachtmusik I: Horn Echo",
            opera="Symphony No. 7", family="nature", mood=0.34,
            defaultInstrument="brass", key="C minor", transpose=0, bpm=78, timeSignature=[4, 4],
            description="Answering nocturnal horn calls drifting between major and minor across a moonlit valley.",
            parts_spec=[
                [("G4", 1.0), ("C5", 1.5), ("Eb5", 0.5), ("D5", 1.0), ("C5", 2.0), ("G4", 2.0)],
                [("C3", 4.0), ("G2", 4.0)],
            ],
            ring="inner", era="middle",
        ),
        make_motif(
            id="mahler-7-scherzo", exNumber="Sym. 7.III", name="Schattenhaft (Shadowy Waltz)",
            opera="Symphony No. 7", family="fate", mood=0.64,
            defaultInstrument="strings", key="D minor", transpose=2, bpm=116, timeSignature=[3, 4],
            description="Ghostly, flickering waltz in the shadows.",
            parts_spec=[
                [("D4", 1.0), ("F4", 1.0), ("A4", 1.0), ("Bb4", 1.0), ("A4", 1.0), ("G#4", 1.0),
                 ("A4", 2.0), ("D4", 1.0)],
                [("D2", 3.0), ("A2", 3.0), ("D2", 3.0)],
            ],
            ring="outer", era="middle",
        ),
        make_motif(
            id="mahler-7-nachtmusik2", exNumber="Sym. 7.IV", name="Nachtmusik II (Serenade)",
            opera="Symphony No. 7", family="nature", mood=0.22,
            defaultInstrument="harp", key="F major", transpose=5, bpm=72, timeSignature=[2, 4],
            description="Intimate twilight serenade with mandolin, guitar, and solo violin.",
            parts_spec=[
                [("C5", 0.5), ("A4", 0.5), ("F4", 0.5), ("G4", 0.5),
                 ("A4", 0.5), ("Bb4", 0.5), ("A4", 1.0)],
                [("F3", 0.5), ("C4", 0.5), ("F3", 0.5), ("C4", 0.5), ("G3", 0.5), ("C4", 0.5), ("F3", 1.0)],
            ],
            ring="outer", era="middle", is_adagio=True,
        ),
        make_motif(
            id="mahler-7-rondo", exNumber="Sym. 7.V", name="Daybreak Rondo-Finale",
            opera="Symphony No. 7", family="heroic", mood=0.76,
            defaultInstrument="brass", key="C major", transpose=0, bpm=122, timeSignature=[4, 4],
            description="Blazing C-major Meistersinger-like fanfare bursting into daylight.",
            parts_spec=[
                [(["C4", "G4", "C5"], 1.0), ("D5", 0.5), ("E5", 0.5), ("G5", 2.0),
                 ("F5", 0.5), ("E5", 0.5), ("D5", 1.0), ("C5", 2.0)],
                [("C2", 2.0), ("G2", 2.0), ("F2", 2.0), ("C2", 2.0)],
            ],
            ring="outer", era="middle",
        ),

        # =====================================================================
        # SYMPHONY NO. 8 ("SYMPHONY OF A THOUSAND") — 4 motifs
        # =====================================================================
        make_motif(
            id="mahler-8-veni", exNumber="Sym. 8.I", name="Veni, Creator Spiritus",
            opera="Symphony No. 8", family="heroic", mood=0.66,
            defaultInstrument="brass", key="Eb major", transpose=3, bpm=92, timeSignature=[4, 4],
            description="Blazing organ-and-brass invocation opening the Symphony of a Thousand.",
            parts_spec=[
                [(["Eb3", "Bb3", "Eb4", "Bb4"], 1.5), (["Eb3", "Bb3", "Eb4", "G4"], 0.5), (["Ab3", "Eb4", "C5"], 2.0),
                 (["Bb3", "F4", "Bb4"], 1.5), (["G3", "Eb4", "G4"], 0.5), (["Eb3", "Bb3", "Eb4"], 2.0)],
            ],
            ring="inner", era="late",
        ),
        make_motif(
            id="mahler-8-accende", exNumber="Sym. 8.I", name="Accende Lumen Sensibus",
            opera="Symphony No. 8", family="heroic", mood=0.78,
            defaultInstrument="brass", key="E major", transpose=4, bpm=104, timeSignature=[4, 4],
            description="Radiant, ecstatic blaze of light ('Kindle a light in our senses!').",
            parts_spec=[
                [(["E4", "B4", "E5"], 1.0), (["F#4", "B4", "D#5"], 1.0), (["G#4", "B4", "E5"], 2.0),
                 (["A4", "C#5", "F#5"], 2.0), (["G#4", "B4", "E5"], 2.0)],
                [("E2", 4.0), ("A2", 2.0), ("E2", 2.0)],
            ],
            ring="outer", era="late",
        ),
        make_motif(
            id="mahler-8-faust", exNumber="Sym. 8.II", name="Mountain Gorges (Faust Opening)",
            opera="Symphony No. 8", family="nature", mood=0.22,
            defaultInstrument="woodwinds", key="Eb minor", transpose=3, bpm=56, timeSignature=[4, 4],
            description="Hushed, mysterious forest-cavern opening to Part II (Goethe's Faust).",
            parts_spec=[
                [("Bb4", 2.0), ("Gb4", 1.0), ("F4", 1.0), ("Eb4", 2.0), ("Db4", 2.0)],
                [(["Eb2", "Bb2"], 4.0), (["Cb2", "Gb2"], 4.0)],
            ],
            ring="outer", era="late", is_adagio=True,
        ),
        make_motif(
            id="mahler-8-mysticus", exNumber="Sym. 8.II", name="Chorus Mysticus (Alles Vergängliche)",
            opera="Symphony No. 8", family="transcendence", mood=0.30,
            defaultInstrument="brass", key="Eb major", transpose=3, bpm=54, timeSignature=[4, 4],
            description="Whispered, cosmic E♭-major chorale rising to the Eternal Feminine.",
            parts_spec=[
                [(["Eb3", "G3", "Bb3", "Eb4"], 2.0), (["Ab3", "C4", "Eb4", "Ab4"], 2.0),
                 (["Bb3", "D4", "F4", "Bb4"], 2.0), (["Eb3", "G3", "Bb3", "Eb4"], 2.0)],
            ],
            ring="outer", era="late", is_adagio=True,
        ),

        # =====================================================================
        # DAS LIED VON DER ERDE — 6 motifs
        # =====================================================================
        make_motif(
            id="mahler-lied-trinklied", exNumber="Lied I", name="Trinklied Horn Call",
            opera="Das Lied von der Erde", family="heroic", mood=0.80,
            defaultInstrument="brass", key="A minor", transpose=9, bpm=110, timeSignature=[3, 4],
            description="Defiant, blazing horn call ('Dark is life, dark is death!').",
            parts_spec=[
                [("A4", 1.0), ("C5", 1.0), ("E5", 1.0), ("G5", 1.5), ("F5", 0.5), ("E5", 1.0),
                 ("D5", 1.0), ("C5", 1.0), ("A4", 1.0)],
                [("A2", 3.0), ("E2", 3.0), ("A2", 3.0)],
            ],
            ring="outer", era="late",
        ),
        make_motif(
            id="mahler-lied-herbst", exNumber="Lied II", name="Der Einsame im Herbst",
            opera="Das Lied von der Erde", family="farewell", mood=0.28,
            defaultInstrument="woodwinds", key="D minor", transpose=2, bpm=60, timeSignature=[3, 4],
            description="Autumn mists drifting in a pale, lonely solo oboe over muted strings.",
            parts_spec=[
                [("A4", 1.5), ("G4", 0.5), ("F4", 1.0), ("E4", 1.5), ("D4", 0.5), ("F4", 1.0),
                 ("E4", 2.0), ("D4", 1.0)],
                [("D3", 3.0), ("A2", 3.0), ("D3", 3.0)],
            ],
            ring="outer", era="late", is_adagio=True,
        ),
        make_motif(
            id="mahler-lied-jugend", exNumber="Lied III", name="Von der Jugend (Porcelain Pavilion)",
            opera="Das Lied von der Erde", family="nature", mood=0.26,
            defaultInstrument="woodwinds", key="Bb major", transpose=10, bpm=98, timeSignature=[2, 4],
            description="Delicate pentatonic watercolors dancing over a jade bridge.",
            parts_spec=[
                [("F5", 0.5), ("G5", 0.5), ("Bb5", 0.5), ("G5", 0.5),
                 ("F5", 0.5), ("D5", 0.5), ("C5", 1.0)],
                [("Bb3", 1.0), ("F3", 1.0), ("G3", 1.0), ("F3", 1.0)],
            ],
            ring="outer", era="late",
        ),
        make_motif(
            id="mahler-lied-schonheit", exNumber="Lied IV", name="Von der Schönheit (Lotus Flowers)",
            opera="Das Lied von der Erde", family="nature", mood=0.32,
            defaultInstrument="harp", key="G major", transpose=7, bpm=84, timeSignature=[4, 4],
            description="Sun-dappled riverbank harp and winds gathering lotus blossoms.",
            parts_spec=[
                [("D5", 1.0), ("E5", 0.5), ("G5", 0.5), ("A5", 1.0), ("G5", 1.0),
                 ("E5", 1.0), ("D5", 1.0), ("B4", 2.0)],
                [(["G3", "D4"], 4.0), (["C3", "G3"], 2.0), (["G3", "D4"], 2.0)],
            ],
            ring="outer", era="late",
        ),
        make_motif(
            id="mahler-lied-abschied", exNumber="Lied VI", name="Der Abschied (Pentatonic Sigh)",
            opera="Das Lied von der Erde", family="farewell", mood=0.20,
            defaultInstrument="woodwinds", key="C minor", transpose=0, bpm=52, timeSignature=[4, 4],
            description="Luminous pentatonic farewell hovering over a deep tolling C-minor tam-tam.",
            parts_spec=[
                [("E5", 1.5), ("D5", 0.5), ("C5", 2.0), ("A4", 1.5), ("G4", 0.5), ("E4", 2.0)],
                [(["C2", "G2"], 4.0), (["C2", "A2"], 4.0)],
            ],
            ring="inner", era="late", is_adagio=True,
        ),
        make_motif(
            id="mahler-lied-ewig", exNumber="Lied VI", name="Ewig... Ewig... (Eternity)",
            opera="Das Lied von der Erde", family="farewell", mood=0.12,
            defaultInstrument="harp", key="C major", transpose=0, bpm=48, timeSignature=[4, 4],
            description="The famous added-sixth C-major chord dissolving forever into the horizon.",
            parts_spec=[
                [("E4", 2.0), ("D4", 2.0), ("E4", 2.0), ("D4", 2.0)],
                [(["C3", "G3", "A3", "E4"], 8.0)],
            ],
            ring="inner", era="late", is_adagio=True,
        ),

        # =====================================================================
        # SYMPHONY NO. 9 & SYMPHONY NO. 10 (ADAGIO) — 6 motifs
        # =====================================================================
        make_motif(
            id="mahler-9-heartbeat", exNumber="Sym. 9.I", name="Ninth Symphony Heartbeat & Sigh",
            opera="Symphony No. 9", family="farewell", mood=0.38,
            defaultInstrument="strings", key="D major", transpose=2, bpm=56, timeSignature=[4, 4],
            description="The halting rhythmic heartbeat beneath the bittersweet falling F♯–E sigh.",
            parts_spec=[
                [(None, 1.0), ("F#4", 2.5), ("E4", 1.5), ("F#4", 1.0), ("D4", 2.0)],
                [("A2", 0.5), ("A2", 1.5), ("A2", 0.5), ("A2", 1.5), ("D2", 0.5), ("D2", 1.5), ("A2", 2.0)],
            ],
            ring="inner", era="late", is_adagio=True,
        ),
        make_motif(
            id="mahler-9-landler", exNumber="Sym. 9.II", name="Ninth Symphony Clumsy Ländler",
            opera="Symphony No. 9", family="nature", mood=0.50,
            defaultInstrument="woodwinds", key="C major", transpose=0, bpm=98, timeSignature=[3, 4],
            description="Rustic, slightly stumbling alpine dance looking back at earthly joy.",
            parts_spec=[
                [("G4", 1.0), ("C5", 1.0), ("E5", 1.0), ("D5", 1.0), ("C5", 1.0), ("A4", 1.0),
                 ("G4", 2.0), ("E4", 1.0)],
                [("C3", 1.0), ("G3", 2.0), ("F2", 1.0), ("C3", 2.0), ("G2", 3.0)],
            ],
            ring="outer", era="late",
        ),
        make_motif(
            id="mahler-9-burleske", exNumber="Sym. 9.III", name="Rondo-Burleske (Defiant Fugato)",
            opera="Symphony No. 9", family="fate", mood=0.88,
            defaultInstrument="brass", key="A minor", transpose=9, bpm=126, timeSignature=[2, 2],
            description="Fierce, biting contrapuntal defiance snarling in the trumpets and strings.",
            parts_spec=[
                [("A4", 0.5), ("G#4", 0.5), ("A4", 0.5), ("C5", 0.5), ("B4", 0.5), ("A4", 0.5), ("E4", 1.0),
                 ("F4", 0.5), ("E4", 0.5), ("D4", 1.0), ("A4", 2.0)],
                [("A2", 2.0), ("E2", 2.0), ("F2", 2.0), ("E2", 2.0)],
            ],
            ring="outer", era="late",
        ),
        make_motif(
            id="mahler-9-adagio", exNumber="Sym. 9.IV", name="Final Adagio (Dissolving Light)",
            opera="Symphony No. 9", family="transcendence", mood=0.18,
            defaultInstrument="strings", key="Db major", transpose=1, bpm=48, timeSignature=[4, 4],
            description="Hymn-like D♭-major turn rising through strings at the close of Mahler's last completed symphony.",
            parts_spec=[
                [("F4", 1.0), ("Eb4", 0.5), ("Db4", 0.5), ("F4", 1.0), ("Ab4", 1.0), ("Bb4", 2.0), ("Ab4", 2.0)],
                [(["Db3", "Ab3"], 4.0), (["Gb2", "Db3"], 2.0), (["Ab2", "Eb3"], 2.0)],
            ],
            ring="inner", era="late", is_adagio=True,
        ),
        make_motif(
            id="mahler-10-viola", exNumber="Sym. 10.I", name="Tenth Symphony Viola Soliloquy",
            opera="Symphony No. 10", family="farewell", mood=0.30,
            defaultInstrument="strings", key="F# major", transpose=6, bpm=52, timeSignature=[4, 4],
            description="Unaccompanied searching viola line opening the unfinished Tenth Symphony.",
            parts_spec=[
                [("C#4", 1.5), ("D4", 0.5), ("F#4", 1.0), ("E4", 1.0),
                 ("D#4", 1.0), ("C#4", 1.0), ("A#3", 2.0)],
            ],
            ring="outer", era="late", is_adagio=True,
        ),
        make_motif(
            id="mahler-10-adagio", exNumber="Sym. 10.I", name="Tenth Adagio: Nine-Note Outcry & Peace",
            opera="Symphony No. 10", family="farewell", mood=0.42,
            defaultInstrument="strings", key="F# major", transpose=6, bpm=50, timeSignature=[4, 4],
            description="Mahler's luminous F♯-major chorale emerging out of modern expressionist tension.",
            parts_spec=[
                [(["F#3", "C#4", "A#4"], 2.0), (["G#3", "D#4", "B4"], 2.0),
                 (["A#3", "E#4", "C#5"], 2.0), (["F#3", "C#4", "A#4"], 2.0)],
            ],
            ring="outer", era="late", is_adagio=True,
        ),

        # =====================================================================
        # ORCHESTRAL LIEDER (WAYFARER, KINDERTOTENLIEDER, RÜCKERT) — 6 motifs
        # =====================================================================
        make_motif(
            id="mahler-wayfarer-field", exNumber="Wayf. II", name="Ging heut' morgen übers Feld",
            opera="Lieder eines fahrenden Gesellen", family="nature", mood=0.26,
            defaultInstrument="strings", key="D major", transpose=2, bpm=96, timeSignature=[4, 4],
            description="Dew-sparkling morning walk across the fields (later woven into Symphony No. 1).",
            parts_spec=[
                [("A4", 0.5), ("D5", 0.5), ("F#5", 1.0), ("E5", 0.5), ("D5", 0.5), ("B4", 1.0),
                 ("A4", 0.5), ("B4", 0.5), ("A4", 1.0), ("F#4", 2.0)],
                [("D3", 2.0), ("G2", 2.0), ("A2", 2.0), ("D3", 2.0)],
            ],
            ring="inner", era="lieder",
        ),
        make_motif(
            id="mahler-wayfarer-linden", exNumber="Wayf. IV", name="Die zwei blauen Augen (Linden Tree)",
            opera="Lieder eines fahrenden Gesellen", family="farewell", mood=0.24,
            defaultInstrument="woodwinds", key="F major", transpose=5, bpm=60, timeSignature=[4, 4],
            description="Gentle F-major lullaby beneath the falling blossoms of the linden tree.",
            parts_spec=[
                [("C5", 1.0), ("A4", 1.0), ("F4", 1.0), ("G4", 1.0),
                 ("A4", 1.5), ("G4", 0.5), ("F4", 2.0)],
                [(["F3", "C4"], 4.0), (["Bb2", "F3"], 2.0), (["F2", "C3"], 2.0)],
            ],
            ring="outer", era="lieder", is_adagio=True,
        ),
        make_motif(
            id="mahler-kinder-sonn", exNumber="Kinder. I", name="Nun will die Sonn' so hell aufgeh'n",
            opera="Kindertotenlieder", family="farewell", mood=0.34,
            defaultInstrument="woodwinds", key="D minor", transpose=2, bpm=56, timeSignature=[3, 4],
            description="Stark, chamber-like oboe and horn counterpoint at dawn.",
            parts_spec=[
                [("A4", 1.0), ("Bb4", 1.0), ("A4", 1.0), ("G4", 1.0), ("F4", 1.0), ("E4", 1.0),
                 ("F4", 2.0), ("D4", 1.0)],
                [("D3", 3.0), ("A2", 3.0), ("D3", 3.0)],
            ],
            ring="outer", era="lieder", is_adagio=True,
        ),
        make_motif(
            id="mahler-kinder-oft", exNumber="Kinder. IV", name="Oft denk' ich, sie sind nur ausgegangen",
            opera="Kindertotenlieder", family="farewell", mood=0.22,
            defaultInstrument="strings", key="Eb major", transpose=3, bpm=64, timeSignature=[4, 4],
            description="Bittersweet consolation: 'I often think they have only stepped out for a walk.'",
            parts_spec=[
                [("Bb4", 1.0), ("G4", 1.0), ("Eb4", 1.0), ("F4", 1.0),
                 ("G4", 1.5), ("Ab4", 0.5), ("G4", 2.0)],
                [(["Eb3", "Bb3"], 4.0), (["Ab2", "Eb3"], 2.0), (["Eb3", "Bb3"], 2.0)],
            ],
            ring="outer", era="lieder", is_adagio=True,
        ),
        make_motif(
            id="mahler-ruckert-duft", exNumber="Rückert I", name="Ich atmet' einen linden Duft",
            opera="Rückert-Lieder", family="nature", mood=0.16,
            defaultInstrument="harp", key="D major", transpose=2, bpm=62, timeSignature=[4, 4],
            description="Weightless celesta, harp, and woodwind fragrance of a lime-tree sprig.",
            parts_spec=[
                [("F#5", 1.0), ("E5", 0.5), ("D5", 0.5), ("B4", 1.0), ("A4", 1.0),
                 ("D5", 1.5), ("E5", 0.5), ("F#5", 2.0)],
                [(["D3", "A3", "F#4"], 4.0), (["G3", "B3", "D4"], 2.0), (["D3", "A3", "F#4"], 2.0)],
            ],
            ring="outer", era="lieder", is_adagio=True,
        ),
        make_motif(
            id="mahler-ruckert-welt", exNumber="Rückert III", name="Ich bin der Welt abhanden gekommen",
            opera="Rückert-Lieder", family="transcendence", mood=0.12,
            defaultInstrument="woodwinds", key="F major", transpose=5, bpm=48, timeSignature=[4, 4],
            description="Mahler's most intimate farewell: 'I am lost to the world—I live alone in my heaven, in my love, in my song.'",
            parts_spec=[
                [("C5", 1.5), ("D5", 0.5), ("C5", 1.0), ("A4", 1.0),
                 ("Bb4", 1.5), ("A4", 0.5), ("G4", 2.0),
                 ("A4", 2.0), ("G4", 1.0), ("F4", 1.0)],
                [(["F3", "C4"], 4.0), (["Bb2", "F3", "D4"], 4.0), (["F2", "C3", "A3"], 4.0)],
            ],
            ring="inner", era="lieder", is_adagio=True,
        ),
    ]


def build_transitions(motives):
    by_id = {m["id"]: m for m in motives}
    full = {m["id"]: {} for m in motives}
    cooc = {m["id"]: {} for m in motives}

    curated_arcs = [
        # Sym. 1 arc
        ("mahler-1-naturlaut", "mahler-1-fanfare", 5.0),
        ("mahler-1-fanfare", "mahler-wayfarer-field", 4.5),
        ("mahler-wayfarer-field", "mahler-1-landler", 4.2),
        ("mahler-1-funeral", "mahler-1-klezmer", 4.6),
        ("mahler-1-klezmer", "mahler-1-triumph", 4.5),
        # Sym. 2 arc
        ("mahler-2-totenfeier", "mahler-2-landler", 4.2),
        ("mahler-2-fish", "mahler-2-urlicht", 4.6),
        ("mahler-2-urlicht", "mahler-2-judgment", 4.6),
        ("mahler-2-judgment", "mahler-2-resurrection", 5.0),
        # Sym. 3 & 4 arcs
        ("mahler-3-horns", "mahler-3-summer", 4.6),
        ("mahler-3-posthorn", "mahler-3-mensch", 4.5),
        ("mahler-3-mensch", "mahler-3-love", 5.0),
        ("mahler-4-bells", "mahler-4-pastoral", 4.8),
        ("mahler-4-ruhevoll", "mahler-4-heaven", 5.0),
        # Sym. 5, 6, 7 arcs
        ("mahler-5-fanfare", "mahler-5-lament", 4.8),
        ("mahler-5-lament", "mahler-5-storm", 4.4),
        ("mahler-5-adagietto", "mahler-5-rondo", 4.5),
        ("mahler-5-adagietto", "mahler-ruckert-welt", 4.8),
        ("mahler-6-march", "mahler-6-fate", 5.0),
        ("mahler-6-fate", "mahler-6-alma", 4.8),
        ("mahler-6-cowbells", "mahler-6-andante", 4.6),
        ("mahler-7-tenorhorn", "mahler-7-nachtmusik1", 4.6),
        ("mahler-7-nachtmusik1", "mahler-7-nachtmusik2", 4.4),
        ("mahler-7-nachtmusik2", "mahler-7-rondo", 4.2),
        # Sym. 8, Das Lied, 9, 10 arcs
        ("mahler-8-veni", "mahler-8-accende", 4.8),
        ("mahler-8-faust", "mahler-8-mysticus", 5.0),
        ("mahler-lied-abschied", "mahler-lied-ewig", 5.0),
        ("mahler-lied-ewig", "mahler-9-adagio", 4.8),
        ("mahler-9-heartbeat", "mahler-9-adagio", 5.0),
        ("mahler-9-adagio", "mahler-10-viola", 4.6),
        ("mahler-10-viola", "mahler-10-adagio", 5.0),
        ("mahler-ruckert-duft", "mahler-ruckert-welt", 4.8),
        ("mahler-ruckert-welt", "mahler-lied-ewig", 4.6),
    ]
    curated_map = {(a, b): w for a, b, w in curated_arcs}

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
                tw += 2.1
            elif same_fam:
                tw += 1.3
            if same_ts:
                tw += 1.8
            elif same_meter:
                tw += 1.1
            elif tw == 0.0 and mood_diff < 0.22:
                tw += 0.32
            if tw > 0:
                tw += max(0.0, 0.9 - mood_diff * 1.8)
                trans_scored.append((tw, b["id"]))

            # Simultaneous layering: strictly match meterGroup!
            if same_meter:
                cw = 1.6 if same_ts else 1.0
                if same_work:
                    cw += 1.8
                elif same_fam:
                    cw += 1.1
                if 0.4 <= dens_diff <= 3.0:
                    cw += 1.6
                if a["defaultInstrument"] != b["defaultInstrument"]:
                    cw += 0.9
                cooc_scored.append((cw, b["id"]))

        trans_scored.sort(reverse=True)
        for w, dst in trans_scored[:14]:
            full[a["id"]][dst] = round(w, 2)

        cooc_scored.sort(reverse=True)
        for w, dst in cooc_scored[:10]:
            cooc[a["id"]][dst] = round(w, 2)

    journeys_map = {
        "early": [m["id"] for m in motives if m["_era"] == "early"],
        "middle": [m["id"] for m in motives if m["_era"] == "middle"],
        "late": [m["id"] for m in motives if m["_era"] == "late"],
        "adagios": [m["id"] for m in motives if m["_adagio"] or m["_era"] == "lieder"],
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
    motives = build_mahler_motives()
    transitions = build_transitions(motives)
    for m in motives:
        m.pop("_era", None)
        m.pop("_adagio", None)

    pack = {
        "id": "mahler",
        "title": "Endless Mahler",
        "tagline": "If you love Mahler’s symphonies but just wish they were longer",
        "composer": "Gustav Mahler",
        "benchmarkHours": 14,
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
            {"id": "farewell", "label": "Abschied & Lieder", "color": "#789c68"},
        ],
        "journeys": [
            {"id": "markov", "label": "Full Mahler Markov"},
            {"id": "early", "label": "Wunderhorn (Sym. 1–4)"},
            {"id": "middle", "label": "Middle Instrumental (Sym. 5–7)"},
            {"id": "late", "label": "Late & Farewell (Sym. 8–10 & Lied)"},
            {"id": "adagios", "label": "Adagios & Orchestral Lieder"},
            {"id": "free", "label": "Free Atmosphere"},
        ],
        "openers": {
            "default": ["mahler-1-naturlaut", "mahler-2-urlicht", "mahler-5-adagietto", "mahler-9-heartbeat", "mahler-ruckert-welt"],
            "early": ["mahler-1-naturlaut", "mahler-2-urlicht", "mahler-3-posthorn", "mahler-4-bells"],
            "middle": ["mahler-5-adagietto", "mahler-6-cowbells", "mahler-7-nachtmusik1"],
            "late": ["mahler-lied-abschied", "mahler-9-heartbeat", "mahler-10-viola"],
            "adagios": ["mahler-5-adagietto", "mahler-ruckert-welt", "mahler-3-love", "mahler-9-adagio"],
        },
    }

    PACK_DIR.mkdir(parents=True, exist_ok=True)
    (PACK_DIR / "pack.json").write_text(json.dumps(pack, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (PACK_DIR / "motives.json").write_text(json.dumps(motives, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (PACK_DIR / "transitions.json").write_text(json.dumps(transitions, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    idx = json.loads(PACKS_INDEX.read_text(encoding="utf-8"))
    for entry in idx:
        if entry["id"] == "mahler":
            entry["name"] = f"Mahler · Symphonies 1–10 & Lieder ({len(motives)})"
    PACKS_INDEX.write_text(json.dumps(idx, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    inner = sum(1 for m in motives if m.get("ring") == "inner")
    print(f"Built Mahler pack: {len(motives)} motifs ({inner} inner, {len(motives)-inner} outer), {transitions['stats']['uniqueTransitions']} transitions")


if __name__ == "__main__":
    main()
