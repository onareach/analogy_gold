"""Source-story sharing, duplicates, and connected components for group-aware partitioning."""
import json
import os
import re
from collections import Counter, defaultdict

from common import HF_CSV, OUT, load_pairs, norm

rows = load_pairs(HF_CSV)
out = {}
doms = sorted({r["domain"] for r in rows})

# exact duplicates
pair_c = Counter((r["s1"], r["s2"]) for r in rows)
out["exact_duplicate_pair_rows"] = sum(v - 1 for v in pair_c.values() if v > 1)
out["exact_duplicate_pair_groups"] = [
    {"s1": k[0], "s2": k[1], "n": v, "rows": [(r["row"], r["entity"], r["relation"], r["domain"]) for r in rows if (r["s1"], r["s2"]) == k]}
    for k, v in pair_c.items() if v > 1
]
npair_c = Counter((norm(r["s1"]), norm(r["s2"])) for r in rows)
out["normalized_duplicate_pair_rows"] = sum(v - 1 for v in npair_c.values() if v > 1)
unordered = Counter(frozenset((norm(r["s1"]), norm(r["s2"]))) for r in rows)
out["unordered_normalized_duplicate_pair_rows"] = sum(v - 1 for v in unordered.values() if v > 1)
out["rows_where_s1_equals_s2_normalized"] = [r["row"] for r in rows if norm(r["s1"]) == norm(r["s2"])]


def dist(counter):
    """Distribution of group sizes: {size: number of groups}."""
    return dict(sorted(Counter(counter.values()).items()))


for label, fn in (("exact", lambda s: s), ("normalized", norm)):
    s1c = Counter(fn(r["s1"]) for r in rows)
    s2c = Counter(fn(r["s2"]) for r in rows)
    d = {
        "distinct_s1": len(s1c),
        "distinct_s2": len(s2c),
        "pairs_per_s1_distribution": dist(s1c),
        "pairs_per_s2_distribution": dist(s2c),
        "rows_whose_s1_is_shared": sum(v for v in s1c.values() if v > 1),
        "rows_whose_s2_is_shared": sum(v for v in s2c.values() if v > 1),
        "texts_appearing_as_both_s1_and_s2": len(set(s1c) & set(s2c)),
        "distinct_story_texts_overall": len(set(s1c) | set(s2c)),
    }
    by = {}
    for dm in doms:
        sub = [r for r in rows if r["domain"] == dm]
        a = Counter(fn(r["s1"]) for r in sub)
        b = Counter(fn(r["s2"]) for r in sub)
        by[dm] = {
            "rows": len(sub),
            "distinct_s1": len(a),
            "distinct_s2": len(b),
            "pairs_per_s1_distribution": dist(a),
            "pairs_per_s2_distribution": dist(b),
            "texts_as_both_s1_and_s2": len(set(a) & set(b)),
        }
    d["by_domain"] = by
    # stories shared across domains
    where = defaultdict(set)
    for r in rows:
        where[fn(r["s1"])].add(r["domain"])
        where[fn(r["s2"])].add(r["domain"])
    d["story_texts_in_more_than_one_domain"] = sum(1 for v in where.values() if len(v) > 1)
    out[label] = d

# examples of shared s1
s1c = Counter(norm(r["s1"]) for r in rows)
ex = []
for k, v in s1c.most_common(6):
    ex.append({"s1_norm": k, "n": v, "rows": [(r["row"], r["domain"], r["entity"], r["relation"], r["s2"]) for r in rows if norm(r["s1"]) == k]})
out["most_shared_s1_examples"] = ex
both = set(norm(r["s1"]) for r in rows) & set(norm(r["s2"]) for r in rows)
out["s1_s2_cross_examples"] = [
    {"text": t, "as_s1_rows": [r["row"] for r in rows if norm(r["s1"]) == t], "as_s2_rows": [r["row"] for r in rows if norm(r["s2"]) == t]}
    for t in sorted(both)[:5]
]

# connected components on normalized story text (union-find): rows sharing any story text
parent = {}


def find(x):
    while parent.setdefault(x, x) != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[ra] = rb


for r in rows:
    union(("t", norm(r["s1"])), ("t", norm(r["s2"])))
comp_rows = Counter(find(("t", norm(r["s1"]))) for r in rows)
out["components_exact_text_sharing"] = {
    "n_components": len(comp_rows),
    "rows_per_component_distribution": dist(comp_rows),
    "rows_in_multi_row_components": sum(v for v in comp_rows.values() if v > 1),
}

