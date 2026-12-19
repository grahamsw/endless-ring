#!/usr/bin/env python3
"""
Converts all SuperCollider motif (.scd) files from ring-motives/motives/ and
ring-motives/endlesser-ring/sc/motives/ into a single normalized motives.json
for the Endless Ring Web Audio application.
"""

import glob
import json
import os
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SEARCH_DIRS = [
    REPO_ROOT / "ring-motives" / "motives",
    REPO_ROOT / "ring-motives" / "endlesser-ring" / "sc" / "motives",
]
OUTPUT_PATH = Path(__file__).resolve().parents[1] / "public" / "data" / "motives.json"

# Musical metadata enrichment for each Deryck Cooke Example (Ex 1 - Ex 24)
METADATAS = {
    1:  {"title": "Hunding", "family": "doom", "opera": "Die Walküre", "instrument": "brass", "mood": 0.92, "desc": "Heavy, menacing brass chords announcing Hunding's arrival."},
    2:  {"title": "Golden Apples", "family": "gods", "opera": "Das Rheingold", "instrument": "strings", "mood": 0.35, "desc": "Freia's apples of eternal youth—gentle, yearning, and bittersweet."},
    3:  {"title": "Alberich's Threat", "family": "doom", "opera": "Das Rheingold", "instrument": "brass", "mood": 0.88, "desc": "Sinister, brooding rhythmic threat from the depths of Nibelheim."},
    4:  {"title": "Siegfried's Anger", "family": "heroic", "opera": "Siegfried", "instrument": "brass", "mood": 0.72, "desc": "Fierce, impetuous outburst of the young hero."},
    5:  {"title": "Original Nature", "family": "nature", "opera": "Das Rheingold", "instrument": "brass", "mood": 0.08, "desc": "The primal arpeggio emerging from the depths of the Rhine."},
    6:  {"title": "Nature (Definitive)", "family": "nature", "opera": "Das Rheingold", "instrument": "strings", "mood": 0.12, "desc": "The flowing, fully formed Nature motive of the Ring's genesis."},
    7:  {"title": "The Rhine", "family": "nature", "opera": "Das Rheingold", "instrument": "strings", "mood": 0.15, "desc": "Rippling, sunlit currents of the great river."},
    8:  {"title": "Erda", "family": "doom", "opera": "Das Rheingold", "instrument": "strings", "mood": 0.65, "desc": "The earth-goddess rising in solemn minor-key prophecy."},
    10: {"title": "Erda — Twilight of the Gods", "family": "doom", "opera": "Das Rheingold", "instrument": "brass", "mood": 0.82, "desc": "Erda's warning inverted downward: the inevitable fall of Valhalla."},
    11: {"title": "Twilight of the Gods (Götterdämmerung)", "family": "doom", "opera": "Götterdämmerung", "instrument": "brass", "mood": 0.95, "desc": "The darkening descent of the gods in the final drama."},
    12: {"title": "The World Ash-Tree", "family": "nature", "opera": "Götterdämmerung", "instrument": "strings", "mood": 0.45, "desc": "The ancient cosmic tree from which Wotan cut his spear."},
    13: {"title": "World Ash-Tree (Götterdämmerung)", "family": "doom", "opera": "Götterdämmerung", "instrument": "strings", "mood": 0.78, "desc": "The withered ash-tree piled as kindling around Valhalla."},
    14: {"title": "Forest Murmurs (Embryonic)", "family": "forest", "opera": "Siegfried", "instrument": "woodwinds", "mood": 0.22, "desc": "First rustlings of the sunlit forest canopy."},
    15: {"title": "Forest Murmurs (Intermediate)", "family": "forest", "opera": "Siegfried", "instrument": "woodwinds", "mood": 0.20, "desc": "The murmuring woodland texture taking shape."},
    16: {"title": "Forest Murmurs (Definitive)", "family": "forest", "opera": "Siegfried", "instrument": "woodwinds", "mood": 0.18, "desc": "Shimmering leaves and summer air in Siegfried Act II."},
    17: {"title": "The Gold", "family": "gods", "opera": "Das Rheingold", "instrument": "harp", "mood": 0.48, "desc": "Sunbeams piercing the Rhine to awaken the gleaming Rheingold."},
    18: {"title": "Donner", "family": "heroic", "opera": "Das Rheingold", "instrument": "brass", "mood": 0.62, "desc": "The thunder-god's summoning call to clear the mist."},
    19: {"title": "The Rainbow Bridge", "family": "gods", "opera": "Das Rheingold", "instrument": "harp", "mood": 0.30, "desc": "Luminous arch spanning the valley toward Valhalla."},
    20: {"title": "Original Nature (Götterdämmerung)", "family": "nature", "opera": "Götterdämmerung", "instrument": "brass", "mood": 0.58, "desc": "The primal Nature motive darkened at the twilight of the world."},
    21: {"title": "The Sword", "family": "heroic", "opera": "Das Rheingold", "instrument": "brass", "mood": 0.55, "desc": "Radiant trumpet fanfare of Nothung, the hero's blade."},
    22: {"title": "The Rhinemaidens", "family": "nature", "opera": "Das Rheingold", "instrument": "woodwinds", "mood": 0.14, "desc": "Playful, undulating song of Woglinde, Wellgunde, and Flosshilde."},
    23: {"title": "The Woodbird", "family": "forest", "opera": "Siegfried", "instrument": "woodwinds", "mood": 0.10, "desc": "Bright, darting song guiding Siegfried through the forest."},
    24: {"title": "The Woodbird (Segment)", "family": "forest", "opera": "Siegfried", "instrument": "woodwinds", "mood": 0.16, "desc": "A sparkling fragment of the forest bird's melody."},
}

