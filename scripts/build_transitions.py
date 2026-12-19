#!/usr/bin/env python3
"""
Builds public/data/transitions.json from Peter Billam's scene-by-scene Ring Cycle
motif sequences (37 scenes across Das Rheingold, Die Walküre, Siegfried, and
Götterdämmerung), mapping all Donington/Mann/Collingwood/Wolzogen codes to the
motif IDs in public/data/motives.json.

Usage:
  python3 scripts/build_transitions.py [path/to/billam/index.html]
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOTIVES_PATH = ROOT / "public" / "data" / "motives.json"
OUTPUT_PATH = ROOT / "public" / "data" / "transitions.json"

# Maps Billam canonical codes that were deduplicated in favor of the 23 Cooke motifs
BILLAM_TO_COOKE = {
    "d1": "ex-6",    # Nature (Definitive)
    "d2": "ex-7",    # The Rhine
    "d3": "ex-8",    # Erda
    "d4": "ex-10",   # Erda — Twilight of the Gods
    "d26": "ex-22",  # The Rhinemaidens
    "d27": "ex-23",  # The Woodbird
    "d27a": "ex-24", # The Woodbird (Segment)
    "d29": "ex-16",  # Forest Murmurs (Definitive)
    "d44": "ex-17",  # The Gold
    "d45": "ex-21",  # The Sword
    "d46": "ex-18",  # Donner
    "d60": "ex-1",   # Hunding
    "d64": "ex-19",  # The Rainbow Bridge
}

OPERA_VARS = [
    ("rheingold", "rhein", "Das Rheingold"),
    ("walkure", "walk", "Die Walküre"),
    ("siegfried", "sieg", "Siegfried"),
    ("gotterdammerung", "gott", "Götterdämmerung"),
]


def parse_alias_maps(raw: str) -> dict:
    """Parse m2d, c2d, w2d alias tables from Billam's index.html."""
    aliases = {}
    for m in re.finditer(r"(?:extra_)?[mcw]2d\['([a-z0-9]+)'\]\s*=\s*'([a-z0-9]+)'", raw):
        aliases[m.group(1)] = m.group(2)
    return aliases


def resolve_motif_id(code: str, aliases: dict, valid_ids: set):
    """Resolve a raw scene code (e.g. 'm8', 'w21', 'd63') to a motives.json ID."""
    # Follow alias chain if present
    canon = aliases.get(code, code)
    # Direct Cooke replacement
    if canon in BILLAM_TO_COOKE and BILLAM_TO_COOKE[canon] in valid_ids:
        return BILLAM_TO_COOKE[canon]
    # Direct pjb-<canon>
    if f"pjb-{canon}" in valid_ids:
        return f"pjb-{canon}"
    # Try original code before aliasing
    if f"pjb-{code}" in valid_ids:
        return f"pjb-{code}"
    # Fallback: strip trailing variant letter (e.g. d68a -> d68, m13a -> m13)
    base = re.sub(r"[a-z]$", "", canon)
    if base in BILLAM_TO_COOKE and BILLAM_TO_COOKE[base] in valid_ids:
        return BILLAM_TO_COOKE[base]
    if f"pjb-{base}" in valid_ids:
        return f"pjb-{base}"
    return None


OPERA_PREFIXES = {
    "rhe": "rheingold",
    "wal": "walkure",
    "sie": "siegfried",
    "got": "gotterdammerung",
}


def extract_opera_scenes(raw: str):
    """Extract ordered motif sequences grouped by opera using bars.html# anchors."""
    scenes_by_opera = {k: [] for k, _, _ in OPERA_VARS}
    pattern = re.compile(
        r"\[((?:'[dmcw]\d+[a-z]?'[\s,]*)+)\]\s*,\s*'bars\s*<A\s+HREF=\"bars\.html#(rhe|wal|sie|got)_",
        re.IGNORECASE,
    )
    for seq_body, prefix in pattern.findall(raw):
        opera_key = OPERA_PREFIXES[prefix.lower()]
        tokens = re.findall(r"'([dmcw]\d+[a-z]?)'", seq_body)
        if tokens:
            scenes_by_opera[opera_key].append(tokens)
    return scenes_by_opera