# ---- sentence-level sharing: stories are ~2 sentences; ProPara/ROC sources are sliding windows
# of consecutive sentences, so different s1 can share a sentence (hidden grouping).
sent_split = re.compile(r"(?<=[.!?])\s+")


def sents(s):
    return [norm(x) for x in sent_split.split(s.strip()) if x.strip()]


out["sentences_per_story"] = {
    "s1": dict(sorted(Counter(len(sents(r["s1"])) for r in rows).items())),
    "s2": dict(sorted(Counter(len(sents(r["s2"])) for r in rows).items())),
}
sent_by_dom = {}
for dm in doms:
    sub = [r for r in rows if r["domain"] == dm]
    distinct_s1 = {norm(r["s1"]) for r in sub}
    sc = Counter()
    for t in distinct_s1:
        for s in set(sents(t)):
            sc[s] += 1
    shared = {s for s, v in sc.items() if v > 1}
    n_s1_with_shared = sum(1 for t in distinct_s1 if any(s in shared for s in sents(t)))
    sent_by_dom[dm] = {
        "distinct_s1": len(distinct_s1),
        "distinct_s1_sentences": len(sc),
        "s1_sentences_used_in_more_than_one_distinct_s1": len(shared),
        "distinct_s1_sharing_a_sentence_with_another_s1": n_s1_with_shared,
        "top_shared_sentences": sc.most_common(3),
    }
out["s1_sentence_sharing_by_domain"] = sent_by_dom

# components when s1 stories sharing a full sentence are also linked (only s1 sentences, min 4 words)
parent = {}
for r in rows:
    a = ("t", norm(r["s1"]))
    union(a, ("t", norm(r["s2"])))
    for s in set(sents(r["s1"])):
        if len(s.split()) >= 4:
            union(a, ("s", s))
comp2 = Counter(find(("t", norm(r["s1"]))) for r in rows)
comp2_dom = defaultdict(Counter)
for r in rows:
    comp2_dom[r["domain"]][find(("t", norm(r["s1"])))] += 1
big = sorted(comp2.values(), reverse=True)[:10]
out["components_text_or_s1_sentence_sharing"] = {
    "n_components": len(comp2),
    "rows_in_multi_row_components": sum(v for v in comp2.values() if v > 1),
    "largest_components_rows": big,
    "size_buckets": {
        "1": sum(1 for v in comp2.values() if v == 1),
        "2-5": sum(1 for v in comp2.values() if 2 <= v <= 5),
        "6-20": sum(1 for v in comp2.values() if 6 <= v <= 20),
        "21-100": sum(1 for v in comp2.values() if 21 <= v <= 100),
        ">100": sum(1 for v in comp2.values() if v > 100),
    },
    "by_domain_components": {dm: len(c) for dm, c in comp2_dom.items()},
    "by_domain_largest": {dm: sorted(c.values(), reverse=True)[:5] for dm, c in comp2_dom.items()},
}

# write a group-id table usable for partitioning (row -> component ids)
parent_a = {}
parent = parent_a
for r in rows:
    union(("t", norm(r["s1"])), ("t", norm(r["s2"])))
ids_a = {}
with open(os.path.join(OUT, "03_group_ids.tsv"), "w", encoding="utf-8") as f:
    f.write("row\tdomain\tgroup_text\tgroup_text_or_sentence\n")
    roots_a = [find(("t", norm(r["s1"]))) for r in rows]
    parent = {}
    for r in rows:
        a = ("t", norm(r["s1"]))
        union(a, ("t", norm(r["s2"])))
        for s in set(sents(r["s1"])):
            if len(s.split()) >= 4:
                union(a, ("s", s))
    roots_b = [find(("t", norm(r["s1"]))) for r in rows]
    ida, idb = {}, {}
    for r, ra, rb in zip(rows, roots_a, roots_b):
        ga = ida.setdefault(ra, len(ida))
        gb = idb.setdefault(rb, len(idb))
        f.write(f"{r['row']}\t{r['domain']}\tT{ga:05d}\tS{gb:05d}\n")
out["group_id_table"] = {"path": os.path.join(OUT, "03_group_ids.tsv"), "n_group_text": len(ida), "n_group_text_or_sentence": len(idb)}

with open(os.path.join(OUT, "03_groups.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
