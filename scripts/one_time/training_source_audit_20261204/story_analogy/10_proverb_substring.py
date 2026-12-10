"""Substring check: do ARN proverbs / AnaloBench one-sentence stories occur INSIDE StoryAnalogy stories
(punctuation-stripped, lowercase)? Complements 07_overlap.py part A (whole-text and whole-sentence equality)."""
import csv
import json
import os
import re

from common import HF_CSV, OUT, RAW, load_pairs, norm

rows = load_pairs(HF_CSV)
punct = re.compile(r"[^a-z0-9 ]+")
ws = re.compile(r"\s+")


def n2(s):
    return ws.sub(" ", punct.sub(" ", norm(s))).strip()


stories = []
for r in rows:
    stories.append((r["row"], "s1", r["domain"], " " + n2(r["s1"]) + " "))
    stories.append((r["row"], "s2", r["domain"], " " + n2(r["s2"]) + " "))
big = "\n".join(s[3] for s in stories)

csv.field_size_limit(10 ** 9)
out = {}
with open(os.path.join(RAW, "arn_zenodo_11044026", "arn.csv"), newline="", encoding="utf-8") as f:
    arn = list(csv.DictReader(f))
needles = {"ARN proverb": sorted({a["proverb"] for a in arn if a["proverb"].strip()})}
opt_re = re.compile(r"(?:^|\n)([A-Z])\. ")
ab = set()
for fn in ("AnaloBench-T1-Subset-S1.csv", "AnaloBench-T1-Full-S1.csv"):
    with open(os.path.join(RAW, "analobench", fn), newline="", encoding="utf-8") as f:
        for a in csv.DictReader(f):
            ab.add(a["Sentence"])
            parts = opt_re.split(a["Options"])
            for i in range(2, len(parts), 2):
                ab.add(parts[i].strip())
needles["AnaloBench S1 sentence/option"] = sorted(ab)

for name, lst in needles.items():
    hits = []
    for t in lst:
        k = n2(t)
        if len(k.split()) < 4:
            continue
        if (" " + k + " ") in big:
            where = [(s[0], s[1], s[2]) for s in stories if (" " + k + " ") in s[3]]
            hits.append({"benchmark_text": t, "storyanalogy_occurrences": where[:5], "n": len(where)})
    out[name] = {"distinct_texts_checked(>=4 words)": sum(1 for t in lst if len(n2(t).split()) >= 4),
                 "distinct_texts_total": len(lst), "found_as_substring": len(hits), "hits": hits}
    for h in hits:
        for row, f, dm in h["storyanalogy_occurrences"][:1]:
            h["example_row"] = {"row": row, "s1": rows[row]["s1"], "s2": rows[row]["s2"], "domain": dm,
                                "entity": rows[row]["entity"], "relation": rows[row]["relation"]}
with open(os.path.join(OUT, "10_proverb_substring.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
