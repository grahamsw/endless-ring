#!/usr/bin/env python3
"""
Parses Peter Billam's public muscript Ring leitmotif archive and merges it
with the 23 hand-transcribed Deryck Cooke motifs in this repository to build
an expanded motives.json (120+ Ring Cycle leitmotifs).
"""

import html as html_lib
import json
import re
import sys
from pathlib import Path

from convert_motives import (
    KEY_LABELS,
    OUTPUT_PATH,
    SEARCH_DIRS,
    parse_scd,
)

BILLAM_DIR = Path(sys.argv[1] if len(sys.argv) > 1 else "./billam_motifs")

# Billam IDs already represented by the user's 23 hand-transcribed Cooke motifs
SKIP_DUPLICATE_IDS = {
    "d1",   # Nature (Ex 5 / Ex 6)
    "d2",   # Rhine (Ex 7)
    "d3",   # Erda (Ex 8)
    "d4",   # Downfall / Twilight of the Gods (Ex 10 / Ex 11)
    "d26",  # Rhinemaidens (Ex 22)
    "d27",  # Woodbird (Ex 23)
    "d27a", # Woodbird segment (Ex 24)
    "d29",  # Forest Murmurs (Ex 14-16)
    "d44",  # Gold (Ex 17)
    "d45",  # Sword (Ex 21)
    "d46",  # Thunder / Donner (Ex 18)
    "d60",  # Hunding (Ex 1)
    "d64",  # Rainbow Bridge (Ex 19)
}

# Circle-of-fifths key signatures -> (major tonic pitch class, altered letters dict)
SHARP_ORDER = ["f", "c", "g", "d", "a", "e", "b"]
FLAT_ORDER = ["b", "e", "a", "d", "g", "c", "f"]

KEY_SIG_TONIC = {
    "0#": 0, "0b": 0,
    "1#": 7, "2#": 2, "3#": 9, "4#": 4, "5#": 11, "6#": 6, "7#": 1,
    "1b": 5, "2b": 10, "3b": 3, "4b": 8, "5b": 1, "6b": 6, "7b": 11,
}

# Muscript clef -> MIDI pitch of lowercase 'c' (middle of clef)
CLEF_C_MIDI = {
    "treble": 72,   # C5 (so uppercase C = C4 = 60 middle C)
    "treble8": 60,
    "treble8va": 84,
    "bass": 48,     # C3 (so uppercase C = C2 = 36)
    "bass8": 36,
    "alto": 60,     # C4
    "tenor": 60,    # C4
}

LETTER_SEMITONES = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}

RHYTHM_BEATS = {
    "bre": 8.0,
    "1": 4.0, "smb": 4.0,
    "2": 2.0, "min": 2.0,
    "4": 1.0, "cro": 1.0,
    "8": 0.5, "qua": 0.5,
    "16": 0.25, "smq": 0.25,
    "32": 0.125, "dsq": 0.125,
    "64": 0.0625, "hds": 0.0625,
}


def gm_patch_to_instrument(patch: int) -> str:
    if 56 <= patch <= 63:
        return "brass"
    if 64 <= patch <= 79:
        return "woodwinds"
    if patch in (6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 24, 25, 45, 46):
        return "harp"
    if 40 <= patch <= 55:
        return "strings"
    return "strings"


def classify_family_and_mood(motif_id: str, title: str, desc: str):
    t = title.lower()
    text = f"{title} {desc}".lower()
    if any(k in t for k in ["forest", "bird", "murmur", "wood", "spring", "sunlight", "bliss", "delight"]):
        return "forest", 0.20
    if any(k in t for k in ["nature", "rhine", "water", "wave", "norn", "ash", "sleep", "storm", "loge", "fire"]):
        return "nature", 0.28 if "storm" not in t else 0.62
    if any(k in t for k in ["siegfried", "sword", "nothung", "walkür", "valkyr", "horn", "hero", "bold", "strength", "forging", "gunter", "gunther", "gibichung", "vassal", "deed", "freedom", "thunder", "siegmund"]):
        return "heroic", 0.64
    if any(k in t for k in ["curse", "death", "doom", "downfall", "hagen", "alberich", "hunding", "tarnhelm", "woe", "grief", "brooding", "darkness", "tragic", "plotting", "renunciation", "frustrat", "wrath", "threat", "fafner", "nibelung", "servitude", "kriech", "oath", "mime", "agitation"]):
        return "doom", 0.84
    if any(k in text for k in ["valhalla", "gold", "freia", "wotan", "spear", "ring", "rainbow", "love", "brünnhilde", "sieglinde", "gutrune", "devotion", "atonement", "transformation", "destiny", "relinquish", "treat", "promise", "wanderer", "giant", "götter", "potion"]):
        return "gods", 0.44
    return "gods", 0.48


