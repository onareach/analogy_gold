"""Shared paths and loaders for the StoryAnalogy audit (standard library only)."""
import csv
import json
import os
import re

PROJECT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
RAW = os.path.join(PROJECT, "data", "raw")
RETAINED = os.path.join(RAW, "story_analogy")
SCRATCH = os.path.join(PROJECT, "data", "exports", "training_source_audit", "story_analogy")
OUT = os.path.join(SCRATCH, "out")
os.makedirs(OUT, exist_ok=True)

HF_CSV = os.path.join(RETAINED, "huggingface_JoeyCheng_story_analogy", "StoryAnalogy.csv")
GH_CSV = os.path.join(RETAINED, "github_loginaway_StoryAnalogy", "src", "data", "StoryAnalogy.csv")
GH_MCQ = os.path.join(RETAINED, "github_loginaway_StoryAnalogy", "src", "data", "storyanalogy_multiple_choice.json")

csv.field_size_limit(10 ** 9)


def load_pairs(path=HF_CSV):
    """Return list of dict rows (strings as published) with an added 0-based 'row' index."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for i, r in enumerate(rows):
        r["row"] = i
    return rows


def load_mcq(path=GH_MCQ):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


_ws = re.compile(r"\s+")


def norm(s):
    """Conservative normalisation: Unicode-agnostic lowercase, collapse whitespace, strip."""
    return _ws.sub(" ", (s or "").strip()).lower()


def quantile(sorted_vals, q):
    """Linear-interpolation quantile (same as numpy default) on a pre-sorted list."""
    n = len(sorted_vals)
    if n == 0:
        return float("nan")
    pos = q * (n - 1)
    lo = int(pos)
    hi = min(lo + 1, n - 1)
    frac = pos - lo
    return sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac


def alpha(ent, rel):
    """Paper's analogy score as computed in practice: RelSim / (1 + EntSim)."""
    return rel / (1.0 + ent)
