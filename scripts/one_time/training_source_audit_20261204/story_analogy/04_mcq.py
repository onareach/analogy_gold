"""Link the 360 multiple-choice questions back to StoryAnalogy.csv rows and characterise distractors."""
import json
import os
import re
from collections import Counter, defaultdict

from common import GH_MCQ, HF_CSV, OUT, load_mcq, load_pairs, norm, quantile

rows = load_pairs(HF_CSV)
m = load_mcq(GH_MCQ)
out = {}

s1_idx = defaultdict(list)
s2_idx = defaultdict(list)
pair_idx = {}
for r in rows:
    r["ent"], r["rel"] = float(r["entity"]), float(r["relation"])
    s1_idx[r["s1"]].append(r)
    s2_idx[r["s2"]].append(r)
    pair_idx[(r["s1"], r["s2"])] = r

# source/target linkage
link = Counter()
dom = Counter()
ents, rels = [], []
mcq_rows = []
unlinked = []
for qi, q in enumerate(m):
    tgt = q["choices"][q["answer"]]
    r = pair_idx.get((q["source"], tgt))
    if r is not None:
        link["source=s1,target=s2 (same CSV row)"] += 1
    else:
        r = pair_idx.get((tgt, q["source"]))
        if r is not None:
            link["source=s2,target=s1 (same CSV row, reversed)"] += 1
    if r is None:
        link["no CSV row with this (source,target)"] += 1
        unlinked.append({"q": qi, "source_in_s1": q["source"] in s1_idx, "source_in_s2": q["source"] in s2_idx,
                         "target_in_s1": tgt in s1_idx, "target_in_s2": tgt in s2_idx, "source": q["source"], "target": tgt})
        continue
    dom[r["domain"]] += 1
    ents.append(r["ent"])
    rels.append(r["rel"])
    mcq_rows.append(r["row"])
out["source_target_linkage"] = dict(link)
out["unlinked_examples"] = unlinked[:5]
out["question_domains"] = dict(dom)
out["linked_distinct_csv_rows"] = len(set(mcq_rows))
out["linked_entity_range"] = [min(ents), max(ents)] if ents else None
out["linked_relation_range"] = [min(rels), max(rels)] if rels else None
out["linked_satisfy_ent_lt_1_and_rel_gt_2"] = sum(1 for e, r in zip(ents, rels) if e < 1.0 and r > 2.0)
out["linked_satisfy_ent_le_1_and_rel_ge_2"] = sum(1 for e, r in zip(ents, rels) if e <= 1.0 and r >= 2.0)

# how many CSV rows satisfy the stated criterion, per domain
crit = Counter(r["domain"] for r in rows if r["ent"] < 1.0 and r["rel"] > 2.0)
out["csv_rows_ent_lt_1_rel_gt_2_by_domain"] = dict(crit)
out["csv_rows_ent_lt_1_rel_gt_2_total"] = sum(crit.values())
out["csv_rows_ent_lt_1_rel_gt_2_excluding_rocstories"] = sum(v for k, v in crit.items() if k != "rocstories")
crit2 = Counter(r["domain"] for r in rows if r["ent"] <= 1.0 and r["rel"] >= 2.0)
out["csv_rows_ent_le_1_rel_ge_2_by_domain"] = dict(crit2)
mset = set(mcq_rows)
out["criterion_rows_not_used_in_mcq_by_domain"] = dict(
    Counter(r["domain"] for r in rows if r["ent"] < 1.0 and r["rel"] > 2.0 and r["row"] not in mset)
)

# distractor provenance
tok = re.compile(r"[a-z0-9']+")


def toks(s):
    return tok.findall(s.lower())


prov = defaultdict(Counter)
dist_dom = defaultdict(Counter)
same_dom = defaultdict(Counter)
overlap = defaultdict(list)
for q in m:
    tgt = q["choices"][q["answer"]]
    r0 = pair_idx.get((q["source"], tgt)) or pair_idx.get((tgt, q["source"]))
    src_t = set(toks(q["source"]))
    for c, t in zip(q["choices"], q["types"]):
        in1, in2 = c in s1_idx, c in s2_idx
        where = "s1 only" if in1 and not in2 else "s2 only" if in2 and not in1 else "both" if in1 and in2 else "not in CSV"
        prov[t][where] += 1
        cand = (s1_idx.get(c) or []) + (s2_idx.get(c) or [])
        if cand:
            dist_dom[t][cand[0]["domain"]] += 1
            if r0 is not None:
                same_dom[t]["same domain as question" if cand[0]["domain"] == r0["domain"] else "different domain"] += 1
        ct = set(toks(c))
        if ct:
            overlap[t].append(len(ct & src_t) / len(ct | src_t))
out["choice_provenance_by_type"] = {k: dict(v) for k, v in prov.items()}
out["choice_domain_by_type"] = {k: dict(v) for k, v in dist_dom.items()}
out["choice_same_domain_as_question"] = {k: dict(v) for k, v in same_dom.items()}
out["jaccard_token_overlap_with_source_by_type"] = {
    k: {"median": round(quantile(sorted(v), 0.5), 3), "p90": round(quantile(sorted(v), 0.9), 3), "max": round(max(v), 3)}
    for k, v in overlap.items()
}

# is a 'noun' distractor ever the source's own s1-neighbour (i.e. from the same ProPara window)?
allc = Counter(c for q in m for c in q["choices"])
out["choices_used_in_more_than_one_question"] = sum(1 for v in allc.values() if v > 1)
tc = Counter(q["choices"][q["answer"]] for q in m)
out["targets_used_in_more_than_one_question"] = sum(1 for v in tc.values() if v > 1)
out["targets_also_used_as_distractor_elsewhere"] = sum(
    1 for t in tc if any(t in q["choices"] and q["choices"][q["answer"]] != t for q in m)
)
out["sources_also_appearing_as_choice"] = sum(1 for q in m if q["source"] in allc)

# CSV rows touched by the MCQ set in any role (to exclude from training if MCQ is used as an evaluation)
touched_texts = {q["source"] for q in m} | set(allc)
touched_rows = [r["row"] for r in rows if r["s1"] in touched_texts or r["s2"] in touched_texts]
out["csv_rows_sharing_any_story_text_with_mcq"] = len(touched_rows)
out["csv_rows_sharing_any_story_text_with_mcq_by_domain"] = dict(Counter(rows[i]["domain"] for i in touched_rows))
with open(os.path.join(OUT, "04_mcq_touched_rows.txt"), "w") as f:
    f.write("\n".join(map(str, touched_rows)) + "\n")
with open(os.path.join(OUT, "04_mcq_target_rows.txt"), "w") as f:
    f.write("\n".join(map(str, sorted(set(mcq_rows)))) + "\n")

with open(os.path.join(OUT, "04_mcq.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
