#!/usr/bin/env python3
"""
Builds the 56-motif Endless Tchaikovsky pack (100% public domain, d. 1893):
  - The Nutcracker (1892)           — 12 motifs
  - Swan Lake (1877)                — 10 motifs
  - The Sleeping Beauty (1890)      —  8 motifs
  - Symphonies 4, 5 & 6 (Pathétique)— 14 motifs
  - Overtures, Concertos & Serenade — 12 motifs

Outputs:
  - public/data/packs/tchaikovsky/pack.json
  - public/data/packs/tchaikovsky/motives.json
  - public/data/packs/tchaikovsky/transitions.json
  - registers tchaikovsky in public/data/packs/index.json
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK_DIR = ROOT / "public" / "data" / "packs" / "tchaikovsky"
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
            midi = [note_to_midi(item)] if isinstance(item, str) else sorted(note_to_midi(n) for n in item)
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
    is_waltz: bool = False,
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
        "source": "tchaikovsky",
        "ring": ring,
        "rhythmicDensity": round(total_events / total_beats, 2),
        "_waltz": is_waltz,
    }


def build_tchaikovsky_motives():
    return [
        # =====================================================================
        # THE NUTCRACKER (1892) — 12 motifs
        # =====================================================================
        make_motif(
            id="tchaik-nut-overture", exNumber="Nut. I", name="Miniature Overture",
            opera="The Nutcracker", family="nutcracker", mood=0.28,
            defaultInstrument="strings", key="Bb major", transpose=10, bpm=124, timeSignature=[2, 4],
            description="Feather-light, bass-free twinkling overture for violins, flutes, and triangle.",
            parts_spec=[
                [("F5", 0.5), ("D5", 0.5), ("F5", 0.5), ("Bb5", 0.5),
                 ("A5", 0.5), ("G5", 0.5), ("F5", 0.5), ("D5", 0.5)],
                [("Bb4", 1.0), ("F4", 1.0), ("G4", 1.0), ("Bb4", 1.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-nut-march", exNumber="Nut. II", name="March of the Toy Soldiers",
            opera="The Nutcracker", family="nutcracker", mood=0.48,
            defaultInstrument="brass", key="G major", transpose=7, bpm=120, timeSignature=[4, 4],
            description="Crisp dotted-rhythm brass and clarinet fanfare around the Christmas tree.",
            parts_spec=[
                [("G4", 0.75), ("G4", 0.25), ("G4", 0.5), ("D4", 0.5), ("G4", 0.5), ("A4", 0.5), ("B4", 1.0),
                 ("A4", 0.75), ("A4", 0.25), ("A4", 0.5), ("F#4", 0.5), ("G4", 2.0)],
                [("G3", 1.0), ("D3", 1.0), ("G3", 1.0), ("B3", 1.0), ("D3", 2.0), ("G3", 2.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-nut-sugarplum", exNumber="Nut. III", name="Dance of the Sugar Plum Fairy",
            opera="The Nutcracker", family="nutcracker", mood=0.34,
            defaultInstrument="harp", key="E minor", transpose=4, bpm=76, timeSignature=[2, 4],
            description="Glistening celesta droplets over stealthy pizzicato strings.",
            parts_spec=[
                [(None, 0.5), ("G5", 0.25), ("E5", 0.25), ("G5", 0.5), ("F#5", 0.5),
                 ("Eb5", 0.5), ("E5", 0.5), ("D5", 0.25), ("D5", 0.25), ("D5", 0.5)],
                [("E3", 0.5), ("B3", 0.5), ("E3", 0.5), ("B3", 0.5), ("B2", 0.5), ("E3", 0.5), ("G3", 1.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-nut-trepak", exNumber="Nut. IV", name="Russian Dance (Trepak)",
            opera="The Nutcracker", family="nutcracker", mood=0.72,
            defaultInstrument="strings", key="G major", transpose=7, bpm=136, timeSignature=[2, 4],
            description="Whirling, stomping Cossack dance exploding with tambourine energy.",
            parts_spec=[
                [("G4", 0.25), ("G4", 0.25), ("A4", 0.25), ("B4", 0.25), ("G4", 0.5), ("D4", 0.5),
                 ("G4", 0.25), ("G4", 0.25), ("A4", 0.25), ("B4", 0.25), ("D5", 1.0)],
                [("G2", 0.5), ("D3", 0.5), ("G2", 0.5), ("D3", 0.5), ("G2", 0.5), ("D3", 0.5), ("G2", 1.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-nut-arabian", exNumber="Nut. V", name="Arabian Dance (Coffee)",
            opera="The Nutcracker", family="nutcracker", mood=0.26,
            defaultInstrument="woodwinds", key="G minor", transpose=7, bpm=66, timeSignature=[3, 8],
            description="Hypnotic sinuous clarinet-and-violin chant floating over a soft open-fifth drone.",
            parts_spec=[
                [("D5", 1.0), ("Eb5", 0.25), ("D5", 0.25), ("C#5", 0.5), ("D5", 1.0),
                 ("Bb4", 1.0), ("A4", 0.5), ("G4", 1.5)],
                [(["G2", "D3"], 3.0), (["G2", "D3"], 3.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-nut-chinese", exNumber="Nut. VI", name="Chinese Dance (Tea)",
            opera="The Nutcracker", family="nutcracker", mood=0.38,
            defaultInstrument="woodwinds", key="Bb major", transpose=10, bpm=126, timeSignature=[4, 4],
            description="Chirping piccolo & flute runs perched over a bouncy bassoon ostinato.",
            parts_spec=[
                [("F5", 0.25), ("G5", 0.25), ("A5", 0.25), ("Bb5", 0.25), ("C6", 0.5), ("Bb5", 0.5),
                 ("A5", 0.25), ("G5", 0.25), ("F5", 0.5), ("D5", 1.0)],
                [("Bb2", 0.5), ("F3", 0.5), ("Bb2", 0.5), ("F3", 0.5), ("Bb2", 0.5), ("F3", 0.5), ("Bb2", 1.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-nut-mirlitons", exNumber="Nut. VII", name="Dance of the Reed Flutes",
            opera="The Nutcracker", family="nutcracker", mood=0.32,
            defaultInstrument="woodwinds", key="D major", transpose=2, bpm=106, timeSignature=[2, 4],
            description="Three flutes trading crisp, staccato baroque-tinged arabesques.",
            parts_spec=[
                [("F#5", 0.25), ("G5", 0.25), ("A5", 0.5), ("F#5", 0.5), ("D5", 0.5),
                 ("E5", 0.25), ("F#5", 0.25), ("G5", 0.5), ("E5", 0.5), ("A4", 0.5)],
                [("D3", 0.5), ("A3", 0.5), ("D3", 0.5), ("A3", 0.5), ("A2", 0.5), ("E3", 0.5), ("A2", 1.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-nut-snowflakes", exNumber="Nut. VIII", name="Waltz of the Snowflakes",
            opera="The Nutcracker", family="nutcracker", mood=0.36,
            defaultInstrument="strings", key="E minor", transpose=4, bpm=132, timeSignature=[3, 4],
            description="Swirling wintry waltz swept upward by wordless chorus and harp.",
            parts_spec=[
                [("B4", 1.0), ("E5", 1.0), ("G5", 1.0), ("F#5", 1.0), ("E5", 1.0), ("B4", 1.0),
                 ("C5", 2.0), ("B4", 1.0)],
                [("E3", 1.0), (["G3", "B3"], 2.0), ("E3", 1.0), (["G3", "B3"], 2.0), ("A2", 1.0), (["E3", "C4"], 2.0)],
            ],
            ring="outer", is_waltz=True,
        ),
        make_motif(
            id="tchaik-nut-flowers", exNumber="Nut. IX", name="Waltz of the Flowers",
            opera="The Nutcracker", family="nutcracker", mood=0.30,
            defaultInstrument="brass", key="D major", transpose=2, bpm=126, timeSignature=[3, 4],
            description="Soaring French-horn waltz melody answered by shimmering harp cascades.",
            parts_spec=[
                [("F#4", 2.0), ("A4", 1.0), ("D5", 2.0), ("F#4", 1.0),
                 ("G4", 2.0), ("B4", 1.0), ("E5", 3.0)],
                [("D3", 1.0), (["F#3", "A3"], 2.0), ("D3", 1.0), (["F#3", "A3"], 2.0),
                 ("E3", 1.0), (["G3", "B3"], 2.0), ("A2", 1.0), (["E3", "G3"], 2.0)],
            ],
            ring="inner", is_waltz=True,
        ),
        make_motif(
            id="tchaik-nut-pasdedeux", exNumber="Nut. X", name="Grand Pas de Deux (Intrada)",
            opera="The Nutcracker", family="nutcracker", mood=0.44,
            defaultInstrument="strings", key="G major", transpose=7, bpm=64, timeSignature=[4, 4],
            description="Rapturous, cascading G-major scale descending over sweeping harp arpeggios.",
            parts_spec=[
                [("G5", 1.0), ("F#5", 1.0), ("E5", 1.0), ("D5", 1.0),
                 ("C5", 1.0), ("B4", 1.0), ("A4", 1.0), ("G4", 1.0)],
                [("G2", 0.5), ("D3", 0.5), ("B3", 0.5), ("G3", 0.5), ("E2", 0.5), ("B2", 0.5), ("G3", 0.5), ("E3", 0.5),
                 ("C3", 0.5), ("G3", 0.5), ("E4", 0.5), ("C4", 0.5), ("D3", 1.0), ("G2", 1.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-nut-tree", exNumber="Nut. XI", name="The Christmas Tree Grows",
            opera="The Nutcracker", family="nutcracker", mood=0.52,
            defaultInstrument="strings", key="C major", transpose=0, bpm=68, timeSignature=[4, 4],
            description="Magical, swelling nocturnal string climb as the parlor transforms.",
            parts_spec=[
                [("C4", 1.0), ("E4", 1.0), ("G4", 1.0), ("C5", 1.0),
                 ("D5", 1.5), ("C5", 0.5), ("B4", 1.0), ("G4", 1.0)],
                [(["C3", "G3"], 4.0), (["G2", "D3"], 4.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-nut-clara", exNumber="Nut. XII", name="Clara's Journey to the Kingdom",
            opera="The Nutcracker", family="nutcracker", mood=0.22,
            defaultInstrument="harp", key="F major", transpose=5, bpm=74, timeSignature=[3, 4],
            description="Dreamy harp-and-woodwind glide through the pine forest.",
            parts_spec=[
                [("C5", 1.5), ("D5", 0.5), ("C5", 1.0), ("A4", 1.5), ("G4", 0.5), ("F4", 1.0),
                 ("G4", 2.0), ("A4", 1.0)],
                [("F3", 3.0), ("C3", 3.0), ("F3", 3.0)],
            ],
            ring="outer", is_waltz=True,
        ),

        # =====================================================================
        # SWAN LAKE (1877) — 10 motifs
        # =====================================================================
        make_motif(
            id="tchaik-swan-theme", exNumber="Swan I", name="Swan Theme (By the Lake)",
            opera="Swan Lake", family="swan", mood=0.66,
            defaultInstrument="woodwinds", key="B minor", transpose=11, bpm=68, timeSignature=[4, 4],
            description="The iconic tragic oboe lament gliding over tremolo strings and rippling harp.",
            parts_spec=[
                [("F#5", 2.0), ("B4", 0.5), ("C#5", 0.5), ("D5", 0.5), ("E5", 0.5),
                 ("F#5", 1.5), ("D5", 0.5), ("F#5", 1.5), ("D5", 0.5),
                 ("F#5", 1.5), ("B4", 0.5), ("D5", 0.5), ("B4", 0.5), ("G4", 0.5), ("D5", 0.5), ("B4", 2.0)],
                [(["B2", "F#3"], 4.0), (["B2", "F#3"], 4.0), (["G2", "D3"], 2.0), (["F#2", "C#3"], 2.0), (["B2", "F#3"], 2.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-swan-waltz", exNumber="Swan II", name="Swan Lake Waltz (Act I)",
            opera="Swan Lake", family="swan", mood=0.34,
            defaultInstrument="strings", key="A major", transpose=9, bpm=132, timeSignature=[3, 4],
            description="Sweeping, joyful imperial ballroom waltz in sparkling A major.",
            parts_spec=[
                [("E5", 1.0), ("C#5", 1.0), ("A4", 1.0), ("B4", 1.0), ("C#5", 1.0), ("D5", 1.0),
                 ("E5", 2.0), ("C#5", 1.0), ("A4", 3.0)],
                [("A2", 1.0), (["E3", "A3"], 2.0), ("E2", 1.0), (["B2", "G#3"], 2.0),
                 ("A2", 1.0), (["E3", "A3"], 2.0), ("A2", 3.0)],
            ],
            ring="inner", is_waltz=True,
        ),
        make_motif(
            id="tchaik-swan-cygnets", exNumber="Swan III", name="Dance of the Little Swans",
            opera="Swan Lake", family="swan", mood=0.40,
            defaultInstrument="woodwinds", key="F# minor", transpose=6, bpm=126, timeSignature=[4, 4],
            description="Precision staccato oboe quartet tiptoeing over ticking pizzicato bass.",
            parts_spec=[
                [("F#4", 0.5), ("G#4", 0.5), ("A4", 0.5), ("B4", 0.5), ("C#5", 0.5), ("A4", 0.5), ("C#5", 0.5), ("B4", 0.5),
                 ("A4", 0.5), ("G#4", 0.5), ("F#4", 0.5), ("G#4", 0.5), ("A4", 1.0), ("F#4", 1.0)],
                [("F#2", 0.5), ("C#3", 0.5), ("F#2", 0.5), ("C#3", 0.5), ("B2", 0.5), ("F#3", 0.5), ("C#3", 1.0), ("F#2", 1.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-swan-odette", exNumber="Swan IV", name="White Swan Adagio (Solo Violin)",
            opera="Swan Lake", family="swan", mood=0.22,
            defaultInstrument="strings", key="Gb major", transpose=6, bpm=58, timeSignature=[6, 8],
            description="Luminous solo violin and harp love duet beneath the moonlight.",
            parts_spec=[
                [("Bb4", 1.0), ("Db5", 0.5), ("Gb5", 1.5), ("F5", 1.0), ("Eb5", 0.5), ("Db5", 1.5),
                 ("Eb5", 1.0), ("Db5", 0.5), ("Bb4", 1.5)],
                [(["Gb2", "Db3"], 3.0), (["Db2", "Ab2"], 3.0), (["Gb2", "Db3"], 3.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-swan-czardas", exNumber="Swan V", name="Hungarian Dance (Czardas)",
            opera="Swan Lake", family="swan", mood=0.68,
            defaultInstrument="strings", key="D minor", transpose=2, bpm=118, timeSignature=[2, 4],
            description="Fiery gypsy-inflected violin dance accelerating into a dazzling stampede.",
            parts_spec=[
                [("A4", 0.75), ("G#4", 0.25), ("A4", 0.5), ("F4", 0.5),
                 ("E4", 0.75), ("D4", 0.25), ("E4", 1.0)],
                [("D3", 0.5), ("A3", 0.5), ("D3", 0.5), ("A3", 0.5), ("A2", 0.5), ("E3", 0.5), ("D3", 1.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-swan-spanish", exNumber="Swan VI", name="Spanish Dance",
            opera="Swan Lake", family="swan", mood=0.70,
            defaultInstrument="brass", key="F# minor", transpose=6, bpm=122, timeSignature=[3, 8],
            description="Snapping castanet-style cornet fanfare in bright Phrygian fire.",
            parts_spec=[
                [("C#5", 0.5), ("D5", 0.5), ("C#5", 0.5), ("B4", 0.5), ("A4", 0.5), ("G#4", 0.5),
                 ("A4", 0.5), ("B4", 0.5), ("C#5", 1.0)],
                [("F#2", 1.5), ("C#3", 1.5), ("F#2", 1.5)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-swan-neapolitan", exNumber="Swan VII", name="Neapolitan Dance (Cornet)",
            opera="Swan Lake", family="swan", mood=0.54,
            defaultInstrument="brass", key="Eb major", transpose=3, bpm=116, timeSignature=[2, 4],
            description="Jaunty, playful solo cornet melody skipping over crisp chordal bursts.",
            parts_spec=[
                [("Bb4", 0.5), ("Eb5", 0.5), ("G5", 0.5), ("F5", 0.5),
                 ("Eb5", 0.5), ("D5", 0.5), ("C5", 0.5), ("Bb4", 0.5)],
                [("Eb3", 0.5), ("Bb3", 0.5), ("Eb3", 0.5), ("Bb3", 0.5), ("Ab2", 0.5), ("Bb2", 0.5), ("Eb3", 1.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-swan-mazurka", exNumber="Swan VIII", name="Swan Lake Mazurka",
            opera="Swan Lake", family="swan", mood=0.60,
            defaultInstrument="brass", key="D major", transpose=2, bpm=124, timeSignature=[3, 4],
            description="Strutting Polish court dance with bold second-beat accents.",
            parts_spec=[
                [("D5", 0.75), ("E5", 0.25), ("F#5", 1.0), ("A5", 1.0),
                 ("G5", 0.75), ("F#5", 0.25), ("E5", 1.0), ("D5", 1.0)],
                [("D3", 1.0), (["F#3", "A3"], 2.0), ("A2", 1.0), (["E3", "G3"], 2.0)],
            ],
            ring="outer", is_waltz=True,
        ),
        make_motif(
            id="tchaik-swan-blackswan", exNumber="Swan IX", name="Black Swan Pas de Deux",
            opera="Swan Lake", family="swan", mood=0.78,
            defaultInstrument="brass", key="D major", transpose=2, bpm=112, timeSignature=[4, 4],
            description="Glittering, seductive Odile fanfare sweeping across the palace ballroom.",
            parts_spec=[
                [("A4", 0.5), ("D5", 1.5), ("F#5", 0.5), ("E5", 0.5), ("D5", 1.0),
                 ("C#5", 0.5), ("B4", 0.5), ("A4", 1.0), ("D5", 2.0)],
                [(["D3", "A3"], 4.0), (["A2", "E3"], 2.0), (["D3", "A3"], 2.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-swan-apotheosis", exNumber="Swan X", name="Swan Lake Finale Apotheosis",
            opera="Swan Lake", family="swan", mood=0.56,
            defaultInstrument="brass", key="B major", transpose=11, bpm=64, timeSignature=[4, 4],
            description="The tragic Swan Theme transfigured into blazing B-major triumph.",
            parts_spec=[
                [(["B3", "F#4", "D#5"], 2.0), (["C#4", "G#4", "E5"], 1.0), (["D#4", "F#4", "F#5"], 1.0),
                 (["E4", "G#4", "E5"], 2.0), (["D#4", "F#4", "B4"], 2.0)],
                [("B1", 4.0), ("E2", 2.0), ("B1", 2.0)],
            ],
            ring="inner",
        ),

        # =====================================================================
        # THE SLEEPING BEAUTY (1890) — 8 motifs
        # =====================================================================
        make_motif(
            id="tchaik-beauty-carabosse", exNumber="Sleep. I", name="Carabosse's Curse",
            opera="The Sleeping Beauty", family="beauty", mood=0.86,
            defaultInstrument="brass", key="E minor", transpose=4, bpm=108, timeSignature=[4, 4],
            description="Thunderous, jagged brass-and-string curse opening The Sleeping Beauty.",
            parts_spec=[
                [(["E3", "B3", "G4"], 1.0), (["F3", "C4", "Ab4"], 1.0), (["E3", "B3", "G4"], 1.0), (["D#3", "A3", "F#4"], 1.0),
                 (["E3", "B3", "E4"], 2.0), (None, 2.0)],
                [("E2", 2.0), ("B1", 2.0), ("E2", 4.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-beauty-lilac", exNumber="Sleep. II", name="The Lilac Fairy",
            opera="The Sleeping Beauty", family="beauty", mood=0.24,
            defaultInstrument="harp", key="E major", transpose=4, bpm=66, timeSignature=[6, 8],
            description="Radiant, benevolent harp-and-woodwind blessing softening the curse.",
            parts_spec=[
                [("B4", 1.0), ("E5", 0.5), ("G#5", 1.0), ("F#5", 0.5),
                 ("E5", 1.0), ("D#5", 0.5), ("B4", 1.5)],
                [(["E3", "B3"], 3.0), (["A2", "E3"], 1.5), (["B2", "F#3"], 1.5)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-beauty-waltz", exNumber="Sleep. III", name="Garland Waltz",
            opera="The Sleeping Beauty", family="beauty", mood=0.30,
            defaultInstrument="strings", key="Bb major", transpose=10, bpm=134, timeSignature=[3, 4],
            description="One of Tchaikovsky's most beloved waltzes—buoyant, sweeping, and sunlit.",
            parts_spec=[
                [("D5", 2.0), ("F5", 1.0), ("Bb5", 2.0), ("A5", 1.0),
                 ("G5", 1.0), ("F5", 1.0), ("Eb5", 1.0), ("D5", 3.0)],
                [("Bb2", 1.0), (["F3", "Bb3"], 2.0), ("F2", 1.0), (["C3", "A3"], 2.0),
                 ("Eb2", 1.0), (["G3", "Bb3"], 2.0), ("Bb2", 3.0)],
            ],
            ring="inner", is_waltz=True,
        ),
        make_motif(
            id="tchaik-beauty-rose", exNumber="Sleep. IV", name="Rose Adagio",
            opera="The Sleeping Beauty", family="beauty", mood=0.34,
            defaultInstrument="strings", key="Eb major", transpose=3, bpm=58, timeSignature=[4, 4],
            description="Regal, poised E♭-major string theme as Princess Aurora greets her suitors.",
            parts_spec=[
                [("Bb4", 1.5), ("G4", 0.5), ("Eb4", 1.0), ("F4", 1.0),
                 ("G4", 1.5), ("Ab4", 0.5), ("Bb4", 2.0)],
                [(["Eb3", "Bb3"], 4.0), (["Ab2", "Eb3"], 2.0), (["Bb2", "F3"], 2.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-beauty-panorama", exNumber="Sleep. V", name="Panorama (Enchanted Boat)",
            opera="The Sleeping Beauty", family="beauty", mood=0.16,
            defaultInstrument="strings", key="G major", transpose=7, bpm=64, timeSignature=[6, 8],
            description="Hypnotic rocking barcarolle floating over a steady drone as the castle sleeps.",
            parts_spec=[
                [("B4", 1.0), ("D5", 0.5), ("G5", 1.0), ("F#5", 0.5),
                 ("E5", 1.0), ("D5", 0.5), ("B4", 1.5)],
                [("G2", 0.5), ("D3", 0.5), ("G3", 0.5), ("D3", 0.5), ("G2", 0.5), ("D3", 0.5),
                 ("G2", 0.5), ("D3", 0.5), ("G3", 0.5), ("D3", 0.5), ("G2", 1.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-beauty-puss", exNumber="Sleep. VI", name="Puss in Boots & the White Cat",
            opera="The Sleeping Beauty", family="beauty", mood=0.42,
            defaultInstrument="woodwinds", key="G minor", transpose=7, bpm=110, timeSignature=[3, 4],
            description="Sly, pawing woodwind meows in crisp playful triple time.",
            parts_spec=[
                [("D5", 0.5), ("Eb5", 0.5), ("D5", 1.0), ("Bb4", 1.0),
                 ("C5", 0.5), ("D5", 0.5), ("C5", 1.0), ("A4", 1.0)],
                [("G3", 1.0), ("D3", 2.0), ("F3", 1.0), ("C3", 2.0)],
            ],
            ring="outer", is_waltz=True,
        ),
        make_motif(
            id="tchaik-beauty-bluebird", exNumber="Sleep. VII", name="Bluebird Pas de Deux",
            opera="The Sleeping Beauty", family="beauty", mood=0.36,
            defaultInstrument="woodwinds", key="A major", transpose=9, bpm=116, timeSignature=[6, 8],
            description="Fluttering, soaring flute trills and leaps like a bird in flight.",
            parts_spec=[
                [("E5", 0.5), ("A5", 0.5), ("C#6", 0.5), ("B5", 0.5), ("A5", 0.5), ("F#5", 0.5),
                 ("E5", 1.0), ("D5", 0.5), ("C#5", 1.5)],
                [("A3", 1.5), ("E3", 1.5), ("A3", 3.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-beauty-polacca", exNumber="Sleep. VIII", name="Wedding Polacca Finale",
            opera="The Sleeping Beauty", family="beauty", mood=0.64,
            defaultInstrument="brass", key="D major", transpose=2, bpm=112, timeSignature=[3, 4],
            description="Grand courtly polonaise closing the royal wedding in golden brass.",
            parts_spec=[
                [(["D4", "A4", "D5"], 1.0), ("E5", 0.5), ("F#5", 0.5), ("G5", 1.0),
                 ("F#5", 1.0), ("E5", 1.0), ("D5", 1.0)],
                [("D3", 1.0), ("A2", 1.0), ("D3", 1.0), ("A2", 1.0), ("E2", 1.0), ("D2", 1.0)],
            ],
            ring="outer", is_waltz=True,
        ),

        # =====================================================================
        # SYMPHONIES 4, 5 & 6 (PATHÉTIQUE) — 14 motifs
        # =====================================================================
        make_motif(
            id="tchaik-sym4-fate", exNumber="Sym. 4.I", name="Fourth Symphony Fate Fanfare",
            opera="Symphony No. 4", family="symphonies", mood=0.88,
            defaultInstrument="brass", key="F minor", transpose=5, bpm=86, timeSignature=[3, 4],
            description="Relentless horn-and-bassoon motto of Destiny opening Symphony No. 4.",
            parts_spec=[
                [("Ab4", 1.5), ("Ab4", 0.25), ("Ab4", 0.25), ("Ab4", 1.0),
                 ("Ab4", 1.5), ("G4", 0.25), ("F4", 0.25), ("Eb4", 1.0), ("F4", 3.0)],
                [(["F2", "C3"], 3.0), (["Db2", "Ab2"], 3.0), (["F2", "C3"], 3.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-sym4-andantino", exNumber="Sym. 4.II", name="Fourth Symphony Oboe Elegy",
            opera="Symphony No. 4", family="symphonies", mood=0.34,
            defaultInstrument="woodwinds", key="Bb minor", transpose=10, bpm=64, timeSignature=[2, 4],
            description="Melancholic solo oboe melody sighing over soft pizzicato strings.",
            parts_spec=[
                [("F4", 0.5), ("Gb4", 0.5), ("F4", 0.5), ("Db4", 0.5),
                 ("Eb4", 0.5), ("F4", 0.5), ("Gb4", 1.0), ("F4", 1.0)],
                [("Bb2", 1.0), ("F3", 1.0), ("Gb2", 1.0), ("F2", 1.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-sym4-pizz", exNumber="Sym. 4.III", name="Pizzicato Ostinato Scherzo",
            opera="Symphony No. 4", family="symphonies", mood=0.46,
            defaultInstrument="harp", key="F major", transpose=5, bpm=128, timeSignature=[2, 4],
            description="Feather-light, playful plucked string scherzo darting across the orchestra.",
            parts_spec=[
                [("F4", 0.25), ("A4", 0.25), ("C5", 0.25), ("A4", 0.25), ("G4", 0.25), ("Bb4", 0.25), ("D5", 0.25), ("Bb4", 0.25),
                 ("A4", 0.25), ("C5", 0.25), ("F5", 0.5), ("C5", 0.5)],
                [("F3", 0.5), ("C3", 0.5), ("G3", 0.5), ("C3", 0.5), ("F3", 1.0), ("C3", 1.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-sym4-finale", exNumber="Sym. 4.IV", name="Fourth Finale (In the Field a Birch)",
            opera="Symphony No. 4", family="symphonies", mood=0.76,
            defaultInstrument="brass", key="F major", transpose=5, bpm=134, timeSignature=[4, 4],
            description="Exuberant Russian folk festival bursting out in full brass and winds.",
            parts_spec=[
                [("F5", 0.5), ("E5", 0.5), ("D5", 0.5), ("C5", 0.5), ("D5", 0.5), ("C5", 0.5), ("Bb4", 0.5), ("A4", 0.5),
                 ("C5", 1.0), ("A4", 1.0), ("F4", 2.0)],
                [("F2", 1.0), ("C3", 1.0), ("Bb2", 1.0), ("C3", 1.0), ("F2", 4.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-sym5-fate", exNumber="Sym. 5.I", name="Fifth Symphony Fate Clarinet",
            opera="Symphony No. 5", family="symphonies", mood=0.74,
            defaultInstrument="woodwinds", key="E minor", transpose=4, bpm=60, timeSignature=[4, 4],
            description="Dark, brooding low-register clarinet motto threading through all four movements.",
            parts_spec=[
                [("B3", 1.0), ("C4", 1.0), ("B3", 1.0), ("A3", 1.0),
                 ("G3", 1.5), ("F#3", 0.5), ("E3", 2.0)],
                [(["E2", "B2"], 4.0), (["C2", "G2"], 2.0), (["E2", "B2"], 2.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-sym5-horn", exNumber="Sym. 5.II", name="Fifth Symphony Horn Solo (Andante)",
            opera="Symphony No. 5", family="symphonies", mood=0.22,
            defaultInstrument="brass", key="D major", transpose=2, bpm=56, timeSignature=[12, 8],
            description="One of the noblest French horn solos in the symphonic repertoire.",
            parts_spec=[
                [("F#4", 1.5), ("G4", 0.5), ("F#4", 0.5), ("E4", 0.5), ("D4", 1.5), ("A4", 1.5),
                 ("B4", 1.5), ("A4", 0.5), ("G4", 0.5), ("F#4", 0.5), ("E4", 3.0)],
                [(["D3", "A3"], 3.0), (["B2", "F#3"], 3.0), (["G2", "D3"], 3.0), (["A2", "E3"], 3.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-sym5-waltz", exNumber="Sym. 5.III", name="Fifth Symphony Valse",
            opera="Symphony No. 5", family="symphonies", mood=0.34,
            defaultInstrument="strings", key="A major", transpose=9, bpm=120, timeSignature=[3, 4],
            description="Graceful, gently wistful ballroom waltz in A major.",
            parts_spec=[
                [("C#5", 1.0), ("B4", 1.0), ("A4", 1.0), ("E5", 2.0), ("C#5", 1.0),
                 ("B4", 1.0), ("A4", 1.0), ("G#4", 1.0), ("A4", 3.0)],
                [("A2", 1.0), (["E3", "A3"], 2.0), ("E2", 1.0), (["B2", "G#3"], 2.0), ("A2", 3.0)],
            ],
            ring="outer", is_waltz=True,
        ),
        make_motif(
            id="tchaik-sym5-finale", exNumber="Sym. 5.IV", name="Fifth Finale: Fate in E Major",
            opera="Symphony No. 5", family="symphonies", mood=0.72,
            defaultInstrument="brass", key="E major", transpose=4, bpm=84, timeSignature=[4, 4],
            description="The dark clarinet Fate motto reborn in blazing E-major orchestral glory.",
            parts_spec=[
                [(["E3", "B3", "G#4", "B4"], 1.0), (["E3", "C#4", "A4", "C#5"], 1.0),
                 (["E3", "B3", "G#4", "B4"], 1.0), (["E3", "A3", "F#4", "A4"], 1.0),
                 (["E3", "G#3", "E4", "G#4"], 4.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-sym6-opening", exNumber="Sym. 6.I", name="Pathétique Bassoon Opening",
            opera="Symphony No. 6 (Pathétique)", family="symphonies", mood=0.76,
            defaultInstrument="woodwinds", key="E minor", transpose=4, bpm=54, timeSignature=[4, 4],
            description="Shadowy solo bassoon rising out of the depths of the double basses.",
            parts_spec=[
                [("E3", 1.0), ("G3", 1.0), ("F#3", 0.5), ("E3", 0.5), ("D#3", 1.0),
                 ("E3", 1.0), ("A3", 1.0), ("G3", 2.0)],
                [("E2", 4.0), ("B1", 4.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-sym6-love", exNumber="Sym. 6.I", name="Pathétique Second Theme",
            opera="Symphony No. 6 (Pathétique)", family="symphonies", mood=0.26,
            defaultInstrument="strings", key="D major", transpose=2, bpm=62, timeSignature=[4, 4],
            description="Heart-aching, tender descending violin melody of unforgettable warmth.",
            parts_spec=[
                [("A4", 1.5), ("G4", 0.5), ("F#4", 1.0), ("E4", 1.0),
                 ("D4", 1.5), ("E4", 0.5), ("F#4", 2.0)],
                [(["D3", "A3"], 4.0), (["G2", "D3"], 2.0), (["A2", "E3"], 2.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-sym6-waltz", exNumber="Sym. 6.II", name="Pathétique Limping Waltz (5/4)",
            opera="Symphony No. 6 (Pathétique)", family="symphonies", mood=0.38,
            defaultInstrument="strings", key="D major", transpose=2, bpm=116, timeSignature=[5, 4],
            description="Graceful, hauntingly asymmetric five-beat waltz in singing cellos.",
            parts_spec=[
                [("F#4", 1.0), ("G4", 1.0), ("A4", 1.0), ("B4", 1.0), ("A4", 1.0),
                 ("G4", 1.0), ("F#4", 1.0), ("E4", 1.0), ("F#4", 2.0)],
                [("D3", 2.0), ("A3", 3.0), ("G2", 2.0), ("D3", 3.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-sym6-march", exNumber="Sym. 6.III", name="Pathétique Triumphal March",
            opera="Symphony No. 6 (Pathétique)", family="symphonies", mood=0.82,
            defaultInstrument="brass", key="G major", transpose=7, bpm=132, timeSignature=[4, 4],
            description="Electric, unstoppable military march building to a thunderous false finale.",
            parts_spec=[
                [("G4", 0.5), ("A4", 0.5), ("B4", 0.5), ("C5", 0.5), ("D5", 1.0), ("B4", 1.0),
                 ("E5", 1.0), ("D5", 1.0), ("G5", 2.0)],
                [("G2", 1.0), ("D3", 1.0), ("G2", 1.0), ("D3", 1.0), ("C3", 1.0), ("D3", 1.0), ("G2", 2.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-sym6-adagio", exNumber="Sym. 6.IV", name="Adagio Lamentoso (Farewell)",
            opera="Symphony No. 6 (Pathétique)", family="symphonies", mood=0.84,
            defaultInstrument="strings", key="B minor", transpose=11, bpm=52, timeSignature=[3, 4],
            description="Weeping interlocking violin sigh descending into quiet darkness.",
            parts_spec=[
                [("F#5", 1.0), ("E5", 1.0), ("D5", 1.0), ("C#5", 1.0), ("B4", 1.0), ("A#4", 1.0),
                 ("B4", 2.0), ("F#4", 1.0)],
                [(["B2", "F#3"], 3.0), (["E2", "B2"], 3.0), (["F#2", "C#3"], 3.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-sym1-winter", exNumber="Sym. 1.I", name="Winter Daydreams (Flute & Bassoon)",
            opera="Symphony No. 1 (Winter Daydreams)", family="symphonies", mood=0.28,
            defaultInstrument="woodwinds", key="G minor", transpose=7, bpm=104, timeSignature=[2, 4],
            description="Frosty, shimmering sleigh-ride melody drifting over muted violins.",
            parts_spec=[
                [("D5", 0.5), ("Eb5", 0.5), ("D5", 0.5), ("C5", 0.5),
                 ("Bb4", 0.5), ("A4", 0.5), ("G4", 1.0)],
                [(["G3", "D4"], 2.0), (["D3", "A3"], 2.0)],
            ],
            ring="outer",
        ),

        # =====================================================================
        # OVERTURES, CONCERTOS, SERENADE & ONEGIN — 12 motifs
        # =====================================================================
        make_motif(
            id="tchaik-rj-friar", exNumber="R&J I", name="Romeo & Juliet: Friar Laurence",
            opera="Romeo and Juliet", family="concertos", mood=0.34,
            defaultInstrument="woodwinds", key="F# minor", transpose=6, bpm=56, timeSignature=[4, 4],
            description="Solemn Russian Orthodox woodwind chorale opening Romeo and Juliet.",
            parts_spec=[
                [(["F#3", "A3", "C#4"], 2.0), (["E3", "G#3", "B3"], 2.0),
                 (["D3", "F#3", "A3"], 2.0), (["C#3", "E#3", "G#3"], 2.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-rj-love", exNumber="R&J II", name="Romeo & Juliet Love Theme",
            opera="Romeo and Juliet", family="concertos", mood=0.24,
            defaultInstrument="strings", key="Db major", transpose=1, bpm=66, timeSignature=[4, 4],
            description="Sighing, luminous D♭-major melody for English horn, muted violas, and soaring strings.",
            parts_spec=[
                [("Ab4", 1.5), ("Bb4", 0.5), ("Ab4", 1.0), ("F4", 1.0),
                 ("Gb4", 1.5), ("Ab4", 0.5), ("F4", 2.0),
                 ("Db5", 1.5), ("C5", 0.5), ("Bb4", 1.0), ("Ab4", 1.0)],
                [(["Db3", "Ab3"], 4.0), (["Gb2", "Db3"], 4.0), (["Ab2", "Eb3"], 4.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-pc1-opening", exNumber="Op. 23", name="Piano Concerto No. 1 Fanfare",
            opera="Piano Concerto No. 1", family="concertos", mood=0.68,
            defaultInstrument="brass", key="Bb minor", transpose=10, bpm=76, timeSignature=[3, 4],
            description="Monumental four-horn motto answered by sweeping chords and singing strings.",
            parts_spec=[
                [("F4", 1.0), ("Db4", 1.0), ("C4", 1.0), ("Bb3", 2.0), ("Ab3", 1.0),
                 ("Db4", 1.5), ("Eb4", 0.5), ("F4", 1.0), ("Db4", 3.0)],
                [(["Bb1", "F2", "Bb2"], 3.0), (["Db2", "Ab2", "Db3"], 3.0), (["Gb2", "Db3"], 3.0), (["Db2", "Ab2"], 3.0)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-vc-canzonetta", exNumber="Op. 35", name="Violin Concerto: Canzonetta",
            opera="Violin Concerto in D", family="concertos", mood=0.28,
            defaultInstrument="strings", key="G minor", transpose=7, bpm=62, timeSignature=[3, 4],
            description="Muted, folk-like G-minor song for solo violin over dark winds.",
            parts_spec=[
                [("D5", 1.5), ("Eb5", 0.5), ("D5", 1.0), ("C5", 1.0), ("Bb4", 1.0), ("A4", 1.0),
                 ("Bb4", 2.0), ("G4", 1.0)],
                [(["G2", "D3"], 3.0), (["C3", "G3"], 3.0), (["G2", "D3"], 3.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-serenade-pezzo", exNumber="Op. 48.I", name="Serenade for Strings: Opening Hymn",
            opera="Serenade for Strings", family="concertos", mood=0.42,
            defaultInstrument="strings", key="C major", transpose=0, bpm=66, timeSignature=[6, 8],
            description="Rich, glowing chorale for full string orchestra opening Op. 48.",
            parts_spec=[
                [(["C3", "G3", "E4", "C5"], 1.5), (["B2", "G3", "D4", "B4"], 1.5),
                 (["A2", "E3", "C4", "A4"], 1.5), (["G2", "D3", "B3", "G4"], 1.5)],
            ],
            ring="inner",
        ),
        make_motif(
            id="tchaik-serenade-waltz", exNumber="Op. 48.II", name="Serenade for Strings: Valse",
            opera="Serenade for Strings", family="concertos", mood=0.26,
            defaultInstrument="strings", key="G major", transpose=7, bpm=128, timeSignature=[3, 4],
            description="Silky, effortless G-major string waltz floating on air.",
            parts_spec=[
                [("B4", 1.0), ("D5", 1.0), ("G5", 1.0), ("F#5", 1.0), ("E5", 1.0), ("D5", 1.0),
                 ("C5", 1.0), ("B4", 1.0), ("A4", 1.0), ("B4", 3.0)],
                [("G2", 1.0), (["D3", "G3"], 2.0), ("D2", 1.0), (["A2", "F#3"], 2.0), ("G2", 3.0)],
            ],
            ring="inner", is_waltz=True,
        ),
        make_motif(
            id="tchaik-serenade-elegy", exNumber="Op. 48.III", name="Serenade for Strings: Elegy",
            opera="Serenade for Strings", family="concertos", mood=0.20,
            defaultInstrument="strings", key="D major", transpose=2, bpm=54, timeSignature=[3, 4],
            description="Tender, prayer-like ascending string sigh.",
            parts_spec=[
                [("F#4", 1.5), ("G4", 0.5), ("A4", 1.0), ("B4", 1.5), ("A4", 0.5), ("G4", 1.0),
                 ("F#4", 2.0), ("D4", 1.0)],
                [(["D3", "A3"], 3.0), (["G2", "D3"], 3.0), (["D3", "A3"], 3.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-1812-hymn", exNumber="Op. 49", name="1812 Overture: Russian Hymn",
            opera="1812 Overture", family="concertos", mood=0.58,
            defaultInstrument="brass", key="Eb major", transpose=3, bpm=64, timeSignature=[3, 4],
            description="Solemn chant 'O Lord, Save Thy People' rising from warm cellos to cathedral bells.",
            parts_spec=[
                [(["Eb3", "Bb3", "G4"], 1.0), (["F3", "C4", "Ab4"], 1.0), (["G3", "Eb4", "Bb4"], 1.0),
                 (["Ab3", "Eb4", "C5"], 1.0), (["G3", "Eb4", "Bb4"], 2.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-marche-slave", exNumber="Op. 31", name="Marche Slave",
            opera="Marche Slave", family="concertos", mood=0.80,
            defaultInstrument="brass", key="Bb minor", transpose=10, bpm=78, timeSignature=[4, 4],
            description="Dark, heavy Serbian folk lament marching beneath brooding timpani.",
            parts_spec=[
                [("F4", 1.0), ("Gb4", 0.5), ("F4", 0.5), ("Eb4", 0.5), ("Db4", 0.5), ("C4", 1.0),
                 ("Db4", 1.0), ("Eb4", 1.0), ("F4", 2.0)],
                [("Bb1", 1.0), ("F2", 1.0), ("Bb1", 1.0), ("F2", 1.0), ("Gb1", 2.0), ("F1", 2.0)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-capriccio", exNumber="Op. 45", name="Capriccio Italien Bugle Call",
            opera="Capriccio Italien", family="concertos", mood=0.62,
            defaultInstrument="brass", key="A major", transpose=9, bpm=96, timeSignature=[6, 8],
            description="Sun-drenched Roman cavalry bugle fanfare echoing across the piazza.",
            parts_spec=[
                [("E4", 0.5), ("A4", 1.0), ("C#5", 0.5), ("E5", 1.0),
                 ("D5", 0.5), ("C#5", 0.5), ("B4", 0.5), ("A4", 1.5)],
                [(["A2", "E3"], 3.0), (["E2", "B2"], 1.5), (["A2", "E3"], 1.5)],
            ],
            ring="outer",
        ),
        make_motif(
            id="tchaik-onegin-polonaise", exNumber="Onegin I", name="Eugene Onegin Polonaise",
            opera="Eugene Onegin", family="concertos", mood=0.66,
            defaultInstrument="brass", key="G major", transpose=7, bpm=108, timeSignature=[3, 4],
            description="Dazzling St. Petersburg ballroom polonaise in gleaming brass and strings.",
            parts_spec=[
                [("G4", 0.5), ("A4", 0.5), ("B4", 1.0), ("D5", 1.0),
                 ("C5", 0.5), ("B4", 0.5), ("A4", 1.0), ("G4", 1.0)],
                [("G2", 1.0), ("D3", 1.0), ("G2", 1.0), ("D3", 1.0), ("D2", 1.0), ("G2", 1.0)],
            ],
            ring="outer", is_waltz=True,
        ),
        make_motif(
            id="tchaik-onegin-waltz", exNumber="Onegin II", name="Eugene Onegin Waltz",
            opera="Eugene Onegin", family="concertos", mood=0.38,
            defaultInstrument="strings", key="D major", transpose=2, bpm=132, timeSignature=[3, 4],
            description="Sweeping, bittersweet country-estate ballroom waltz.",
            parts_spec=[
                [("F#5", 1.0), ("E5", 1.0), ("D5", 1.0), ("A4", 2.0), ("B4", 1.0),
                 ("C#5", 1.0), ("D5", 1.0), ("E5", 1.0), ("F#5", 3.0)],
                [("D3", 1.0), (["F#3", "A3"], 2.0), ("A2", 1.0), (["E3", "G3"], 2.0), ("D3", 3.0)],
            ],
            ring="outer", is_waltz=True,
        ),
    ]


def build_transitions(motives):
    by_id = {m["id"]: m for m in motives}
    full = {m["id"]: {} for m in motives}
    cooc = {m["id"]: {} for m in motives}

    curated_arcs = [
        # Nutcracker suite flow
        ("tchaik-nut-overture", "tchaik-nut-march", 4.8),
        ("tchaik-nut-march", "tchaik-nut-sugarplum", 4.8),
        ("tchaik-nut-sugarplum", "tchaik-nut-trepak", 4.6),
        ("tchaik-nut-trepak", "tchaik-nut-arabian", 4.4),
        ("tchaik-nut-arabian", "tchaik-nut-chinese", 4.4),
        ("tchaik-nut-chinese", "tchaik-nut-mirlitons", 4.8),
        ("tchaik-nut-mirlitons", "tchaik-nut-flowers", 4.6),
        ("tchaik-nut-flowers", "tchaik-nut-pasdedeux", 4.8),
        ("tchaik-nut-snowflakes", "tchaik-nut-flowers", 4.6),
        # Swan Lake flow
        ("tchaik-swan-theme", "tchaik-swan-waltz", 4.6),
        ("tchaik-swan-waltz", "tchaik-swan-cygnets", 4.6),
        ("tchaik-swan-cygnets", "tchaik-swan-odette", 4.4),
        ("tchaik-swan-czardas", "tchaik-swan-neapolitan", 4.6),
        ("tchaik-swan-blackswan", "tchaik-swan-apotheosis", 5.0),
        ("tchaik-swan-theme", "tchaik-swan-apotheosis", 4.8),
        # Sleeping Beauty flow
        ("tchaik-beauty-carabosse", "tchaik-beauty-lilac", 4.8),
        ("tchaik-beauty-lilac", "tchaik-beauty-waltz", 4.8),
        ("tchaik-beauty-waltz", "tchaik-beauty-rose", 4.6),
        ("tchaik-beauty-rose", "tchaik-beauty-panorama", 4.6),
        ("tchaik-beauty-panorama", "tchaik-beauty-bluebird", 4.5),
        # Symphonies & Concertos
        ("tchaik-sym4-fate", "tchaik-sym4-andantino", 4.6),
        ("tchaik-sym4-pizz", "tchaik-sym4-finale", 4.8),
        ("tchaik-sym5-fate", "tchaik-sym5-horn", 4.8),
        ("tchaik-sym5-horn", "tchaik-sym5-waltz", 4.6),
        ("tchaik-sym5-waltz", "tchaik-sym5-finale", 4.8),
        ("tchaik-sym6-opening", "tchaik-sym6-love", 4.8),
        ("tchaik-sym6-love", "tchaik-sym6-adagio", 4.6),
        ("tchaik-rj-friar", "tchaik-rj-love", 5.0),
        ("tchaik-serenade-pezzo", "tchaik-serenade-waltz", 4.8),
        ("tchaik-serenade-waltz", "tchaik-serenade-elegy", 4.6),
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
                tw += 2.0
            elif same_meter:
                tw += 1.2
            elif tw == 0.0 and mood_diff < 0.22:
                tw += 0.30
            if tw > 0:
                tw += max(0.0, 0.9 - mood_diff * 1.8)
                trans_scored.append((tw, b["id"]))

            # Strictly meter-matched simultaneous layering (waltzes with waltzes, marches with marches)
            if same_meter:
                cw = 1.6 if same_ts else 1.0
                if same_work:
                    cw += 1.8
                elif same_fam:
                    cw += 1.1
                if 0.5 <= dens_diff <= 3.2:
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
        "ballets": [m["id"] for m in motives if m["family"] in ("nutcracker", "swan", "beauty")],
        "nutcracker": [m["id"] for m in motives if m["family"] == "nutcracker"],
        "waltzes": [m["id"] for m in motives if m["_waltz"]],
        "symphonies": [m["id"] for m in motives if m["family"] in ("symphonies", "concertos")],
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
    motives = build_tchaikovsky_motives()
    transitions = build_transitions(motives)
    for m in motives:
        m.pop("_waltz", None)

    pack = {
        "id": "tchaikovsky",
        "title": "Endless Tchaikovsky",
        "tagline": "Ballets, waltzes, and Russian symphonic drama—in perpetual motion",
        "composer": "Pyotr Ilyich Tchaikovsky",
        "benchmarkHours": 10,
        "benchmarkLabel": "of the ballets & symphonies",
        "pedalLabel": "Orchestral Pedal",
        "initialPitch": 2,
        "motivesUrl": "./data/packs/tchaikovsky/motives.json",
        "transitionsUrl": "./data/packs/tchaikovsky/transitions.json",
        "defaults": {
            "palette": "bayreuth",
            "pedalEnabled": False,
            "modulationMode": "wagnerian",
            "transitionStyle": "dovetail",
            "mixMode": "depth",
            "journeyMode": "markov",
        },
        "families": [
            {"id": "nutcracker", "label": "The Nutcracker", "color": "#d4a84f"},
            {"id": "swan", "label": "Swan Lake", "color": "#5b8c8e"},
            {"id": "beauty", "label": "Sleeping Beauty", "color": "#9b7cb8"},
            {"id": "symphonies", "label": "Symphonies 4–6", "color": "#a84239"},
            {"id": "concertos", "label": "Overtures & Concertos", "color": "#c86d44"},
        ],
        "journeys": [
            {"id": "markov", "label": "Full Tchaikovsky Markov"},
            {"id": "ballets", "label": "The Three Ballets (30)"},
            {"id": "nutcracker", "label": "The Nutcracker"},
            {"id": "waltzes", "label": "Imperial Waltzes & Dances"},
            {"id": "symphonies", "label": "Symphonies & Overtures"},
            {"id": "free", "label": "Free Atmosphere"},
        ],
        "openers": {
            "default": ["tchaik-nut-sugarplum", "tchaik-swan-theme", "tchaik-beauty-waltz", "tchaik-rj-love", "tchaik-serenade-waltz"],
            "ballets": ["tchaik-nut-sugarplum", "tchaik-swan-theme", "tchaik-beauty-lilac", "tchaik-beauty-panorama"],
            "nutcracker": ["tchaik-nut-overture", "tchaik-nut-sugarplum", "tchaik-nut-flowers"],
            "waltzes": ["tchaik-nut-flowers", "tchaik-swan-waltz", "tchaik-beauty-waltz", "tchaik-serenade-waltz"],
            "symphonies": ["tchaik-sym5-horn", "tchaik-rj-love", "tchaik-pc1-opening", "tchaik-sym6-love"],
        },
    }

    PACK_DIR.mkdir(parents=True, exist_ok=True)
    (PACK_DIR / "pack.json").write_text(json.dumps(pack, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (PACK_DIR / "motives.json").write_text(json.dumps(motives, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (PACK_DIR / "transitions.json").write_text(json.dumps(transitions, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    idx = json.loads(PACKS_INDEX.read_text(encoding="utf-8"))
    entry = {"id": "tchaikovsky", "name": f"Tchaikovsky · Ballets & Symphonies ({len(motives)})", "path": "./data/packs/tchaikovsky/pack.json"}
    existing_i = next((i for i, e in enumerate(idx) if e["id"] == "tchaikovsky"), None)
    if existing_i is not None:
        idx[existing_i] = entry
    else:
        idx.append(entry)
    PACKS_INDEX.write_text(json.dumps(idx, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    inner = sum(1 for m in motives if m.get("ring") == "inner")
    print(f"Built Tchaikovsky pack: {len(motives)} motifs ({inner} inner, {len(motives)-inner} outer), {transitions['stats']['uniqueTransitions']} transitions")


if __name__ == "__main__":
    main()