def parse_billam_index(index_path: Path):
    """Extract titles, descriptions, and first-appearance opera from Billam's index.html."""
    raw = index_path.read_text(encoding="utf-8", errors="ignore")

    titles = {}
    for m in re.finditer(r'\b([dmcw]\d+[a-z]?)\s*:\s*"([^"]+)"', raw):
        mid = m.group(1)
        clean = html_lib.unescape(m.group(2)).replace("\xa0", " ").strip()
        if clean and clean[0].islower():
            clean = clean[0].upper() + clean[1:]
        titles[mid] = clean

    descs = {}
    for m in re.finditer(r",'([dmcw]\d+[a-z]?)'\s*,\s*\"<TD>([^\"]+)", raw):
        mid = m.group(1)
        d = html_lib.unescape(m.group(2)).replace("\xa0", " ").strip()
        d = re.sub(r"<[^>]+>", "", d).strip()
        if d:
            descs[mid] = d

    # Determine first opera appearance from scene definitions in index.html
    opera_order = [
        ("Das Rheingold", "rhe_"),
        ("Die Walküre", "wal_"),
        ("Siegfried", "sie_"),
        ("Götterdämmerung", "got_"),
    ]
    first_opera = {}
    for opera_name, prefix in opera_order:
        for m in re.finditer(rf"scene\['{prefix}[^']*'\]\s*=\s*\[([^\]]+)\]", raw):
            for tok in re.findall(r"\b([dmcw]\d+[a-z]?)\b", m.group(1)):
                if tok not in first_opera:
                    first_opera[tok] = opera_name

    return titles, descs, first_opera


def key_sig_accidentals(ks: str) -> dict:
    acc = {}
    m = re.fullmatch(r"(\d)([#b])", ks)
    if not m:
        return acc
    n = int(m.group(1))
    if m.group(2) == "#":
        for l in SHARP_ORDER[:n]:
            acc[l] = 1
    else:
        for l in FLAT_ORDER[:n]:
            acc[l] = -1
    return acc


def parse_rhythm_token(tok: str):
    """Return beat duration if tok is a muscript rhythm token, else None."""
    # Check plain rhythms FIRST so '16' is sixteenth (0.25), never '1'+'6' tuplet!
    m = re.fullmatch(r"(bre|smb|min|cro|qua|smq|dsq|hds|1|2|4|8|16|32|64)(\.{0,2})", tok)
    if m:
        base = RHYTHM_BEATS[m.group(1)]
        dots = m.group(2)
        mult = 1.0 if not dots else (1.5 if dots == "." else 1.75)
        return base * mult

    # Then handle tuplets like 83, 163, 43, 23, 85, etc.
    m_tup = re.fullmatch(r"(1|2|4|8|16|32|64)(3|5|6|7)(\.{0,2})", tok)
    if m_tup:
        base = RHYTHM_BEATS[m_tup.group(1)]
        tup = int(m_tup.group(2))
        ratio = {3: 2 / 3, 5: 4 / 5, 6: 4 / 6, 7: 4 / 7}[tup]
        dots = m_tup.group(3)
        mult = 1.0 if not dots else (1.5 if dots == "." else 1.75)
        return base * ratio * mult

    return None


