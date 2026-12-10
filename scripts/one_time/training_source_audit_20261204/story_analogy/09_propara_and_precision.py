"""(a) ProPara provenance of the `propara` domain against all three official ProPara splits
(downloaded to upstream_check/propara from github.com/allenai/propara, data/emnlp18, commit
51a3cccbedcbe5f92276f9925e0ce1e6ec4247bb) and (b) a seeded random sample of four-word benchmark
matches for manual precision inspection.
"""
import json
import os
import random
import re
from collections import Counter, defaultdict

from common import HF_CSV, OUT, RAW, SCRATCH, load_pairs

rows = load_pairs(HF_CSV)
out = {}
sent_split = re.compile(r"(?<=[.!?])\s+")


def key(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


# ---- (a)
win = {}
skey = {}
stats = {}
for split in ("train", "dev", "test"):
    p = os.path.join(SCRATCH, "upstream_check", "propara", f"grids.v1.{split}.json")
    paras = [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    ns = 0
    for d in paras:
        ss = d["sentence_texts"]
        ns += len(ss)
        for i, s in enumerate(ss):
            skey.setdefault(key(s), (split, d["para_id"]))
            if i + 1 < len(ss):
                win.setdefault(key(ss[i] + ss[i + 1]), (split, d["para_id"], i))
    stats[split] = {"paragraphs": len(paras), "sentences": ns}
out["propara_official_splits"] = stats
R = [r for r in rows if r["domain"] == "propara"]
cat = Counter()
split_c = Counter()
para_groups = defaultdict(list)
unmatched = []
for r in R:
    k = key(r["s1"])
    if k in win:
        cat["s1 == two adjacent sentences of an official ProPara paragraph"] += 1
        split_c[win[k][0]] += 1
        para_groups[win[k][:2]].append(r["row"])
    else:
        ss = [s for s in sent_split.split(r["s1"]) if s.strip()]
        hits = [skey[key(s)] for s in ss if key(s) in skey]
        if hits and len(hits) == len(ss):
            cat["s1 sentences all official, but not an adjacent window"] += 1
        elif hits:
            cat["s1 contains some official sentence"] += 1
        else:
            cat["s1 has no sentence found in official ProPara (train+dev+test)"] += 1
            unmatched.append(r)
out["propara_rows"] = len(R)
out["s1_provenance"] = dict(cat)
out["matched_s1_by_official_split"] = dict(split_c)
out["official_paragraphs_covered"] = len(para_groups)
v = sorted(len(x) for x in para_groups.values())
out["rows_per_official_paragraph"] = {"min": v[0], "median": v[len(v) // 2], "max": v[-1]}
out["s2_equal_to_official_window"] = sum(1 for r in R if key(r["s2"]) in win)
# scores by provenance
def mean(x):
    return round(sum(x) / len(x), 3) if x else None
m_rows = [r for r in R if key(r["s1"]) in win]
out["mean_scores"] = {
    "matched": {"n": len(m_rows), "entity": mean([float(r["entity"]) for r in m_rows]), "relation": mean([float(r["relation"]) for r in m_rows])},
    "no_official_sentence": {"n": len(unmatched), "entity": mean([float(r["entity"]) for r in unmatched]), "relation": mean([float(r["relation"]) for r in unmatched])},
}
random.seed(617)
out["unmatched_random_examples"] = [{"row": r["row"], "s1": r["s1"], "s2": r["s2"]} for r in random.sample(unmatched, 8)]
with open(os.path.join(OUT, "09_propara_paragraph_groups.tsv"), "w") as f:
    f.write("row\tpropara_split\tpara_id\n")
    for (sp, pid), rr in sorted(para_groups.items()):
        for i in rr:
            f.write(f"{i}\t{sp}\t{pid}\n")

# ---- (b) precision sample of four-word matches
tok_re = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")


def toks(s):
    return tok_re.findall(s.lower())


def stem(w):
    w = w.lower()
    if w.endswith("'s"):
        w = w[:-2]
    for suf, rep in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", ""), ("ly", "")):
        if w.endswith(suf) and len(w) - len(suf) + len(rep) >= 3:
            w = w[: len(w) - len(suf)] + rep
            break
    if len(w) > 3 and w.endswith("e"):
        w = w[:-1]
    if len(w) > 3 and w[-1] == w[-2] and w[-1] not in "aeiou":
        w = w[:-1]
    return w


idx = {}
for f in ("s1", "s2"):
    d = defaultdict(set)
    for r in rows:
        for w in set(toks(r[f])):
            d[stem(w)].add(r["row"])
    idx[f] = d


def rows_with(words, f):
    need = [stem(w) for term in words for w in toks(term)]
    sets = sorted((idx[f].get(w, set()) for w in need), key=len)
    res = set(sets[0])
    for s in sets[1:]:
        res &= s
    return res


matches = defaultdict(list)
for name in ("sat", "u2", "u4", "scan"):
    for split in ("test", "valid"):
        p = os.path.join(RAW, "relbert_analogy_questions", "dataset", name, f"{split}.jsonl")
        for i, line in enumerate(open(p, encoding="utf-8")):
            q = json.loads(line)
            ans = q["choice"][q["answer"]]
            hit = (rows_with(q["stem"], "s1") & rows_with(ans, "s2")) | (rows_with(q["stem"], "s2") & rows_with(ans, "s1"))
            for h in hit:
                matches[h].append((f"{name}/{split}/{i}", q["stem"], ans))
wa = sorted(h for h in matches if rows[h]["domain"] == "wordanalogy")
out["wordanalogy_rows_with_four_word_match"] = len(wa)
out["matches_per_flagged_row"] = dict(sorted(Counter(len(matches[h]) for h in wa).items()))
by_bench = Counter()
for h in wa:
    for b in {m[0].split("/")[0] for m in matches[h]}:
        by_bench[b] += 1
out["flagged_wordanalogy_rows_by_benchmark"] = dict(by_bench)
sample = random.sample(wa, 15)
out["precision_sample"] = [
    {"row": h, "s1": rows[h]["s1"], "s2": rows[h]["s2"], "entity": rows[h]["entity"], "relation": rows[h]["relation"],
     "matched": matches[h][:2]} for h in sample
]
non_wa = sorted(h for h in matches if rows[h]["domain"] != "wordanalogy")
out["non_wordanalogy_matches_sample"] = [
    {"row": h, "domain": rows[h]["domain"], "s1": rows[h]["s1"], "s2": rows[h]["s2"], "matched": matches[h][:1]}
    for h in random.sample(non_wa, min(6, len(non_wa)))
]
with open(os.path.join(OUT, "09_propara_and_precision.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
