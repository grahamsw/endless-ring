#!/usr/bin/env python3
"""
Builds the 56-motif Endless Impressionism (Debussy & Ravel) pack
(all US public domain: Debussy d. 1918; Ravel works 1899–1928 incl. Boléro 1928):
  - Debussy Orchestral & Stage   — 14 motifs (Faune, La Mer, Nocturnes, Pelléas, Ibéria)
  - Debussy Piano & Chamber      — 16 motifs (Clair de Lune, Sunken Cathedral, Voiles, Arabesque, Reflets, Pagodes, Syrinx...)
  - Ravel Orchestral & Ballet    — 14 motifs (Daphnis et Chloé, Pavane, Boléro, La Valse, Ma mère l'Oye, Rapsodie espagnole...)
  - Ravel Piano & Chamber        — 12 motifs (Jeux d'eau, Ondine, Le Gibet, Le Tombeau de Couperin, Miroirs, Quartet...)

Outputs:
  - public/data/packs/impressionism/pack.json
  - public/data/packs/impressionism/motives.json
  - public/data/packs/impressionism/transitions.json
  - registers impressionism in public/data/packs/index.json
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK_DIR = ROOT / "public" / "data" / "packs" / "impressionism"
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
    composer_tag: str = "debussy",
    is_water: bool = False,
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
        "source": composer_tag,
        "ring": ring,
        "rhythmicDensity": round(total_events / total_beats, 2),
        "_composer": composer_tag,
        "_water": is_water,
    }


def build_impressionism_motives():
    return [
        # =====================================================================
        # DEBUSSY — ORCHESTRAL & STAGE (14 motifs)
        # =====================================================================
        make_motif(
            id="deb-faune-flute", exNumber="Faune I", name="Afternoon of a Faun (Flute Solo)",
            opera="Prélude à l'après-midi d'un faune", family="debussy_orch", mood=0.20,
            defaultInstrument="woodwinds", key="E major", transpose=4, bpm=56, timeSignature=[9, 8],
            description="The languid chromatic C♯–G tritone flute arabesque that launched modern music.",
            parts_spec=[
                [("C#5", 1.5), ("B4", 0.33), ("A#4", 0.33), ("B4", 0.34), ("A4", 0.33), ("G#4", 0.33), ("G4", 0.34),
                 ("G#4", 0.5), ("A#4", 0.5), ("C#5", 1.5), ("G4", 1.5), ("G#4", 1.5)],
            ],
            ring="inner", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-faune-harp", exNumber="Faune II", name="Faun: Sunlit Harp Glissando",
            opera="Prélude à l'après-midi d'un faune", family="debussy_orch", mood=0.16,
            defaultInstrument="harp", key="E major", transpose=4, bpm=58, timeSignature=[9, 8],
            description="Warm, shimmering harp and horn wash answering the solo flute.",
            parts_spec=[
                [("E3", 0.25), ("G#3", 0.25), ("B3", 0.25), ("D4", 0.25), ("F#4", 0.25), ("A#4", 0.25),
                 ("B4", 1.5), ("G#4", 1.5), ("E4", 1.5)],
                [(["E2", "B2"], 3.0), (["A2", "E3"], 3.0)],
            ],
            ring="outer", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-faune-swell", exNumber="Faune III", name="Faun: D♭ Major Summer Swell",
            opera="Prélude à l'après-midi d'un faune", family="debussy_orch", mood=0.28,
            defaultInstrument="strings", key="Db major", transpose=1, bpm=60, timeSignature=[4, 4],
            description="Lush, glowing D♭-major woodwind and string ecstasy at the heart of the poem.",
            parts_spec=[
                [("Ab4", 1.0), ("Bb4", 1.0), ("Db5", 2.0), ("C5", 1.0), ("Bb4", 1.0), ("Ab4", 2.0)],
                [(["Db3", "Ab3", "F4"], 4.0), (["Gb2", "Db3", "Bb3"], 4.0)],
            ],
            ring="outer", composer_tag="debussy",
        ),
        make_motif(
            id="deb-mer-dawn", exNumber="La Mer I", name="La Mer: From Dawn to Noon on the Sea",
            opera="La Mer", family="debussy_orch", mood=0.24,
            defaultInstrument="strings", key="Db major", transpose=1, bpm=56, timeSignature=[6, 8],
            description="Slowly brightening ocean swell rising from deep basses through pentatonic winds.",
            parts_spec=[
                [("Ab3", 1.5), ("Bb3", 1.5), ("Db4", 1.5), ("Eb4", 1.5),
                 ("F4", 1.5), ("Ab4", 1.5), ("Gb4", 1.5), ("F4", 1.5)],
                [(["Db2", "Ab2"], 6.0), (["Gb2", "Db3"], 6.0)],
            ],
            ring="inner", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-mer-waves", exNumber="La Mer II", name="La Mer: Play of the Waves",
            opera="La Mer", family="debussy_orch", mood=0.46,
            defaultInstrument="harp", key="E major", transpose=4, bpm=114, timeSignature=[3, 4],
            description="Sparkling, cresting harp and flute spray dancing across sunlit swells.",
            parts_spec=[
                [("E4", 0.5), ("F#4", 0.5), ("G#4", 0.5), ("B4", 0.5), ("C#5", 0.5), ("E5", 0.5),
                 ("D#5", 0.5), ("C#5", 0.5), ("B4", 0.5), ("G#4", 1.5)],
                [(["E3", "B3"], 3.0), (["C#3", "G#3"], 3.0)],
            ],
            ring="inner", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-mer-wind", exNumber="La Mer III", name="La Mer: Dialogue of Wind and Sea",
            opera="La Mer", family="debussy_orch", mood=0.76,
            defaultInstrument="brass", key="C# minor", transpose=1, bpm=96, timeSignature=[4, 4],
            description="Surging brass sea-chorale cresting over roaring low-string breakers.",
            parts_spec=[
                [(["C#3", "G#3", "E4"], 1.5), (["D#3", "A3", "F#4"], 0.5), (["E3", "B3", "G#4"], 2.0),
                 (["F#3", "C#4", "A4"], 1.5), (["E3", "B3", "G#4"], 0.5), (["C#3", "G#3", "E4"], 2.0)],
            ],
            ring="outer", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-nuages", exNumber="Noct. I", name="Nuages (Drifting Clouds)",
            opera="Nocturnes", family="debussy_orch", mood=0.18,
            defaultInstrument="woodwinds", key="B minor", transpose=11, bpm=52, timeSignature=[6, 4],
            description="Grey parallel-fifth clouds drifting beneath a solitary English-horn sigh.",
            parts_spec=[
                [(["B3", "F#4"], 2.0), (["A3", "E4"], 2.0), (["B3", "F#4"], 2.0),
                 (["G3", "D4"], 2.0), (["F#3", "C#4"], 2.0), (["B3", "F#4"], 2.0)],
            ],
            ring="inner", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-fetes", exNumber="Noct. II", name="Fêtes (Distant Procession)",
            opera="Nocturnes", family="debussy_orch", mood=0.66,
            defaultInstrument="brass", key="F major", transpose=5, bpm=126, timeSignature=[6, 8],
            description="Distant muted trumpets marching out of a glittering nocturnal festival.",
            parts_spec=[
                [("C5", 0.5), ("C5", 0.5), ("C5", 0.5), ("D5", 0.5), ("E5", 0.5), ("C5", 0.5),
                 ("F5", 1.0), ("E5", 0.5), ("D5", 1.5)],
                [("F3", 1.5), ("C3", 1.5), ("F3", 1.5), ("C3", 1.5)],
            ],
            ring="outer", composer_tag="debussy",
        ),
        make_motif(
            id="deb-sirenes", exNumber="Noct. III", name="Sirènes (Moonlit Sea)",
            opera="Nocturnes", family="debussy_orch", mood=0.22,
            defaultInstrument="strings", key="B major", transpose=11, bpm=58, timeSignature=[4, 4],
            description="Wordless, hypnotic siren call undulating over moonlit waves.",
            parts_spec=[
                [("F#4", 1.5), ("G#4", 0.5), ("A#4", 1.0), ("B4", 1.0),
                 ("A#4", 1.0), ("G#4", 1.0), ("F#4", 2.0)],
                [(["B2", "F#3", "D#4"], 4.0), (["E2", "B2", "G#3"], 4.0)],
            ],
            ring="outer", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-pelleas-forest", exNumber="Pell. I", name="Pelléas: The Forest",
            opera="Pelléas et Mélisande", family="debussy_orch", mood=0.34,
            defaultInstrument="strings", key="D minor", transpose=2, bpm=52, timeSignature=[4, 4],
            description="Ancient, modal Dorian forest chords opening Debussy's only completed opera.",
            parts_spec=[
                [(["D3", "A3", "D4"], 2.0), (["C3", "G3", "C4"], 2.0),
                 (["D3", "A3", "F4"], 2.0), (["A2", "E3", "C4"], 2.0)],
            ],
            ring="outer", composer_tag="debussy",
        ),
        make_motif(
            id="deb-pelleas-melisande", exNumber="Pell. II", name="Mélisande's Motif",
            opera="Pelléas et Mélisande", family="debussy_orch", mood=0.20,
            defaultInstrument="woodwinds", key="E minor", transpose=4, bpm=56, timeSignature=[4, 4],
            description="Fragile, haunting oboe sigh characterizing the mysterious Mélisande.",
            parts_spec=[
                [("G4", 1.0), ("A4", 0.5), ("B4", 1.5), ("A4", 0.5), ("G4", 0.5),
                 ("E4", 2.0), ("D4", 2.0)],
                [(["E3", "B3"], 4.0), (["C3", "G3"], 4.0)],
            ],
            ring="outer", composer_tag="debussy",
        ),
        make_motif(
            id="deb-pelleas-golaud", exNumber="Pell. III", name="Golaud's Shadow",
            opera="Pelléas et Mélisande", family="debussy_orch", mood=0.68,
            defaultInstrument="brass", key="C minor", transpose=0, bpm=64, timeSignature=[4, 4],
            description="Brooding low-horn and cello motif of Golaud's darkened jealousy.",
            parts_spec=[
                [("C3", 1.5), ("Eb3", 0.5), ("G3", 1.0), ("Ab3", 1.0),
                 ("G3", 1.0), ("F#3", 1.0), ("C3", 2.0)],
                [(["C2", "G2"], 4.0), (["Ab1", "Eb2"], 4.0)],
            ],
            ring="outer", composer_tag="debussy",
        ),
        make_motif(
            id="deb-iberia", exNumber="Ibéria", name="Ibéria: Parfums de la nuit",
            opera="Images pour orchestre", family="debussy_orch", mood=0.26,
            defaultInstrument="woodwinds", key="F# major", transpose=6, bpm=62, timeSignature=[3, 4],
            description="Sultry Andalusian night fragrance drifting over distant chimes.",
            parts_spec=[
                [("C#5", 1.5), ("D5", 0.5), ("C#5", 1.0), ("A#4", 1.0), ("B4", 1.0), ("C#5", 1.0)],
                [(["F#2", "C#3"], 3.0), (["G2", "D3"], 3.0)],
            ],
            ring="outer", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-danse-sacree", exNumber="Danse", name="Danse Sacrée (Harp & Strings)",
            opera="Danses sacrée et profane", family="debussy_orch", mood=0.28,
            defaultInstrument="harp", key="D minor", transpose=2, bpm=64, timeSignature=[3, 4],
            description="Ceremonial modal harp dance floating through antique Dorian harmonies.",
            parts_spec=[
                [(["D3", "A3", "F4"], 1.0), (["C3", "G3", "E4"], 1.0), (["D3", "A3", "F4"], 1.0),
                 (["E3", "B3", "G4"], 1.0), (["D3", "A3", "F4"], 2.0)],
            ],
            ring="outer", composer_tag="debussy",
        ),

        # =====================================================================
        # DEBUSSY — PIANO & CHAMBER (16 motifs)
        # =====================================================================
        make_motif(
            id="deb-clair-de-lune", exNumber="Berg. III", name="Clair de Lune",
            opera="Suite bergamasque", family="debussy_piano", mood=0.14,
            defaultInstrument="harp", key="Db major", transpose=1, bpm=52, timeSignature=[9, 8],
            description="Silver moonlight descending in luminous thirds over a velvet D♭-major night.",
            parts_spec=[
                [(None, 1.0), (["F5", "Ab5"], 1.5), (["Db5", "F5"], 1.5), (["C5", "Eb5"], 0.5), (["Db5", "F5"], 0.5), (["C5", "Eb5"], 2.0),
                 (["Bb4", "Db5"], 0.5), (["C5", "Eb5"], 0.5), (["Bb4", "Db5"], 1.5)],
                [(["Db3", "F3"], 4.5), (["Gb2", "Eb3"], 4.5)],
            ],
            ring="inner", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-arabesque1", exNumber="Arab. I", name="Arabesque No. 1",
            opera="Deux Arabesques", family="debussy_piano", mood=0.18,
            defaultInstrument="harp", key="E major", transpose=4, bpm=76, timeSignature=[4, 4],
            description="Flowing triplet ribbons arching gracefully over warm E-major chords.",
            parts_spec=[
                [("E4", 0.33), ("G#4", 0.33), ("B4", 0.34), ("E5", 0.33), ("C#5", 0.33), ("B4", 0.34),
                 ("G#4", 0.33), ("A4", 0.33), ("F#4", 0.34), ("G#4", 1.0), ("E4", 1.0)],
                [(["E3", "B3"], 2.0), (["A2", "E3"], 2.0), (["E3", "B3"], 1.0)],
            ],
            ring="inner", composer_tag="debussy",
        ),
        make_motif(
            id="deb-reverie", exNumber="Rêv.", name="Rêverie",
            opera="Rêverie", family="debussy_piano", mood=0.16,
            defaultInstrument="strings", key="F major", transpose=5, bpm=60, timeSignature=[4, 4],
            description="Gently swaying dream melody rocking over open-fifth F-major arpeggios.",
            parts_spec=[
                [("C5", 1.5), ("A4", 0.5), ("G4", 1.0), ("F4", 1.0),
                 ("G4", 1.5), ("A4", 0.5), ("C5", 2.0)],
                [("F3", 0.5), ("C4", 0.5), ("A3", 0.5), ("C4", 0.5), ("G3", 0.5), ("C4", 0.5), ("A3", 0.5), ("C4", 0.5),
                 ("F3", 2.0), ("C3", 2.0)],
            ],
            ring="inner", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-cathedrale", exNumber="Prél. I.10", name="La Cathédrale Engloutie (Sunken Cathedral)",
            opera="Préludes Book I", family="debussy_piano", mood=0.30,
            defaultInstrument="brass", key="C major", transpose=0, bpm=50, timeSignature=[6, 4],
            description="Massive parallel organum fifths rising slowly out of the Breton sea mist.",
            parts_spec=[
                [(["G2", "D3", "G3", "D4"], 2.0), (["A2", "E3", "A3", "E4"], 2.0),
                 (["B2", "F#3", "B3", "F#4"], 2.0), (["C3", "G3", "C4", "G4"], 4.0), (["G2", "D3", "G3"], 2.0)],
            ],
            ring="inner", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-voiles", exNumber="Prél. I.2", name="Voiles (Whole-Tone Sails)",
            opera="Préludes Book I", family="debussy_piano", mood=0.22,
            defaultInstrument="woodwinds", key="Bb major", transpose=10, bpm=58, timeSignature=[2, 4],
            description="Weightless whole-tone thirds drifting lazily over a low B♭ pedal.",
            parts_spec=[
                [(["Ab4", "C5"], 0.5), (["Gb4", "Bb4"], 0.5), (["E4", "Ab4"], 0.5), (["D4", "Gb4"], 0.5),
                 (["C4", "E4"], 1.0), (["D4", "Gb4"], 1.0)],
                [("Bb1", 2.0), ("Bb1", 2.0)],
            ],
            ring="inner", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-fille", exNumber="Prél. I.8", name="La Fille aux Cheveux de Lin",
            opera="Préludes Book I", family="debussy_piano", mood=0.16,
            defaultInstrument="woodwinds", key="Gb major", transpose=6, bpm=58, timeSignature=[3, 4],
            description="Pure pentatonic innocence—the Girl with the Flaxen Hair.",
            parts_spec=[
                [("Db5", 1.0), ("Bb4", 0.5), ("Gb4", 0.5), ("Eb4", 1.0),
                 ("Gb4", 0.5), ("Bb4", 0.5), ("Db5", 1.0), ("Eb5", 1.0)],
                [(["Gb3", "Db4"], 3.0), (["Eb3", "Bb3"], 3.0)],
            ],
            ring="inner", composer_tag="debussy",
        ),
        make_motif(
            id="deb-neige", exNumber="Prél. I.6", name="Des Pas sur la Neige (Footsteps in Snow)",
            opera="Préludes Book I", family="debussy_piano", mood=0.38,
            defaultInstrument="strings", key="D minor", transpose=2, bpm=48, timeSignature=[4, 4],
            description="Sparse, halting two-note ostinato leaving lonely footprints across white silence.",
            parts_spec=[
                [("D4", 0.5), ("E4", 1.5), ("E4", 0.5), ("F4", 1.5),
                 ("D4", 0.5), ("E4", 1.5), ("A4", 2.0)],
                [("D3", 4.0), ("G2", 4.0)],
            ],
            ring="outer", composer_tag="debussy",
        ),
        make_motif(
            id="deb-vent-ouest", exNumber="Prél. I.7", name="Ce qu'a vu le Vent d'Ouest",
            opera="Préludes Book I", family="debussy_piano", mood=0.84,
            defaultInstrument="brass", key="F# minor", transpose=6, bpm=124, timeSignature=[4, 4],
            description="Tempestuous Atlantic gusts whipping up thunderous whole-tone chords.",
            parts_spec=[
                [(["F#2", "C#3", "F#3", "A#3", "E4"], 1.0), ("G#4", 0.5), ("F#4", 0.5),
                 (["F#2", "C#3", "G3", "C4", "E4"], 2.0), (["F#2", "C#3", "F#3"], 4.0)],
            ],
            ring="outer", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-reflets", exNumber="Img. I.1", name="Reflets dans l'Eau",
            opera="Images Book I", family="debussy_piano", mood=0.18,
            defaultInstrument="harp", key="Db major", transpose=1, bpm=56, timeSignature=[4, 4],
            description="Three-note bell motif shimmering across rippling water reflections.",
            parts_spec=[
                [("Ab4", 1.0), ("F4", 1.0), ("Eb4", 2.0),
                 ("Ab4", 0.5), ("Bb4", 0.5), ("Db5", 1.0), ("Ab4", 2.0)],
                [(["Db3", "Ab3"], 4.0), (["Gb2", "Db3"], 4.0)],
            ],
            ring="inner", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-pagodes", exNumber="Est. I", name="Pagodes (Javanese Gamelan)",
            opera="Estampes", family="debussy_piano", mood=0.24,
            defaultInstrument="harp", key="B major", transpose=11, bpm=68, timeSignature=[4, 4],
            description="Pentatonic gong resonances inspired by the Javanese gamelan at the 1889 Paris Exposition.",
            parts_spec=[
                [("F#4", 1.0), ("G#4", 0.5), ("B4", 0.5), ("C#5", 1.0), ("D#5", 1.0),
                 ("C#5", 0.5), ("B4", 0.5), ("G#4", 1.0), ("F#4", 2.0)],
                [(["B1", "F#2"], 4.0), (["B1", "F#2", "C#3"], 4.0)],
            ],
            ring="outer", composer_tag="debussy",
        ),
        make_motif(
            id="deb-jardins", exNumber="Est. III", name="Jardins sous la Pluie",
            opera="Estampes", family="debussy_piano", mood=0.58,
            defaultInstrument="harp", key="E minor", transpose=4, bpm=132, timeSignature=[2, 4],
            description="Pattering raindrops sparkling over French nursery tunes.",
            parts_spec=[
                [("B4", 0.25), ("G4", 0.25), ("E4", 0.25), ("G4", 0.25), ("B4", 0.25), ("A4", 0.25), ("G4", 0.25), ("F#4", 0.25),
                 ("E4", 0.25), ("G4", 0.25), ("B4", 0.25), ("E5", 0.25), ("B4", 1.0)],
                [("E3", 1.0), ("B2", 1.0), ("E3", 2.0)],
            ],
            ring="outer", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-isle-joyeuse", exNumber="L'Isle", name="L'Isle Joyeuse (Exuberant Trill)",
            opera="L'Isle joyeuse", family="debussy_piano", mood=0.68,
            defaultInstrument="brass", key="A major", transpose=9, bpm=122, timeSignature=[4, 4],
            description="Lydian island sunshine bursting into a triumphant A-major fanfare.",
            parts_spec=[
                [("A4", 0.5), ("B4", 0.5), ("C#5", 0.5), ("D#5", 0.5), ("E5", 1.0), ("C#5", 1.0),
                 ("D#5", 0.5), ("E5", 0.5), ("F#5", 1.0), ("A5", 2.0)],
                [(["A2", "E3"], 4.0), (["E2", "B2"], 2.0), (["A2", "E3"], 2.0)],
            ],
            ring="outer", composer_tag="debussy", is_water=True,
        ),
        make_motif(
            id="deb-cakewalk", exNumber="Child. VI", name="Golliwogg's Cakewalk",
            opera="Children's Corner", family="debussy_piano", mood=0.56,
            defaultInstrument="woodwinds", key="Eb major", transpose=3, bpm=116, timeSignature=[2, 4],
            description="Witty ragtime syncopation winking playfully at Wagner's Tristan chord.",
            parts_spec=[
                [("G4", 0.25), ("Bb4", 0.5), ("G4", 0.25), ("Eb4", 0.5), ("F4", 0.5),
                 ("G4", 0.25), ("Bb4", 0.5), ("C5", 0.25), ("Bb4", 1.0)],
                [("Eb3", 0.5), ("Bb3", 0.5), ("Eb3", 0.5), ("Bb3", 0.5), ("Ab2", 0.5), ("Bb2", 0.5), ("Eb3", 1.0)],
            ],
            ring="outer", composer_tag="debussy",
        ),
        make_motif(
            id="deb-shepherd", exNumber="Child. V", name="The Little Shepherd",
            opera="Children's Corner", family="debussy_piano", mood=0.20,
            defaultInstrument="woodwinds", key="A major", transpose=9, bpm=60, timeSignature=[4, 4],
            description="Pastoral piping reed solo echoing across a quiet afternoon hill.",
            parts_spec=[
                [("C#5", 1.0), ("E5", 0.5), ("D5", 0.5), ("B4", 1.0), ("A4", 1.0),
                 ("F#4", 1.0), ("A4", 1.0), ("E4", 2.0)],
            ],
            ring="outer", composer_tag="debussy",
        ),
        make_motif(
            id="deb-syrinx", exNumber="Syrinx", name="Syrinx (Solo Flute)",
            opera="Syrinx", family="debussy_piano", mood=0.22,
            defaultInstrument="woodwinds", key="Bb minor", transpose=10, bpm=54, timeSignature=[3, 4],
            description="Pan's haunting, unaccompanied solo flute lament curving through twilight.",
            parts_spec=[
                [("Bb4", 1.0), ("A4", 0.25), ("B4", 0.25), ("A4", 0.5), ("Ab4", 0.25), ("Bb4", 0.25), ("Ab4", 0.5),
                 ("Gb4", 1.0), ("F4", 1.0), ("Db4", 1.0)],
            ],
            ring="inner", composer_tag="debussy",
        ),
        make_motif(
            id="deb-quartet", exNumber="Op. 10", name="Debussy String Quartet Motto",
            opera="String Quartet in G minor", family="debussy_piano", mood=0.64,
            defaultInstrument="strings", key="G minor", transpose=7, bpm=118, timeSignature=[4, 4],
            description="Incisive Phrygian cyclic motto driving all four movements of the Quartet.",
            parts_spec=[
                [("G4", 1.0), ("Ab4", 0.5), ("G4", 0.5), ("F4", 1.0), ("Eb4", 1.0),
                 ("D4", 0.5), ("Eb4", 0.5), ("F4", 1.0), ("G4", 2.0)],
                [(["G2", "D3"], 4.0), (["Ab2", "Eb3"], 2.0), (["G2", "D3"], 2.0)],
            ],
            ring="outer", composer_tag="debussy",
        ),

        # =====================================================================
        # RAVEL — ORCHESTRAL & BALLET (14 motifs, all 1899–1928 US PD)
        # =====================================================================
        make_motif(
            id="rav-daphnis-daybreak", exNumber="Daph. I", name="Daphnis et Chloé: Lever du Jour (Daybreak)",
            opera="Daphnis et Chloé", family="ravel_orch", mood=0.22,
            defaultInstrument="strings", key="D major", transpose=2, bpm=58, timeSignature=[3, 4],
            description="Golden Mediterranean sunrise rising from low murmuring ripples into ecstatic strings.",
            parts_spec=[
                [("A3", 1.0), ("D4", 1.0), ("E4", 1.0), ("F#4", 1.5), ("G4", 0.5), ("A4", 1.0),
                 ("B4", 1.0), ("A4", 1.0), ("F#4", 1.0)],
                [("D2", 0.5), ("A2", 0.5), ("E3", 0.5), ("F#3", 0.5), ("A3", 0.5), ("F#3", 0.5),
                 ("D2", 0.5), ("A2", 0.5), ("E3", 0.5), ("F#3", 0.5), ("A3", 0.5), ("F#3", 0.5),
                 ("D2", 3.0)],
            ],
            ring="inner", composer_tag="ravel", is_water=True,
        ),
        make_motif(
            id="rav-daphnis-pantomime", exNumber="Daph. II", name="Daphnis: Pan & Syrinx Flute",
            opera="Daphnis et Chloé", family="ravel_orch", mood=0.26,
            defaultInstrument="woodwinds", key="F# minor", transpose=6, bpm=64, timeSignature=[3, 4],
            description="Spinning, sunlit solo flute melody weaving over hushed string harmonies.",
            parts_spec=[
                [("C#5", 1.0), ("E5", 0.5), ("D5", 0.5), ("C#5", 0.5), ("B4", 0.5),
                 ("A4", 1.0), ("B4", 1.0), ("C#5", 1.0)],
                [(["F#3", "C#4"], 3.0), (["B2", "F#3"], 3.0)],
            ],
            ring="outer", composer_tag="ravel",
        ),
        make_motif(
            id="rav-daphnis-bacchanale", exNumber="Daph. III", name="Daphnis: Danse Générale",
            opera="Daphnis et Chloé", family="ravel_orch", mood=0.88,
            defaultInstrument="brass", key="A major", transpose=9, bpm=136, timeSignature=[5, 4],
            description="Intoxicating, whirling 5/4 Bacchanale exploding in radiant Mediterranean brass.",
            parts_spec=[
                [("A4", 0.5), ("B4", 0.5), ("C#5", 0.5), ("E5", 0.5), ("F#5", 1.0), ("E5", 1.0), ("C#5", 1.0),
                 ("B4", 0.5), ("C#5", 0.5), ("E5", 1.0), ("A5", 3.0)],
                [("A2", 2.0), ("E2", 3.0), ("A2", 2.0), ("E2", 3.0)],
            ],
            ring="outer", composer_tag="ravel",
        ),
        make_motif(
            id="rav-pavane", exNumber="Pavane", name="Pavane pour une Infante Défunte",
            opera="Pavane pour une infante défunte", family="ravel_orch", mood=0.20,
            defaultInstrument="brass", key="G major", transpose=7, bpm=56, timeSignature=[4, 4],
            description="Noble, bittersweet French horn elegy evoking a Renaissance court dance.",
            parts_spec=[
                [("G4", 1.0), ("A4", 0.5), ("B4", 0.5), ("D5", 1.0), ("C5", 0.5), ("B4", 0.5),
                 ("A4", 1.0), ("G4", 0.5), ("F#4", 0.5), ("E4", 2.0)],
                [(["G3", "B3"], 2.0), (["E3", "B3"], 2.0), (["C3", "G3"], 2.0), (["D3", "A3"], 2.0)],
            ],
            ring="inner", composer_tag="ravel",
        ),
        make_motif(
            id="rav-bolero-a", exNumber="Boléro A", name="Boléro: Theme A (Flute)",
            opera="Boléro", family="ravel_orch", mood=0.44,
            defaultInstrument="woodwinds", key="C major", transpose=0, bpm=72, timeSignature=[3, 4],
            description="The hypnotic white-key Spanish melody spinning inexorably over a steady C pedal.",
            parts_spec=[
                [("C5", 1.5), ("B4", 0.25), ("C5", 0.25), ("D5", 0.25), ("C5", 0.25), ("B4", 0.25), ("A4", 0.25),
                 ("C5", 0.5), ("C5", 0.5), ("A4", 0.5), ("C5", 1.5)],
                [("C3", 1.0), ("G2", 1.0), ("C3", 1.0), ("G2", 1.0), ("C3", 1.0), ("G2", 1.0)],
            ],
            ring="inner", composer_tag="ravel",
        ),
        make_motif(
            id="rav-bolero-b", exNumber="Boléro B", name="Boléro: Theme B (Phrygian Sigh)",
            opera="Boléro", family="ravel_orch", mood=0.58,
            defaultInstrument="brass", key="C major", transpose=0, bpm=72, timeSignature=[3, 4],
            description="The sultry, flattened-second counter-theme winding down toward the bass.",
            parts_spec=[
                [("Bb4", 1.5), ("Ab4", 0.5), ("G4", 0.5), ("F4", 0.5),
                 ("Gb4", 1.0), ("F4", 0.5), ("Eb4", 0.5), ("Db4", 1.0)],
                [("C3", 1.0), ("G2", 1.0), ("C3", 1.0), ("G2", 1.0), ("C3", 1.0), ("G2", 1.0)],
            ],
            ring="outer", composer_tag="ravel",
        ),
        make_motif(
            id="rav-la-valse", exNumber="La Valse", name="La Valse (Whirling Shadow)",
            opera="La Valse", family="ravel_orch", mood=0.72,
            defaultInstrument="strings", key="D major", transpose=2, bpm=132, timeSignature=[3, 4],
            description="Swirling, feverish Viennese waltz emerging from dark orchestral mist.",
            parts_spec=[
                [("A4", 1.0), ("D5", 1.5), ("C#5", 0.5), ("D5", 1.0), ("F#5", 1.5), ("E5", 0.5),
                 ("D5", 1.0), ("B4", 1.0), ("A4", 1.0)],
                [("D2", 1.0), (["A2", "F#3"], 2.0), ("A2", 1.0), (["E3", "G3"], 2.0), ("D2", 3.0)],
            ],
            ring="inner", composer_tag="ravel",
        ),
        make_motif(
            id="rav-mother-pavane", exNumber="Mère I", name="Mother Goose: Pavane of Sleeping Beauty",
            opera="Ma mère l'Oye", family="ravel_orch", mood=0.14,
            defaultInstrument="woodwinds", key="A minor", transpose=9, bpm=52, timeSignature=[4, 4],
            description="Twenty bars of pure modal flute-and-horn perfection.",
            parts_spec=[
                [("A4", 1.0), ("G4", 1.0), ("F4", 1.0), ("E4", 1.0),
                 ("D4", 1.5), ("E4", 0.5), ("A4", 2.0)],
                [(["A2", "E3"], 4.0), (["F2", "C3"], 2.0), (["E2", "B2"], 2.0)],
            ],
            ring="inner", composer_tag="ravel",
        ),
        make_motif(
            id="rav-mother-pagodas", exNumber="Mère III", name="Empress of the Pagodas",
            opera="Ma mère l'Oye", family="ravel_orch", mood=0.40,
            defaultInstrument="harp", key="F# major", transpose=6, bpm=122, timeSignature=[2, 4],
            description="Glittering black-key pentatonic porcelain bells and celesta.",
            parts_spec=[
                [("C#5", 0.5), ("D#5", 0.5), ("F#5", 0.5), ("D#5", 0.5),
                 ("C#5", 0.5), ("A#4", 0.5), ("G#4", 1.0)],
                [(["F#3", "C#4"], 2.0), (["G#3", "D#4"], 2.0)],
            ],
            ring="outer", composer_tag="ravel",
        ),
        make_motif(
            id="rav-mother-garden", exNumber="Mère V", name="Le Jardin Féerique (The Fairy Garden)",
            opera="Ma mère l'Oye", family="ravel_orch", mood=0.16,
            defaultInstrument="strings", key="C major", transpose=0, bpm=54, timeSignature=[3, 4],
            description="Radiant, slowly blooming C-major string hymnal crowned with celesta and harp.",
            parts_spec=[
                [(["C3", "G3", "E4"], 2.0), (["D3", "A3", "F4"], 1.0),
                 (["E3", "B3", "G4"], 2.0), (["F3", "C4", "A4"], 1.0),
                 (["G3", "D4", "B4"], 2.0), (["C4", "G4", "E5"], 1.0)],
            ],
            ring="inner", composer_tag="ravel",
        ),
        make_motif(
            id="rav-rapsodie-nuit", exNumber="Raps. I", name="Rapsodie Espagnole: Prélude à la Nuit",
            opera="Rapsodie espagnole", family="ravel_orch", mood=0.28,
            defaultInstrument="strings", key="A minor", transpose=9, bpm=56, timeSignature=[3, 4],
            description="Hypnotic four-note descending night motif (F–E–D–C♯) drifting through warm Spanish twilight.",
            parts_spec=[
                [("F4", 0.75), ("E4", 0.75), ("D4", 0.75), ("C#4", 0.75),
                 ("F4", 0.75), ("E4", 0.75), ("D4", 0.75), ("C#4", 0.75)],
                [(["A2", "E3"], 3.0), (["A2", "E3"], 3.0)],
            ],
            ring="outer", composer_tag="ravel", is_water=True,
        ),
        make_motif(
            id="rav-habanera", exNumber="Raps. III", name="Ravel: Habanera",
            opera="Rapsodie espagnole", family="ravel_orch", mood=0.42,
            defaultInstrument="woodwinds", key="F# minor", transpose=6, bpm=68, timeSignature=[2, 4],
            description="Languorous swaying Spanish dance over a pulsing C♯ pedal.",
            parts_spec=[
                [("C#4", 0.75), ("D4", 0.25), ("C#4", 0.5), ("B3", 0.5),
                 ("A3", 0.75), ("G#3", 0.25), ("F#3", 1.0)],
                [("C#3", 0.75), ("G#3", 0.25), ("C#3", 0.5), ("G#3", 0.5),
                 ("C#3", 0.75), ("G#3", 0.25), ("C#3", 1.0)],
            ],
            ring="outer", composer_tag="ravel",
        ),
        make_motif(
            id="rav-alborada", exNumber="Albor.", name="Alborada del Gracioso",
            opera="Miroirs (Orchestrated)", family="ravel_orch", mood=0.68,
            defaultInstrument="harp", key="D minor", transpose=2, bpm=128, timeSignature=[6, 8],
            description="Strumming Spanish guitar bursts and crisp jester fanfares.",
            parts_spec=[
                [(["D3", "A3", "F4"], 0.5), (["E3", "Bb3", "G4"], 0.5), (["D3", "A3", "F4"], 0.5),
                 ("A4", 0.5), ("G4", 0.5), ("F4", 0.5), ("E4", 1.5), ("D4", 1.5)],
            ],
            ring="outer", composer_tag="ravel",
        ),
        make_motif(
            id="rav-intro-allegro", exNumber="Intro.", name="Introduction & Allegro (Harp Septet)",
            opera="Introduction and Allegro", family="ravel_orch", mood=0.24,
            defaultInstrument="harp", key="Gb major", transpose=6, bpm=66, timeSignature=[4, 4],
            description="Luminous flute-and-clarinet thirds floating over liquid harp arpeggios.",
            parts_spec=[
                [(["Db5", "F5"], 1.5), (["Eb5", "Gb5"], 0.5), (["F5", "Ab5"], 2.0),
                 (["Eb5", "Gb5"], 1.0), (["Db5", "F5"], 1.0), (["Bb4", "Db5"], 2.0)],
                [("Gb2", 0.5), ("Db3", 0.5), ("Gb3", 0.5), ("Bb3", 0.5), ("Db4", 0.5), ("Bb3", 0.5), ("Gb3", 1.0),
                 ("Eb2", 0.5), ("Bb2", 0.5), ("Eb3", 0.5), ("Gb3", 0.5), ("Bb3", 2.0)],
            ],
            ring="inner", composer_tag="ravel", is_water=True,
        ),

        # =====================================================================
        # RAVEL — PIANO & CHAMBER (12 motifs)
        # =====================================================================
        make_motif(
            id="rav-jeux-deau", exNumber="Jeux", name="Jeux d'Eau (Fountains)",
            opera="Jeux d'eau", family="ravel_piano", mood=0.22,
            defaultInstrument="harp", key="E major", transpose=4, bpm=86, timeSignature=[4, 4],
            description="Sparkling major-seventh water jets inspired by the laughing river god.",
            parts_spec=[
                [("E4", 0.25), ("G#4", 0.25), ("B4", 0.25), ("D#5", 0.25), ("E5", 0.25), ("D#5", 0.25), ("B4", 0.25), ("G#4", 0.25),
                 ("F#4", 0.25), ("A4", 0.25), ("C#5", 0.25), ("E5", 0.25), ("G#5", 1.0)],
                [(["E3", "B3"], 2.0), (["A2", "E3"], 2.0)],
            ],
            ring="inner", composer_tag="ravel", is_water=True,
        ),
        make_motif(
            id="rav-ondine", exNumber="Gasp. I", name="Ondine (Water Sprite)",
            opera="Gaspard de la nuit", family="ravel_piano", mood=0.24,
            defaultInstrument="harp", key="C# major", transpose=1, bpm=64, timeSignature=[4, 4],
            description="Shimmering C♯-major mist beneath Ondine's seductive crystalline song.",
            parts_spec=[
                [("G#4", 1.0), ("A#4", 0.5), ("G#4", 0.5), ("F#4", 1.0), ("E#4", 1.0),
                 ("G#4", 1.5), ("B#4", 0.5), ("C#5", 2.0)],
                [(["C#3", "G#3", "E#4"], 4.0), (["F#2", "C#3", "A#3"], 4.0)],
            ],
            ring="inner", composer_tag="ravel", is_water=True,
        ),
        make_motif(
            id="rav-gibet", exNumber="Gasp. II", name="Le Gibet (Tolling B♭ Bell)",
            opera="Gaspard de la nuit", family="ravel_piano", mood=0.62,
            defaultInstrument="harp", key="Eb minor", transpose=3, bpm=48, timeSignature=[4, 4],
            description="A single relentless B♭ bell tolling across eerie crimson twilight chords.",
            parts_spec=[
                [("Bb4", 0.5), ("Bb4", 1.5), ("Bb4", 0.5), ("Bb4", 1.5),
                 ("Bb4", 0.5), ("Bb4", 1.5), ("Bb4", 0.5), ("Bb4", 1.5)],
                [(["Eb2", "Bb2", "Gb3", "Db4"], 4.0), (["Cb2", "Gb2", "Eb3", "Ab3"], 4.0)],
            ],
            ring="outer", composer_tag="ravel",
        ),
        make_motif(
            id="rav-tombeau-prelude", exNumber="Tomb. I", name="Le Tombeau de Couperin: Prélude",
            opera="Le Tombeau de Couperin", family="ravel_piano", mood=0.34,
            defaultInstrument="woodwinds", key="E minor", transpose=4, bpm=116, timeSignature=[12, 8],
            description="Quicksilver, bittersweet oboe-and-piano Baroque filigree in E minor.",
            parts_spec=[
                [("B4", 0.5), ("G4", 0.5), ("E4", 0.5), ("A4", 0.5), ("G4", 0.5), ("F#4", 0.5),
                 ("G4", 0.5), ("B4", 0.5), ("D5", 0.5), ("B4", 1.5)],
                [(["E3", "B3"], 3.0), (["A2", "E3"], 3.0)],
            ],
            ring="inner", composer_tag="ravel",
        ),
        make_motif(
            id="rav-tombeau-forlane", exNumber="Tomb. III", name="Le Tombeau: Forlane",
            opera="Le Tombeau de Couperin", family="ravel_piano", mood=0.40,
            defaultInstrument="woodwinds", key="E minor", transpose=4, bpm=96, timeSignature=[6, 8],
            description="Wry, jaunty Venetian dance colored with luminous major-seventh spice.",
            parts_spec=[
                [("B4", 1.0), ("G4", 0.5), ("D#5", 1.0), ("E5", 0.5),
                 ("B4", 1.0), ("G4", 0.5), ("F#4", 1.5)],
                [(["E3", "B3"], 3.0), (["C3", "G3"], 3.0)],
            ],
            ring="outer", composer_tag="ravel",
        ),
        make_motif(
            id="rav-tombeau-menuet", exNumber="Tomb. V", name="Le Tombeau: Menuet",
            opera="Le Tombeau de Couperin", family="ravel_piano", mood=0.22,
            defaultInstrument="woodwinds", key="G major", transpose=7, bpm=84, timeSignature=[3, 4],
            description="Poised, tender baroque minuet with a heartbreakingly pure oboe line.",
            parts_spec=[
                [("B4", 1.0), ("D5", 1.0), ("G5", 1.0), ("F#5", 1.0), ("E5", 1.0), ("D5", 1.0),
                 ("B4", 2.0), ("A4", 1.0)],
                [(["G3", "D4"], 3.0), (["E3", "B3"], 3.0), (["D3", "A3"], 3.0)],
            ],
            ring="outer", composer_tag="ravel",
        ),
        make_motif(
            id="rav-tombeau-rigaudon", exNumber="Tomb. IV", name="Le Tombeau: Rigaudon",
            opera="Le Tombeau de Couperin", family="ravel_piano", mood=0.58,
            defaultInstrument="brass", key="C major", transpose=0, bpm=126, timeSignature=[2, 4],
            description="Crisp, sunlit Provençal dance snapping with neoclassical joy.",
            parts_spec=[
                [(["C4", "E4", "G4"], 0.5), ("G4", 0.5), ("A4", 0.5), ("B4", 0.5),
                 ("C5", 0.5), ("G4", 0.5), ("E4", 1.0)],
                [("C3", 1.0), ("G2", 1.0), ("C3", 2.0)],
            ],
            ring="outer", composer_tag="ravel",
        ),
        make_motif(
            id="rav-sonatine", exNumber="Sonat.", name="Ravel Sonatine (Modéré)",
            opera="Sonatine", family="ravel_piano", mood=0.26,
            defaultInstrument="strings", key="F# minor", transpose=6, bpm=84, timeSignature=[2, 4],
            description="Crystalline, falling fourths opening Ravel's jewel-like Sonatine.",
            parts_spec=[
                [("C#5", 0.5), ("G#4", 0.5), ("A4", 0.5), ("E4", 0.5),
                 ("F#4", 0.5), ("C#4", 0.5), ("G#4", 1.0)],
                [("F#3", 1.0), ("C#3", 1.0), ("D3", 1.0), ("C#3", 1.0)],
            ],
            ring="outer", composer_tag="ravel",
        ),
        make_motif(
            id="rav-barque", exNumber="Mir. III", name="Une Barque sur l'Océan",
            opera="Miroirs", family="ravel_piano", mood=0.20,
            defaultInstrument="harp", key="F# minor", transpose=6, bpm=62, timeSignature=[6, 8],
            description="A solitary sailboat rising and dipping across vast, glowing ocean swells.",
            parts_spec=[
                [("F#4", 1.0), ("A4", 0.5), ("C#5", 1.5), ("B4", 1.0), ("A4", 0.5), ("E4", 1.5)],
                [("F#2", 0.5), ("C#3", 0.5), ("A3", 0.5), ("C#4", 0.5), ("A3", 0.5), ("C#3", 0.5),
                 ("E2", 0.5), ("B2", 0.5), ("G#3", 0.5), ("B3", 0.5), ("G#3", 0.5), ("B2", 0.5)],
            ],
            ring="inner", composer_tag="ravel", is_water=True,
        ),
        make_motif(
            id="rav-noctuelles", exNumber="Mir. I", name="Noctuelles (Night Moths)",
            opera="Miroirs", family="ravel_piano", mood=0.44,
            defaultInstrument="woodwinds", key="Db major", transpose=1, bpm=116, timeSignature=[3, 4],
            description="Fluttering chromatic moths darting through a warm summer dark.",
            parts_spec=[
                [("Db5", 0.5), ("C5", 0.5), ("Ab4", 0.5), ("G4", 0.5), ("Eb4", 0.5), ("F4", 0.5),
                 ("Ab4", 1.5), ("Db5", 1.5)],
                [(["Db3", "Ab3"], 3.0), (["Eb3", "Bb3"], 3.0)],
            ],
            ring="outer", composer_tag="ravel",
        ),
        make_motif(
            id="rav-valses-nobles", exNumber="Valses", name="Valses Nobles et Sentimentales",
            opera="Valses nobles et sentimentales", family="ravel_piano", mood=0.48,
            defaultInstrument="strings", key="G major", transpose=7, bpm=122, timeSignature=[3, 4],
            description="Pungent, bitonal Schubertian waltz chords shimmering with Parisian chic.",
            parts_spec=[
                [(["G3", "B3", "D4", "F#4", "A4"], 1.0), (["G3", "B3", "D4", "G4"], 1.0), (["A3", "C#4", "E4", "G4"], 1.0),
                 (["D3", "A3", "F#4"], 3.0)],
            ],
            ring="outer", composer_tag="ravel",
        ),
        make_motif(
            id="rav-quartet", exNumber="Quartet", name="Ravel String Quartet in F (Opening)",
            opera="String Quartet in F major", family="ravel_piano", mood=0.22,
            defaultInstrument="strings", key="F major", transpose=5, bpm=78, timeSignature=[4, 4],
            description="Glowing, tender opening violin melody floating over warm contrapuntal strings.",
            parts_spec=[
                [("A4", 1.0), ("G4", 0.5), ("F4", 0.5), ("G4", 1.0), ("A4", 1.0),
                 ("C5", 1.5), ("Bb4", 0.5), ("A4", 2.0)],
                [(["F3", "C4"], 4.0), (["D3", "A3"], 2.0), (["C3", "G3"], 2.0)],
            ],
            ring="inner", composer_tag="ravel",
        ),
    ]


def build_transitions(motives):
    by_id = {m["id"]: m for m in motives}
    full = {m["id"]: {} for m in motives}
    cooc = {m["id"]: {} for m in motives}

    curated_arcs = [
        ("deb-faune-flute", "deb-faune-harp", 5.0),
        ("deb-faune-harp", "deb-faune-swell", 4.6),
        ("deb-mer-dawn", "deb-mer-waves", 4.8),
        ("deb-mer-waves", "deb-mer-wind", 4.6),
        ("deb-nuages", "deb-sirenes", 4.8),
        ("deb-clair-de-lune", "deb-reflets", 4.8),
        ("deb-clair-de-lune", "deb-reverie", 4.8),
        ("deb-cathedrale", "deb-voiles", 4.6),
        ("deb-cathedrale", "deb-nuages", 4.6),
        ("deb-fille", "deb-syrinx", 4.6),
        ("deb-pelleas-forest", "deb-pelleas-melisande", 4.8),
        ("rav-daphnis-daybreak", "rav-daphnis-pantomime", 4.8),
        ("rav-daphnis-daybreak", "rav-barque", 4.8),
        ("rav-pavane", "rav-mother-pavane", 5.0),
        ("rav-mother-pavane", "rav-mother-garden", 5.0),
        ("rav-bolero-a", "rav-bolero-b", 5.0),
        ("rav-jeux-deau", "rav-ondine", 5.0),
        ("rav-ondine", "deb-reflets", 4.6),
        ("rav-tombeau-prelude", "rav-tombeau-menuet", 4.6),
        ("rav-intro-allegro", "deb-faune-flute", 4.5),
        ("rav-quartet", "deb-reverie", 4.4),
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
            same_comp = a["_composer"] == b["_composer"]
            mood_diff = abs(a["mood"] - b["mood"])
            dens_diff = abs(a["rhythmicDensity"] - b["rhythmicDensity"])

            tw = curated_map.get((a["id"], b["id"]), 0.0)
            if same_work:
                tw += 2.1
            elif same_fam:
                tw += 1.2
            elif same_comp:
                tw += 0.6
            if same_ts:
                tw += 2.0
            elif same_meter:
                tw += 1.2
            elif tw == 0.0 and mood_diff < 0.22:
                tw += 0.35
            if tw > 0:
                tw += max(0.0, 0.9 - mood_diff * 1.8)
                trans_scored.append((tw, b["id"]))

            # Strictly meter-matched simultaneous layering
            if same_meter:
                cw = 1.6 if same_ts else 1.0
                if same_work:
                    cw += 1.8
                elif a["_water"] and b["_water"]:
                    cw += 1.4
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
        "debussy": [m["id"] for m in motives if m["_composer"] == "debussy"],
        "ravel": [m["id"] for m in motives if m["_composer"] == "ravel"],
        "water": [m["id"] for m in motives if m["_water"]],
        "dances": [m["id"] for m in motives if m["meterGroup"] == "triple" or m["id"] in ("deb-cakewalk", "rav-habanera", "rav-tombeau-rigaudon")],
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
    motives = build_impressionism_motives()
    transitions = build_transitions(motives)
    for m in motives:
        m.pop("_composer", None)
        m.pop("_water", None)

    pack = {
        "id": "impressionism",
        "title": "Endless Impressionism",
        "tagline": "Debussy & Ravel—moonlight, waves, and shimmering chords without end",
        "composer": "Debussy & Ravel",
        "benchmarkHours": 8,
        "benchmarkLabel": "of Debussy & Ravel",
        "pedalLabel": "Sea & Bell Pedal",
        "initialPitch": 1,
        "motivesUrl": "./data/packs/impressionism/motives.json",
        "transitionsUrl": "./data/packs/impressionism/transitions.json",
        "defaults": {
            "palette": "bayreuth",
            "pedalEnabled": True,
            "modulationMode": "wagnerian",
            "transitionStyle": "dovetail",
            "mixMode": "depth",
            "journeyMode": "markov",
        },
        "families": [
            {"id": "debussy_orch", "label": "Debussy Orchestral", "color": "#5b8c8e"},
            {"id": "debussy_piano", "label": "Debussy Piano & Flute", "color": "#789c68"},
            {"id": "ravel_orch", "label": "Ravel Orchestral & Ballet", "color": "#d4a84f"},
            {"id": "ravel_piano", "label": "Ravel Piano & Quartet", "color": "#9b7cb8"},
        ],
        "journeys": [
            {"id": "markov", "label": "Full Debussy & Ravel"},
            {"id": "debussy", "label": "Debussy Only (30)"},
            {"id": "ravel", "label": "Ravel Only (26)"},
            {"id": "water", "label": "Water, Sea & Moonlight"},
            {"id": "dances", "label": "Waltzes, Boléro & Dances"},
            {"id": "free", "label": "Free Atmosphere"},
        ],
        "openers": {
            "default": ["deb-clair-de-lune", "deb-faune-flute", "rav-daphnis-daybreak", "rav-pavane", "deb-cathedrale"],
            "debussy": ["deb-clair-de-lune", "deb-faune-flute", "deb-mer-dawn", "deb-cathedrale"],
            "ravel": ["rav-daphnis-daybreak", "rav-pavane", "rav-mother-pavane", "rav-jeux-deau"],
            "water": ["deb-clair-de-lune", "deb-mer-dawn", "deb-reflets", "rav-barque", "rav-jeux-deau"],
            "dances": ["rav-bolero-a", "rav-la-valse", "rav-tombeau-menuet"],
        },
    }

    PACK_DIR.mkdir(parents=True, exist_ok=True)
    (PACK_DIR / "pack.json").write_text(json.dumps(pack, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (PACK_DIR / "motives.json").write_text(json.dumps(motives, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (PACK_DIR / "transitions.json").write_text(json.dumps(transitions, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    idx = json.loads(PACKS_INDEX.read_text(encoding="utf-8"))
    entry = {"id": "impressionism", "name": f"Debussy & Ravel · Impressionism ({len(motives)})", "path": "./data/packs/impressionism/pack.json"}
    existing_i = next((i for i, e in enumerate(idx) if e["id"] == "impressionism"), None)
    if existing_i is not None:
        idx[existing_i] = entry
    else:
        idx.append(entry)
    PACKS_INDEX.write_text(json.dumps(idx, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    inner = sum(1 for m in motives if m.get("ring") == "inner")
    print(f"Built Impressionism pack: {len(motives)} motifs ({inner} inner, {len(motives)-inner} outer), {transitions['stats']['uniqueTransitions']} transitions")


if __name__ == "__main__":
    main()