KEY_LABELS = {
    0: "C", 1: "D♭", 2: "D", 3: "E♭", 4: "E", 5: "F",
    6: "G♭", 7: "G", 8: "A♭", 9: "A", 10: "B♭", 11: "B",
}


def eval_sc_array(expr: str):
    """Safely evaluate a SuperCollider numeric/nested array expression."""
    cleaned = expr.strip()
    # Replace Rest(...) with None
    cleaned = re.sub(r"Rest\([^)]*\)", "None", cleaned)
    # Remove trailing commas before ]
    cleaned = re.sub(r",\s*\]", "]", cleaned)
    # Only allow safe characters
    if not re.fullmatch(r"[\d\s\.,\[\]\(\)\/\-\+None]+", cleaned):
        raise ValueError(f"Unexpected characters in SC array: {cleaned[:120]}")
    return eval(cleaned, {"__builtins__": {}}, {})


def extract_balanced_brackets(text: str, start_idx: int):
    """Given index of '[', return the substring up to its matching ']'."""
    depth = 0
    for i in range(start_idx, len(text)):
        if text[i] == "[":
            depth += 1
        elif text[i] == "]":
            depth -= 1
            if depth == 0:
                return text[start_idx : i + 1], i + 1
    raise ValueError("Unbalanced brackets in SC file")


def parse_tempo_bpm(raw: str) -> float:
    raw = raw.strip()
    if "/" in raw:
        num, den = raw.split("/", 1)
        bps = float(num) / float(den)
        return round(bps * 60.0, 2)
    val = float(raw)
    # Values <= 10 are beats-per-second; values > 10 are already BPM
    return round(val * 60.0 if val <= 10.0 else val, 2)


def normalize_key(raw: str, transpose: int) -> str:
    raw_clean = raw.strip().strip('"').lstrip("\\").lower()
    mode = "minor" if "minor" in raw_clean else "major"
    tonic = KEY_LABELS.get(transpose % 12, "C")
    return f"{tonic} {mode}"


