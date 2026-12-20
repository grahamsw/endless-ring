#!/usr/bin/env python3
"""
Imports authentic public-domain J. S. Bach themes from Humdrum **kern corpora
(WTC Books I & II, Two-Part Inventions, The Art of Fugue) and merges them with
curated iconic Bach works (Brandenburg, Goldberg, Cello Suites, Organ, Chorales)
into public/data/packs/bach/{pack.json,motives.json,transitions.json}.

Builds a meter-matched, species-counterpoint compatibility graph so:
- Simultaneous counter-voices always match meterGroup (no 2/4 vs. 3/4 clash)
  and favor contrasting rhythmic densities (cantus firmus + running counterpoint).
- Sequential transitions stay groove-locked within a meter group most of the time,
  crossing meter groups rarely across clean phrase-end breaths.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK_DIR = ROOT / "public" / "data" / "packs" / "bach"
PACKS_INDEX = ROOT / "public" / "data" / "packs" / "index.json"

DEFAULT_CORPORA_DIR = Path(
    "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/"
    "78b67744-b601-4bbf-8357-51f67c603f49/scratch/bach-corpora"
)

LETTER_TO_SEMITONE = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
KEY_TO_PITCH = {
    "c": 0, "c#": 1, "db": 1, "d": 2, "d#": 3, "eb": 3,
    "e": 4, "f": 5, "f#": 6, "gb": 6, "g": 7, "g#": 8,
    "ab": 8, "a": 9, "a#": 10, "bb": 10, "b": 11,
}
KEY_DISPLAY = {
    "c": "C", "c#": "C♯", "db": "D♭", "d": "D", "d#": "D♯", "eb": "E♭",
    "e": "E", "f": "F", "f#": "F♯", "gb": "G♭", "g": "G", "g#": "G♯",
    "ab": "A♭", "a": "A", "a#": "A♯", "bb": "B♭", "b": "B",
}


def kern_pitch_to_midi(token: str):
    """Parse a single **kern note token (excluding rests/grace notes) into MIDI [21..108]."""
    if "r" in token or "q" in token or "Q" in token:
        return None
    m = re.search(r"([A-Ga-g]+)(#+|-+)?", token)
    if not m:
        return None
    letters = m.group(1)
    acc = m.group(2) or ""
    ch = letters[0]
    count = len(letters)
    if ch.islower():
        octave = 4 + (count - 1)
    else:
        octave = 3 - (count - 1)
    semi = LETTER_TO_SEMITONE[ch.lower()]
    for c in acc:
        if c == "#":
            semi += 1
        elif c == "-":
            semi -= 1
    midi = (octave + 1) * 12 + semi
    return max(21, min(108, midi))


def kern_dur_to_beats(token: str):
    """Convert **kern reciprocal duration (quarter = 1.0 beat) with dots."""
    if "q" in token or "Q" in token:
        return 0.0
    m = re.search(r"(\d+)(\.*)", token)
    if not m:
        return 0.0
    recip = int(m.group(1))
    dots = len(m.group(2))
    if recip == 0:
        base = 8.0  # breve
    else:
        base = 4.0 / recip
    mult = 1.0
    add = 0.5
    for _ in range(dots):
        mult += add
        add *= 0.5
    return base * mult


def parse_kern_excerpt(krn_path: Path, max_beats: float = 16.0, min_beats: float = 6.0):
    """
    Extracts the opening exposition (first 2–4 complete bars) from a Humdrum **kern file.
    Returns dict with metadata + normalized polyphonic parts.
    """
    lines = krn_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    meta = {"title": "", "en_title": "", "bwv": "", "key": "C major", "transpose": 0, "timeSignature": [4, 4], "bpm": 88}

    for line in lines[:40]:
        if line.startswith("!!!OTL:"):
            meta["title"] = line.split(":", 1)[1].strip()
        elif line.startswith("!!!XEN:"):
            meta["en_title"] = line.split(":", 1)[1].strip()
        elif line.startswith("!!!SCT:"):
            meta["bwv"] = line.split(":", 1)[1].strip()

    kern_cols = []
    voice_events = {}  # col_idx -> list of {beat, midi, dur}
    active_ties = {}   # (col_idx, midi) -> event_dict
    cur_beat = 0.0
    started_music = False
    bar_count = 0
    note_count = 0

    for raw in lines:
        if not raw or raw.startswith("!"):
            continue
        cols = raw.split("\t")

        if raw.startswith("**"):
            kern_cols = [i for i, c in enumerate(cols) if c == "**kern"]
            for i in kern_cols:
                voice_events[i] = []
            continue

        if not kern_cols:
            continue

        # Spine manipulators or interpretations
        if raw.startswith("*"):
            if any(c in ("*^", "*v", "*+", "*-") for c in cols):
                # Stop cleanly if spine topology changes after we have enough music
                if cur_beat >= min_beats and note_count >= 6:
                    break
                continue
            for c in cols:
                mm = re.match(r"^\*M(\d+)/(\d+)$", c)
                if mm and not started_music:
                    meta["timeSignature"] = [int(mm.group(1)), int(mm.group(2))]
                km = re.match(r"^\*([A-Ga-g][#-]?):$", c)
                if km and not started_music:
                    k_raw = km.group(1)
                    is_minor = k_raw[0].islower()
                    k_norm = k_raw.lower().replace("-", "b")
                    meta["transpose"] = KEY_TO_PITCH.get(k_norm, 0)
                    meta["key"] = f"{KEY_DISPLAY.get(k_norm, 'C')} {'minor' if is_minor else 'major'}"
                tm = re.match(r"^\*MM(\d+)$", c)
                if tm and not started_music:
                    meta["bpm"] = max(50, min(144, int(tm.group(1))))
            continue

        # Barlines: clean phrase boundary check
        if raw.startswith("="):
            if started_music:
                bar_count += 1
                if cur_beat >= min_beats and note_count >= 8 and (bar_count >= 2 and cur_beat >= 8.0):
                    break
                if cur_beat >= max_beats:
                    break
            continue

        # Musical data row
        row_durs = []
        for i in kern_cols:
            if i >= len(cols):
                continue
            cell = cols[i].strip()
            if not cell or cell == ".":
                continue
            subtokens = cell.split(" ")
            cell_dur = 0.0
            new_midis = []
            for tok in subtokens:
                d = kern_dur_to_beats(tok)
                if d > 0:
                    cell_dur = max(cell_dur, d)
                midi = kern_pitch_to_midi(tok)
                if midi is None:
                    continue
                is_tie_cont = ("_" in tok or "]" in tok) and "[" not in tok
                is_tie_start = "[" in tok
                if is_tie_cont and (i, midi) in active_ties:
                    active_ties[(i, midi)]["dur"] = round(active_ties[(i, midi)]["dur"] + d, 4)
                    if "]" in tok:
                        active_ties.pop((i, midi), None)
                    continue
                new_midis.append((midi, is_tie_start))

            if cell_dur > 0:
                row_durs.append(cell_dur)
            if new_midis and cell_dur > 0:
                started_music = True
                midis_sorted = sorted({m for m, _ in new_midis})
                ev = {"beat": round(cur_beat, 4), "midi": midis_sorted, "dur": round(cell_dur, 4)}
                voice_events[i].append(ev)
                note_count += len(midis_sorted)
                for m, starts in new_midis:
                    if starts:
                        active_ties[(i, m)] = ev

        if row_durs:
            cur_beat += min(row_durs)
            if cur_beat >= max_beats and note_count >= 6:
                break

    # Normalize: shift earliest note to beat 0 if the piece started with a pickup/rest-only bar
    parts = [evs for evs in voice_events.values() if len(evs) > 0]
    if not parts or note_count < 4:
        return None

    all_events = [ev for p in parts for ev in p]
    first_beat = min(ev["beat"] for ev in all_events)
    if first_beat >= 4.0:
        for ev in all_events:
            ev["beat"] = round(ev["beat"] - first_beat, 4)
        cur_beat = max(1.0, cur_beat - first_beat)

    # Trim any event duration that slightly overshoots cur_beat
    total_beats = round(max(cur_beat, max(ev["beat"] + ev["dur"] for ev in all_events)), 4)
    # Cap total_beats at 20 so motifs loop crisply
    if total_beats > 20.0:
        total_beats = 16.0
        parts = [[ev for ev in p if ev["beat"] < total_beats] for p in parts]
        parts = [p for p in parts if p]
        for p in parts:
            for ev in p:
                if ev["beat"] + ev["dur"] > total_beats:
                    ev["dur"] = round(max(0.125, total_beats - ev["beat"]), 4)

    all_midis = [m for p in parts for ev in p for m in ev["midi"]]
    if not all_midis:
        return None

    num, den = meta["timeSignature"]
    if den == 8 and num in (6, 9, 12):
        meter_group = "compound"
    elif num == 3:
        meter_group = "triple"
    else:
        meter_group = "duple"

    # Compute rhythmic density (events per beat) for species-counterpoint pairing
    total_events = sum(len(p) for p in parts)
    density = round(total_events / max(1.0, total_beats), 2)

    return {
        "meta": meta,
        "parts": [{"events": p} for p in parts],
        "totalBeats": total_beats,
        "pitchRange": [min(all_midis), max(all_midis)],
        "meterGroup": meter_group,
        "rhythmicDensity": density,
    }


def build_contrapuntal_transitions(motives, journeys_map):
    """
    Builds a meter-matched, species-counterpoint transition & co-occurrence graph:
    - Simultaneous layering (cooccurrence): STRICTLY same meterGroup (never 2/4 vs 3/4),
      rewarding contrasting rhythmic density (slow subject + fast counterpoint) & same mode.
    - Sequential transitions (full): strongly favors same meterGroup (+3.5) and harmonic/family
      kinship, while permitting sparse cross-meter bridges (0.3) so meter shifts happen cleanly
      across phrase-end breaths rather than chaotically every bar.
    """
    by_id = {m["id"]: m for m in motives}
    full = {m["id"]: {} for m in motives}
    cooc = {m["id"]: {} for m in motives}

    def is_minor(m):
        return "minor" in m["key"].lower()

    def density_of(m):
        if "rhythmicDensity" in m:
            return m["rhythmicDensity"]
        ev_count = sum(len(p["events"]) for p in m["parts"])
        return ev_count / max(1.0, m["totalBeats"])

    dens = {m["id"]: density_of(m) for m in motives}

    for i, a in enumerate(motives):
        # Pick top ~14 best sequential transitions + top ~12 best contrapuntal partners per motif
        trans_scored = []
        cooc_scored = []
        for j, b in enumerate(motives):
            if i == j:
                continue
            same_meter = a["meterGroup"] == b["meterGroup"]
            same_ts = a["timeSignature"] == b["timeSignature"]
            same_mode = is_minor(a) == is_minor(b)
            same_fam = a["family"] == b["family"]
            same_work = a["opera"] == b["opera"]
            dens_diff = abs(dens[a["id"]] - dens[b["id"]])
            mood_diff = abs(a["mood"] - b["mood"])

            # Sequential transition score
            tw = 0.0
            if same_ts:
                tw += 3.2
            elif same_meter:
                tw += 2.2
            else:
                # Rare cross-meter gateway (handled with a clean breath in engine)
                tw += 0.28 if (same_mode and mood_diff < 0.25) else 0.0
            if tw > 0:
                if same_mode:
                    tw += 1.2
                if same_fam:
                    tw += 1.1
                if same_work:
                    tw += 0.8
                tw += max(0.0, 1.0 - mood_diff * 2.0)
                trans_scored.append((tw, b["id"]))

            # Simultaneous contrapuntal partner score: MUST share meterGroup!
            if same_meter:
                cw = 1.5 if same_ts else 1.0
                if same_mode:
                    cw += 1.4
                # Species counterpoint: reward contrasting rhythmic density (slow + fast)
                if 0.8 <= dens_diff <= 3.5:
                    cw += 2.2
                elif dens_diff < 0.4:
                    cw += 0.4  # parallel imitation still ok, lower weight
                else:
                    cw += 1.2
                # Prefer different default instruments so voices separate cleanly
                if a["defaultInstrument"] != b["defaultInstrument"]:
                    cw += 0.8
                cooc_scored.append((cw, b["id"]))

        trans_scored.sort(reverse=True)
        for w, dst in trans_scored[:14]:
            full[a["id"]][dst] = round(w, 2)

        cooc_scored.sort(reverse=True)
        for w, dst in cooc_scored[:10]:
            cooc[a["id"]][dst] = round(w, 2)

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
            "scenes": max(1, len(valid) // 4),
            "motifs": valid,
            "transitions": sub_trans,
        }

    unique_edges = sum(len(v) for v in full.values())
    return {
        "stats": {
            "scenes": len(journeys_map) * 6,
            "steps": unique_edges,
            "uniqueTransitions": unique_edges,
            "connectedMotifs": len(motives),
        },
        "full": full,
        "cooccurrence": cooc,
        "operas": operas,
    }


def main():
    corpora_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CORPORA_DIR
    if not corpora_dir.exists():
        raise SystemExit(f"Corpora directory not found: {corpora_dir}")

    # 1. Start with curated iconic Bach works from existing pack (placed on the inner ring!)
    existing_path = PACK_DIR / "motives.json"
    existing = json.loads(existing_path.read_text(encoding="utf-8"))
    # Keep curated non-WTC/non-Invention/non-ArtOfFugue staples plus iconic WTC/ArtOfFugue anchors
    curated = []
    for m in existing:
        m["ring"] = "inner"
        curated.append(m)
    seen_ids = {m["id"] for m in curated}

    imported = []

    # 2. Import WTC Book I & II Fugues (48) + Book I Preludes (24)
    wtc_dir = corpora_dir / "bach-wtc" / "kern"
    if wtc_dir.exists():
        wtc_files = sorted(wtc_dir.glob("wtc*.krn"))
        for fp in wtc_files:
            stem = fp.stem  # e.g. wtc1f02, wtc2p14
            m_re = re.match(r"^wtc([12])([fp])(\d{2})$", stem)
            if not m_re:
                continue
            book, kind, num_s = m_re.group(1), m_re.group(2), m_re.group(3)
            # Include all 48 Fugues + all 24 Book I Preludes (72 WTC motifs total!)
            if kind == "p" and book == "2":
                continue
            parsed = parse_kern_excerpt(fp, max_beats=14.0 if kind == "f" else 12.0, min_beats=6.0)
            if not parsed:
                continue
            mid = f"bach-{stem}"
            if mid in seen_ids:
                continue
            seen_ids.add(mid)
            num_i = int(num_s)
            is_minor = "minor" in parsed["meta"]["key"].lower()
            kind_label = "Fugue" if kind == "f" else "Prelude"
            bwv = parsed["meta"]["bwv"] or f"WTC {book}.{num_i}"
            imported.append({
                "id": mid,
                "exNumber": bwv,
                "name": f"WTC {'I' if book == '1' else 'II'} {kind_label} No. {num_i} in {parsed['meta']['key']}",
                "opera": f"Well-Tempered Clavier Book {'I' if book == '1' else 'II'}",
                "family": "fugues" if kind == "f" else "preludes",
                "mood": round(0.58 if is_minor else 0.28, 2),
                "defaultInstrument": "woodwinds" if kind == "f" else "harp",
                "key": parsed["meta"]["key"],
                "transpose": parsed["meta"]["transpose"],
                "bpm": parsed["meta"]["bpm"],
                "timeSignature": parsed["meta"]["timeSignature"],
                "meterGroup": parsed["meterGroup"],
                "totalBeats": parsed["totalBeats"],
                "pitchRange": parsed["pitchRange"],
                "description": f"Opening exposition of {kind_label} No. {num_i} in {parsed['meta']['key']} from WTC Book {'I' if book == '1' else 'II'} ({bwv}).",
                "parts": parsed["parts"],
                "source": "humdrum-wtc",
                "ring": "outer",
                "isFugue": kind == "f",
                "rhythmicDensity": parsed["rhythmicDensity"],
            })

    # 3. Import Two-Part Inventions (15)
    inv_dir = corpora_dir / "inventions" / "kern"
    if inv_dir.exists():
        for fp in sorted(inv_dir.glob("inven*.krn")):
            stem = fp.stem
            m_re = re.match(r"^inven(\d{2})$", stem)
            if not m_re:
                continue
            num_i = int(m_re.group(1))
            parsed = parse_kern_excerpt(fp, max_beats=12.0, min_beats=6.0)
            if not parsed:
                continue
            mid = f"bach-{stem}"
            if mid in seen_ids:
                continue
            seen_ids.add(mid)
            is_minor = "minor" in parsed["meta"]["key"].lower()
            bwv = parsed["meta"]["bwv"] or f"BWV {771 + num_i}"
            imported.append({
                "id": mid,
                "exNumber": bwv,
                "name": f"Invention No. {num_i} in {parsed['meta']['key']}",
                "opera": "Two-Part Inventions",
                "family": "fugues",
                "mood": round(0.52 if is_minor else 0.30, 2),
                "defaultInstrument": "strings" if num_i % 2 == 0 else "woodwinds",
                "key": parsed["meta"]["key"],
                "transpose": parsed["meta"]["transpose"],
                "bpm": parsed["meta"]["bpm"],
                "timeSignature": parsed["meta"]["timeSignature"],
                "meterGroup": parsed["meterGroup"],
                "totalBeats": parsed["totalBeats"],
                "pitchRange": parsed["pitchRange"],
                "description": f"Opening two-part contrapuntal exposition of Invention No. {num_i} in {parsed['meta']['key']} ({bwv}).",
                "parts": parsed["parts"],
                "source": "humdrum-inventions",
                "ring": "outer",
                "isFugue": True,
                "rhythmicDensity": parsed["rhythmicDensity"],
            })

    # 4. Import The Art of Fugue (Contrapunctus I–XIV)
    aof_dir = corpora_dir / "art-of-the-fugue" / "kern"
    if aof_dir.exists():
        for fp in sorted(aof_dir.glob("artfugue-*.krn"))[:14]:
            stem = fp.stem
            m_re = re.match(r"^artfugue-0*(\d+)", stem)
            if not m_re:
                continue
            num_i = int(m_re.group(1))
            parsed = parse_kern_excerpt(fp, max_beats=16.0, min_beats=8.0)
            if not parsed:
                continue
            mid = f"bach-aof-{num_i:02d}"
            if mid in seen_ids:
                continue
            seen_ids.add(mid)
            imported.append({
                "id": mid,
                "exNumber": f"BWV 1080.{num_i}",
                "name": f"Art of Fugue · Contrapunctus {num_i}",
                "opera": "The Art of Fugue",
                "family": "organ",
                "mood": 0.70,
                "defaultInstrument": "brass" if num_i % 3 == 0 else "strings",
                "key": parsed["meta"]["key"],
                "transpose": parsed["meta"]["transpose"],
                "bpm": parsed["meta"]["bpm"],
                "timeSignature": parsed["meta"]["timeSignature"],
                "meterGroup": parsed["meterGroup"],
                "totalBeats": parsed["totalBeats"],
                "pitchRange": parsed["pitchRange"],
                "description": f"Opening fugue subject of Contrapunctus {num_i} from Die Kunst der Fuge (BWV 1080).",
                "parts": parsed["parts"],
                "source": "humdrum-aof",
                "ring": "outer",
                "isFugue": True,
                "rhythmicDensity": parsed["rhythmicDensity"],
            })

    all_motives = curated + imported

    journeys_map = {
        "stretto": [m["id"] for m in all_motives if m.get("isFugue") or m["family"] in ("fugues", "organ")],
        "wtc": [m["id"] for m in all_motives if "Well-Tempered" in m["opera"]],
        "counterpoint": [m["id"] for m in all_motives if m["family"] in ("fugues", "organ")],
        "instrumental": [m["id"] for m in all_motives if m["family"] in ("preludes", "solo", "concertos")],
        "sacred": [m["id"] for m in all_motives if m["family"] in ("chorales", "organ")],
    }

    transitions = build_contrapuntal_transitions(all_motives, journeys_map)

    # Write updated motives.json & transitions.json
    (PACK_DIR / "motives.json").write_text(
        json.dumps(all_motives, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (PACK_DIR / "transitions.json").write_text(
        json.dumps(transitions, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # Update bach/pack.json with Stretto + WTC journeys
    pack_meta = json.loads((PACK_DIR / "pack.json").read_text(encoding="utf-8"))
    pack_meta["journeys"] = [
        {"id": "markov", "label": "Contrapuntal Match"},
        {"id": "stretto", "label": "Fugue Stretto (5th Answer)"},
        {"id": "wtc", "label": "The 48 (WTC I & II)"},
        {"id": "counterpoint", "label": "Art of Fugue & Organ"},
        {"id": "instrumental", "label": "Brandenburg, Goldberg & Solo"},
        {"id": "sacred", "label": "Sacred & Chorales"},
        {"id": "free", "label": "Free Atmosphere"},
    ]
    pack_meta["openers"]["stretto"] = ["bach-art-of-fugue", "bach-wtc1-cm-fugue", "bach-little-fugue", "bach-wtc1f01"]
    pack_meta["openers"]["wtc"] = ["bach-wtc1-c", "bach-wtc1f01", "bach-wtc1f02", "bach-wtc2f01"]
    (PACK_DIR / "pack.json").write_text(
        json.dumps(pack_meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # Update count label in public/data/packs/index.json
    idx = json.loads(PACKS_INDEX.read_text(encoding="utf-8"))
    for entry in idx:
        if entry["id"] == "bach":
            entry["name"] = f"Bach · The 48, Fugues & Suites ({len(all_motives)})"
    PACKS_INDEX.write_text(json.dumps(idx, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Expanded Bach pack to {len(all_motives)} motifs ({len(curated)} inner, {len(imported)} outer) and {transitions['stats']['uniqueTransitions']} contrapuntal transitions!")


if __name__ == "__main__":
    main()