def parse_pitch_token(raw_tok: str, clef_c: int, ks_acc: dict, bar_acc: dict):
    """
    Parse a single muscript pitch token (e.g. 'd~#', 'A_b', 'G(2', 'c~)2(2', 'd#rl').
    Returns (midi_note, starts_tie, ends_tie) or None.
    """
    starts_tie = bool(re.search(r"\(\d", raw_tok))
    ends_tie = bool(re.search(r"\)\d", raw_tok))

    # Strip dynamic/articulation suffixes like -dim40, -cr80, ties, slurs, beams
    tok = re.sub(r"-[a-zA-Z0-9]+", "", raw_tok)
    tok = re.sub(r"[\(\)\{\}\[\]\d<>]", "", tok)

    m = re.match(r"^([A-Ga-g])([_~]*)(##|bb|#|b|n)?", tok)
    if not m:
        return None

    letter = m.group(1)
    oct_marks = m.group(2) or ""
    acc_mark = m.group(3)

    is_upper = letter.isupper()
    lower = letter.lower()

    # Base octave: lowercase c..b is at clef_c .. clef_c+11; uppercase C..B is one octave lower
    octave_base = clef_c - 12 if is_upper else clef_c
    octave_shift = 12 * oct_marks.count("~") - 12 * oct_marks.count("_")

    pitch_key = (lower, octave_base + octave_shift)
    if acc_mark is not None:
        acc_val = {"##": 2, "#": 1, "n": 0, "b": -1, "bb": -2}[acc_mark]
        bar_acc[pitch_key] = acc_val
    else:
        acc_val = bar_acc.get(pitch_key, ks_acc.get(lower, 0))

    midi = octave_base + octave_shift + LETTER_SEMITONES[lower] + acc_val
    # Keep within valid MIDI range
    midi = max(21, min(108, midi))
    return midi, starts_tie, ends_tie


def tokenize_voice_line(line: str):
    """Split a muscript voice line into tokens, keeping <chord ...> grouped."""
    tokens = []
    i = 0
    n = len(line)
    while i < n:
        if line[i].isspace():
            i += 1
            continue
        if line[i] == "<":
            end = line.find(">", i)
            if end == -1:
                tokens.append(line[i:])
                break
            # Include any trailing characters attached to '>' (like beam ']' or tie)
            j = end + 1
            while j < n and not line[j].isspace():
                j += 1
            tokens.append(line[i:j])
            i = j
        else:
            j = i
            while j < n and not line[j].isspace():
                if line[j] == "<":
                    break
                j += 1
            if j > i:
                tokens.append(line[i:j])
                i = j
            else:
                i += 1
    return tokens