def parse_scd(path: Path) -> dict:
    txt = path.read_text(encoding="utf-8")

    name_m = re.search(r"\\name:\s*\"([^\"]+)\"", txt)
    tempo_m = re.search(r"\\tempo:\s*([^\n,\)]+)", txt)
    key_m = re.search(r"\\key:\s*([^\n,\)]+)", txt)
    tr_m = re.search(r"\\transpose:\s*([^\n,\)]+)", txt)
    ts_m = re.search(r"\\time_signature:\s*(\[[^\]]+\])", txt)

    raw_name = name_m.group(1).strip() if name_m else path.stem
    ex_m = re.search(r"Ex\.?\s*(\d+)", raw_name, re.IGNORECASE)
    ex_num = int(ex_m.group(1)) if ex_m else 0

    bpm = parse_tempo_bpm(tempo_m.group(1)) if tempo_m else 120.0
    transpose = int(float(tr_m.group(1).strip())) if tr_m else 0
    key_str = normalize_key(key_m.group(1), transpose) if key_m else f"{KEY_LABELS[transpose % 12]} major"
    time_sig = eval_sc_array(ts_m.group(1)) if ts_m else [4, 4]

    # Extract all parts (\midinote and \dur pairs)
    parts = []
    pos = 0
    while True:
        mn_match = re.search(r"\\midinote:\s*\[", txt[pos:])
        if not mn_match:
            break
        mn_start = pos + mn_match.end() - 1
        mn_str, after_mn = extract_balanced_brackets(txt, mn_start)

        dur_match = re.search(r"\\dur:\s*\[", txt[after_mn:])
        if not dur_match:
            break
        dur_start = after_mn + dur_match.end() - 1
        dur_str, after_dur = extract_balanced_brackets(txt, dur_start)

        notes = eval_sc_array(mn_str)
        durs = [round(float(d), 6) for d in eval_sc_array(dur_str)]

        # Ensure matching length (truncate to shortest if needed)
        n_len = min(len(notes), len(durs))
        notes = notes[:n_len]
        durs = durs[:n_len]

        # Build event list with cumulative beat offsets
        events = []
        beat = 0.0
        for note, dur in zip(notes, durs):
            if note is not None:
                pitches = note if isinstance(note, list) else [note]
                pitches = [int(p) for p in pitches if p is not None]
                if pitches:
                    events.append({
                        "beat": round(beat, 6),
                        "dur": round(dur, 6),
                        "midi": pitches,
                    })
            beat += dur

        parts.append({
            "totalBeats": round(beat, 6),
            "events": events,
        })
        pos = after_dur

    total_beats = max((p["totalBeats"] for p in parts), default=4.0)
    # Round tiny floating point errors like 3.999999 -> 4.0
    if abs(total_beats - round(total_beats)) < 0.01:
        total_beats = float(round(total_beats))

    # Determine meter feel (compound/triple vs duple)
    num, den = time_sig[0], time_sig[1]
    if den == 8 and num in (6, 9, 12):
        meter_group = "compound"
    elif num == 3:
        meter_group = "triple"
    else:
        meter_group = "duple"

    meta = METADATAS.get(ex_num, {
        "title": raw_name,
        "family": "nature",
        "opera": "Der Ring des Nibelungen",
        "instrument": "strings",
        "mood": 0.5,
        "desc": "",
    })

    # Compute pitch range for smart octave wrapping during transposition
    all_pitches = [
        p
        for part in parts
        for ev in part["events"]
        for p in ev["midi"]
    ]
    min_midi = min(all_pitches) if all_pitches else 60
    max_midi = max(all_pitches) if all_pitches else 60

    return {
        "id": f"ex-{ex_num}",
        "exNumber": ex_num,
        "name": meta["title"],
        "originalName": raw_name,
        "family": meta["family"],
        "opera": meta["opera"],
        "defaultInstrument": meta["instrument"],
        "mood": meta["mood"],
        "description": meta["desc"],
        "bpm": bpm,
        "key": key_str,
        "transpose": transpose,
        "timeSignature": time_sig,
        "meterGroup": meter_group,
        "totalBeats": total_beats,
        "pitchRange": [min_midi, max_midi],
        "parts": parts,
    }


def main():
    scd_files = []
    for d in SEARCH_DIRS:
        if d.exists():
            scd_files.extend(sorted(d.glob("*.scd")))

    motives = []
    seen_ids = set()
    for f in scd_files:
        m = parse_scd(f)
        if m["id"] in seen_ids:
            continue
        seen_ids.add(m["id"])
        motives.append(m)

    motives.sort(key=lambda x: x["exNumber"])

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(motives, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(motives)} motifs to {OUTPUT_PATH}")
    for m in motives:
        ev_count = sum(len(p["events"]) for p in m["parts"])
        print(
            f"  Ex {m['exNumber']:2d} | {m['name']:36s} | {m['key']:10s} (tr={m['transpose']:2d}) | "
            f"{m['bpm']:5.1f} BPM | {m['timeSignature'][0]}/{m['timeSignature'][1]} | "
            f"{m['totalBeats']:5.2f} beats | {len(m['parts'])} part(s), {ev_count} events"
        )


if __name__ == "__main__":
    main()