def build_graph(html_path: Path):
    motives = json.loads(MOTIVES_PATH.read_text(encoding="utf-8"))
    valid_ids = {m["id"] for m in motives}

    raw = html_path.read_text(encoding="utf-8", errors="ignore")
    aliases = parse_alias_maps(raw)
    scenes_by_opera = extract_opera_scenes(raw)

    full_transitions = defaultdict(lambda: defaultdict(int))
    cooccurrence = defaultdict(lambda: defaultdict(int))
    operas_out = {}

    total_scenes = 0
    total_steps = 0
    total_edges = 0
    unmapped = set()

    for opera_key, _, opera_title in OPERA_VARS:
        opera_trans = defaultdict(lambda: defaultdict(int))
        opera_motifs = set()
        scenes = scenes_by_opera.get(opera_key, [])
        total_scenes += len(scenes)

        for raw_seq in scenes:
            resolved = []
            for code in raw_seq:
                mid = resolve_motif_id(code, aliases, valid_ids)
                if mid:
                    resolved.append(mid)
                else:
                    unmapped.add(code)

            total_steps += len(resolved)
            opera_motifs.update(resolved)

            # Directed Markov transitions (skip immediate self-loops)
            for a, b in zip(resolved, resolved[1:]):
                if a != b:
                    full_transitions[a][b] += 1
                    opera_trans[a][b] += 1
                    total_edges += 1

            # Scene co-occurrence (symmetric)
            unique_in_scene = sorted(set(resolved))
            for i, a in enumerate(unique_in_scene):
                for b in unique_in_scene[i + 1 :]:
                    cooccurrence[a][b] += 1
                    cooccurrence[b][a] += 1

        operas_out[opera_key] = {
            "title": opera_title,
            "scenes": len(scenes),
            "motifs": sorted(opera_motifs),
            "transitions": {k: dict(v) for k, v in sorted(opera_trans.items())},
        }

    # Add gentle thematic links for Cooke variants that share a root (e.g. ex-5 <-> ex-6, ex-14 -> ex-15 -> ex-16)
    cooke_chains = [
        ("ex-5", "ex-6"), ("ex-6", "ex-7"), ("ex-7", "ex-22"),
        ("ex-14", "ex-15"), ("ex-15", "ex-16"), ("ex-16", "ex-23"),
        ("ex-8", "ex-10"), ("ex-10", "ex-11"), ("ex-12", "ex-13"),
        ("ex-17", "ex-18"), ("ex-18", "ex-19"), ("ex-19", "ex-21"),
        ("ex-5", "ex-20"), ("ex-2", "pjb-d63"), ("ex-3", "pjb-d8"),
        ("ex-4", "ex-21"),
    ]
    for a, b in cooke_chains:
        if a in valid_ids and b in valid_ids:
            full_transitions[a][b] += 1
            cooccurrence[a][b] += 1
            cooccurrence[b][a] += 1

    unique_edge_count = sum(len(v) for v in full_transitions.values())
    payload = {
        "stats": {
            "scenes": total_scenes,
            "steps": total_steps,
            "uniqueTransitions": unique_edge_count,
            "connectedMotifs": len(full_transitions),
        },
        "full": {k: dict(v) for k, v in sorted(full_transitions.items())},
        "cooccurrence": {k: dict(v) for k, v in sorted(cooccurrence.items())},
        "operas": operas_out,
    }

    OUTPUT_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT_PATH}")
    print(
        f"  Scenes: {total_scenes} | Steps: {total_steps} | "
        f"Unique transitions: {unique_edge_count} | Connected motifs: {len(full_transitions)}"
    )
    for k, v in operas_out.items():
        print(f"  - {v['title']:18s}: {v['scenes']:2d} scenes, {len(v['motifs']):3d} motifs")
    if unmapped:
        print("  Unmapped codes:", sorted(unmapped))


if __name__ == "__main__":
    default_html = Path("./billam_motifs/index.html")
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else default_html
    if not target.exists():
        print(f"Error: {target} not found. Pass path to Billam index.html.", file=sys.stderr)
        sys.exit(1)
    build_graph(target)