def parse_muscript_file(path: Path, titles: dict, descs: dict, first_opera: dict):
    motif_id = path.name
    raw_lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()

    # Join backslash-continued lines
    lines = []
    buf = ""
    for line in raw_lines:
        stripped = line.rstrip()
        if stripped.endswith("\\"):
            buf += stripped[:-1] + " "
        else:
            lines.append(buf + stripped)
            buf = ""
    if buf:
        lines.append(buf)

    # Extract MIDI channel patches
    channel_patches = {}
    for line in lines:
        m = re.search(r"midi\s+channel\s+(\d+)\s+.*?\bpatch\s+(\d+)", line)
        if m:
            channel_patches[int(m.group(1))] = int(m.group(2))

    # Global bar state
    time_sig = [4, 4]
    key_sig = "0#"
    bpm = 104.0

    # Per-voice state: voice_num -> {clef, ks, dur, events, beat, open_ties, channel}
    voices = {}
    bar_start_beat = 0.0
    in_bars = False

    def get_voice(vnum):
        if vnum not in voices:
            voices[vnum] = {
                "clef": "treble" if vnum == 1 else "bass",
                "ks": key_sig,
                "dur": 1.0,
                "events": [],
                "beat": bar_start_beat,
                "bar_acc": {},
                "open_ties": {},  # midi -> event dict
                "channel": vnum,
            }
        return voices[vnum]

    for line in lines:
        s = line.strip()
        if not s or s.startswith("#"):
            continue

        # Detect bar header lines starting with '|'
        if s.startswith("|"):
            if in_bars and voices:
                # Advance bar_start_beat to max beat reached so far
                bar_start_beat = max(v["beat"] for v in voices.values())
                for v in voices.values():
                    v["beat"] = bar_start_beat
                    v["bar_acc"] = {}
            in_bars = True
            ts_m = re.search(r"\b(\d+)/(\d+)\b", s)
            if ts_m:
                time_sig = [int(ts_m.group(1)), int(ts_m.group(2))]
            ks_m = re.search(r"\b([0-7][#b])\b", s)
            if ks_m:
                key_sig = ks_m.group(1)
            continue

        # Also catch time/key sig on "N bars |" layout line
        if re.match(r"^\d+\s+bars?\b", s):
            ts_m = re.search(r"\b(\d+)/(\d+)\b", s)
            if ts_m:
                time_sig = [int(ts_m.group(1)), int(ts_m.group(2))]
            ks_m = re.search(r"\b([0-7][#b])\b", s)
            if ks_m:
                key_sig = ks_m.group(1)
            continue

        # Voice line: =1, =1', =2, =2', etc.
        vm = re.match(r"^=(\d+)[\',]*\s+(.*)$", s)
        if not vm:
            continue

        vnum = int(vm.group(1))
        rest_str = vm.group(2)
        v = get_voice(vnum)
        v["beat"] = max(v["beat"], bar_start_beat)

        tokens = tokenize_voice_line(rest_str)
        for tok in tokens:
            # Strip outer beam brackets for inspection
            clean_tok = tok.strip("[]")
            if not clean_tok:
                continue

            # Ignore comments or annotations
            if clean_tok.startswith("#"):
                break
            if clean_tok in ("p", "pp", "ppp", "mp", "mf", "f", "ff", "fff", "sfz", "cresc", "dim", "rit", "accel"):
                continue
            if re.fullmatch(r"(vol|leg|pan|cha|tr|stem|beam|up|down)\d*", clean_tok):
                cha_m = re.fullmatch(r"cha(\d+)", clean_tok)
                if cha_m:
                    v["channel"] = int(cha_m.group(1))
                continue

            # Clef change
            if clean_tok in CLEF_C_MIDI:
                v["clef"] = clean_tok
                continue

            # Key signature change
            if re.fullmatch(r"[0-7][#b]", clean_tok):
                v["ks"] = clean_tok
                key_sig = clean_tok
                continue

            # Time signature token inside voice
            ts_m = re.fullmatch(r"(\d+)/(\d+)", clean_tok)
            if ts_m:
                time_sig = [int(ts_m.group(1)), int(ts_m.group(2))]
                continue

            # Rhythm token
            r_beats = parse_rhythm_token(clean_tok)
            if r_beats is not None:
                v["dur"] = r_beats
                continue

            # Rest token
            if clean_tok.startswith("rest") or clean_tok.startswith("blank") or clean_tok == "r":
                v["beat"] += v["dur"]
                v["open_ties"].clear()
                continue

            ks_acc = key_sig_accidentals(v["ks"])
            clef_c = CLEF_C_MIDI[v["clef"]]

            # Chord token: <D F A>
            if "<" in tok and ">" in tok:
                inner = tok[tok.find("<") + 1 : tok.find(">")]
                sub_tokens = inner.split()
                new_pitches = []
                next_open_ties = {}
                for st in sub_tokens:
                    parsed = parse_pitch_token(st, clef_c, ks_acc, v["bar_acc"])
                    if not parsed:
                        continue
                    midi, stie, etie = parsed
                    if etie and midi in v["open_ties"]:
                        v["open_ties"][midi]["dur"] = round(v["open_ties"][midi]["dur"] + v["dur"], 6)
                        if stie:
                            next_open_ties[midi] = v["open_ties"][midi]
                    else:
                        new_pitches.append(midi)
                        if stie:
                            next_open_ties[midi] = None

                if new_pitches:
                    ev = {
                        "beat": round(v["beat"], 6),
                        "dur": round(v["dur"], 6),
                        "midi": sorted(set(new_pitches)),
                    }
                    v["events"].append(ev)
                    for m_tie, ref in list(next_open_ties.items()):
                        if ref is None:
                            next_open_ties[m_tie] = ev
                v["open_ties"] = next_open_ties
                v["beat"] += v["dur"]
                continue

            # Single note token
            parsed = parse_pitch_token(clean_tok, clef_c, ks_acc, v["bar_acc"])
            if parsed:
                midi, stie, etie = parsed
                if etie and midi in v["open_ties"]:
                    ev = v["open_ties"][midi]
                    ev["dur"] = round(ev["dur"] + v["dur"], 6)
                    if not stie:
                        v["open_ties"].pop(midi, None)
                else:
                    ev = {
                        "beat": round(v["beat"], 6),
                        "dur": round(v["dur"], 6),
                        "midi": [midi],
                    }
                    v["events"].append(ev)
                    if stie:
                        v["open_ties"][midi] = ev
                    else:
                        v["open_ties"].pop(midi, None)
                v["beat"] += v["dur"]

    # Build parts list from non-empty voices
    parts = []
    for vnum in sorted(voices.keys()):
        v = voices[vnum]
        if v["events"]:
            tb = max(v["beat"], max(e["beat"] + e["dur"] for e in v["events"]))
            parts.append({
                "totalBeats": round(tb, 6),
                "events": v["events"],
            })

    if not parts:
        return None

    total_beats = max(p["totalBeats"] for p in parts)
    if abs(total_beats - round(total_beats)) < 0.02:
        total_beats = float(round(total_beats))
    if total_beats < 1.0:
        return None

    all_pitches = [p for part in parts for ev in part["events"] for p in ev["midi"]]
    min_midi = min(all_pitches)
    max_midi = max(all_pitches)

    transpose = KEY_SIG_TONIC.get(key_sig, 0)
    key_str = f"{KEY_LABELS[transpose]} major"

    # Choose default instrument from primary voice MIDI patch
    primary_voice = voices[sorted(voices.keys())[0]]
    patch = channel_patches.get(primary_voice["channel"], channel_patches.get(1, 48))
    default_inst = gm_patch_to_instrument(patch)

    num, den = time_sig[0], time_sig[1]
    if den == 8 and num in (6, 9, 12):
        meter_group = "compound"
    elif num == 3:
        meter_group = "triple"
    else:
        meter_group = "duple"

    title = titles.get(motif_id)
    if not title:
        # Handle variant suffixes like d20a -> d20 (Variant a)
        base_m = re.match(r"^([dmcw]\d+)([a-z])$", motif_id)
        if base_m and base_m.group(1) in titles:
            title = f"{titles[base_m.group(1)]} ({base_m.group(2).upper()})"
        else:
            title = f"Motif {motif_id.upper()}"

    desc = descs.get(motif_id, f"Leitmotif {motif_id.upper()} from Wagner's Der Ring des Nibelungen.")
    opera = first_opera.get(motif_id)
    if not opera:
        base_m = re.match(r"^([dmcw]\d+)[a-z]$", motif_id)
        opera = first_opera.get(base_m.group(1), "Der Ring des Nibelungen") if base_m else "Der Ring des Nibelungen"

    family, mood = classify_family_and_mood(motif_id, title, desc)

    return {
        "id": f"pjb-{motif_id}",
        "exNumber": motif_id.upper(),
        "source": "billam",
        "name": title,
        "originalName": f"{motif_id}: {title}",
        "family": family,
        "opera": opera,
        "defaultInstrument": default_inst,
        "mood": mood,
        "description": desc,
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
    # 1. Parse the 23 hand-transcribed Cooke motifs first
    cooke_motives = []
    seen_ids = set()
    for d in SEARCH_DIRS:
        if d.exists():
            for f in sorted(d.glob("*.scd")):
                m = parse_scd(f)
                if m["id"] in seen_ids:
                    continue
                seen_ids.add(m["id"])
                m["source"] = "cooke"
                cooke_motives.append(m)
    cooke_motives.sort(key=lambda x: x["exNumber"])

    # 2. Parse Peter Billam's muscript archive
    titles, descs, first_opera = parse_billam_index(BILLAM_DIR / "index.html")
    billam_motives = []
    skipped = 0
    failed = []
    for f in sorted(BILLAM_DIR.iterdir()):
        if not f.is_file():
            continue
        if not re.fullmatch(r"[dmcw]\d+[a-z]?", f.name):
            continue
        if f.name in SKIP_DUPLICATE_IDS:
            skipped += 1
            continue
        try:
            m = parse_muscript_file(f, titles, descs, first_opera)
            if m:
                billam_motives.append(m)
            else:
                failed.append(f.name)
        except Exception as exc:
            failed.append(f"{f.name} ({exc})")

    # Sort Billam motifs naturally (d5, d6, ..., d91a, m15, c43, w4)
    def sort_key(m):
        code = m["id"].replace("pjb-", "")
        cm = re.match(r"([a-z])(\d+)([a-z]?)", code)
        if not cm:
            return ("z", 999, "")
        prefix_rank = {"d": 0, "m": 1, "c": 2, "w": 3}.get(cm.group(1), 9)
        return (prefix_rank, int(cm.group(2)), cm.group(3))

    billam_motives.sort(key=sort_key)

    combined = cooke_motives + billam_motives
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(combined, indent=2) + "\n", encoding="utf-8")

    print(f"Cooke motifs:  {len(cooke_motives)}")
    print(f"Billam motifs: {len(billam_motives)} (skipped {skipped} duplicates, {len(failed)} unparsed)")
    print(f"TOTAL motifs:  {len(combined)} -> {OUTPUT_PATH}")
    if failed:
        print("Unparsed:", ", ".join(failed[:15]))

    # Family breakdown
    fams = {}
    for m in combined:
        fams[m["family"]] = fams.get(m["family"], 0) + 1
    print("Families:", fams)


if __name__ == "__main__":
    main()
