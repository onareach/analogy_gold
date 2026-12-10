"""Extra checks and representative examples.

1. Per-split (test / valid) breakdown of the four-word benchmark match for SAT/U2/U4/SCAN.
2. Stem-pair co-occurrence inside one story: wordanalogy vs. other domains (control).
3. Share of wordanalogy rows attributable to a SAT/U2/U4/SCAN pair, incl. by RelSim band.
4. ProPara provenance: what the unmatched `propara` s1 look like.
5. MCQ: do 'noun' distractors share a sentence with the source story?
6. Representative examples (deterministic: lowest row index meeting each criterion).
"""
import json
import os
import re
from collections import Counter, defaultdict

from common import GH_MCQ, HF_CSV, OUT, RAW, alpha, load_mcq, load_pairs, norm

rows = load_pairs(HF_CSV)
for r in rows:
    r["ent"], r["rel"] = float(r["entity"]), float(r["relation"])
out = {}
tok_re = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")
sent_split = re.compile(r"(?<=[.!?])\s+")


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
for level, fn in (("tok", lambda x: x), ("stem", stem)):
    for f in ("s1", "s2"):
        d = defaultdict(set)
        for r in rows:
            for w in set(toks(r[f])):
                d[fn(w)].add(r["row"])
        idx[(level, f)] = d
dom_of = [r["domain"] for r in rows]
WA = {r["row"] for r in rows if r["domain"] == "wordanalogy"}


def rows_with(words, level, f):
    need = [stem(w) if level == "stem" else w for term in words for w in toks(term)]
    if not need:
        return set()
    sets = sorted((idx[(level, f)].get(w, set()) for w in need), key=len)
    res = set(sets[0])
    for s in sets[1:]:
        res &= s
        if not res:
            break
    return res


def load_relbert(name, split):
    qs = []
    p = os.path.join(RAW, "relbert_analogy_questions", "dataset", name, f"{split}.jsonl")
    with open(p, encoding="utf-8") as f:
        for i, line in enumerate(f):
            q = json.loads(line)
            qs.append({"id": f"{name}/{split}/{i}", "stem": q["stem"], "answer": q["choice"][q["answer"]],
                       "wrong": [c for j, c in enumerate(q["choice"]) if j != q["answer"]]})
    return qs


# ---- 1. per split, plus wrong-choice control
per = {}
all_q = []
for name in ("sat", "u2", "u4", "scan", "google", "bats"):
    for split in ("test", "valid"):
        qs = load_relbert(name, split)
        if name in ("sat", "u2", "u4", "scan"):
            all_q += qs
        d = {"questions": len(qs)}
        for level in ("tok", "stem"):
            n_ans = 0
            n_wrong = 0
            n_wrong_q = 0
            for q in qs:
                def four(pair):
                    return ((rows_with(q["stem"], level, "s1") & rows_with(pair, level, "s2"))
                            | (rows_with(q["stem"], level, "s2") & rows_with(pair, level, "s1"))) & WA
                if four(q["answer"]):
                    n_ans += 1
                w_hit = [c for c in q["wrong"] if four(c)]
                if w_hit:
                    n_wrong_q += 1
            d[level] = {
                "questions_whose_stem+CORRECT_answer_words_occur_in_one_wordanalogy_row": n_ans,
                "pct": round(100 * n_ans / len(qs), 1),
                "questions_whose_stem+some_WRONG_choice_words_occur_in_one_wordanalogy_row": n_wrong_q,
            }
        per[f"{name}/{split}"] = d
out["1_per_split_four_word_match"] = per

# ---- 2. stem pair inside one story: WA vs other domains
ctrl = {}
for name in ("sat", "u2", "u4", "scan", "google", "bats"):
    stems = set()
    answers = set()
    for split in ("test", "valid"):
        for q in load_relbert(name, split):
            stems.add(tuple(q["stem"]))
            answers.add(tuple(q["answer"]))
    res = {"distinct_stem_pairs": len(stems)}
    for label, pool in (("stem_pairs", stems), ("answer_pairs", answers)):
        in_wa = in_other = 0
        for pr in pool:
            h = rows_with(pr, "stem", "s1") | rows_with(pr, "stem", "s2")
            if h & WA:
                in_wa += 1
            if h - WA:
                in_other += 1
        res[label] = {"n": len(pool), "found_in_one_wordanalogy_story (7,503 rows)": in_wa,
                      "found_in_one_story_of_other_domains (16,885 rows)": in_other}
    ctrl[name] = res
out["2_pair_inside_one_story_control"] = ctrl

# ---- 3. attribution of WA rows
flag4 = set()   # four-word match (stem pair in one story, correct answer pair in the other)
flag2 = set()   # some stem or answer pair fully inside s1 or s2
for q in all_q:
    a1, b2 = rows_with(q["stem"], "stem", "s1"), rows_with(q["answer"], "stem", "s2")
    a2, b1 = rows_with(q["stem"], "stem", "s2"), rows_with(q["answer"], "stem", "s1")
    flag4 |= (a1 & b2) | (a2 & b1)
    flag2 |= a1 | a2 | b1 | b2
att = {}
for dm in ("wordanalogy", "conceptnet", "propara", "rocstories"):
    R = [r for r in rows if r["domain"] == dm]
    att[dm] = {
        "rows": len(R),
        "four_word_match": sum(1 for r in R if r["row"] in flag4),
        "stem_or_answer_pair_inside_one_story": sum(1 for r in R if r["row"] in flag2),
    }
out["3_rows_attributable_to_sat_u2_u4_scan"] = att
bands = {}
for lo, hi in ((0, 1.0), (1.0, 2.0), (2.0, 3.01)):
    R = [r for r in rows if r["domain"] == "wordanalogy" and lo <= r["rel"] < hi]
    bands[f"RelSim [{lo},{min(hi, 3.0)}{']' if hi > 3 else ')'}"] = {
        "wordanalogy_rows": len(R),
        "four_word_match": sum(1 for r in R if r["row"] in flag4),
        "pair_inside_one_story": sum(1 for r in R if r["row"] in flag2),
    }
out["3b_wordanalogy_flag_rate_by_relsim_band"] = bands
with open(os.path.join(OUT, "08_rows_with_benchmark_pair_in_one_story.txt"), "w") as f:
    f.write("\n".join(map(str, sorted(flag2))) + "\n")

# ---- 4. ProPara: unmatched s1
pp = os.path.join(RAW, "parallelparc", "github_orensul_ParallelPARC", "datasets", "propara", "grids.v1.train.json")
if os.path.exists(pp):
    def key(s):
        return re.sub(r"[^a-z0-9]", "", s.lower())

    paras = [json.loads(l) for l in open(pp, encoding="utf-8") if l.strip()]
    win = set()
    skey = set()
    n_sent = 0
    for d in paras:
        ss = d["sentence_texts"]
        n_sent += len(ss)
        for i, s in enumerate(ss):
            skey.add(key(s))
            if i + 1 < len(ss):
                win.add(key(ss[i] + ss[i + 1]))
    R = [r for r in rows if r["domain"] == "propara"]
    un = [r for r in R if key(r["s1"]) not in win and not any(key(s) in skey for s in sent_split.split(r["s1"]) if s.strip())]
    s1_sent = set()
    for r in R:
        for s in sent_split.split(r["s1"]):
            if s.strip():
                s1_sent.add(key(s))
    out["4_propara"] = {
        "train_paragraphs": len(paras),
        "train_sentences": n_sent,
        "train_adjacent_windows": len(win),
        "distinct_propara_s1_sentences_in_storyanalogy": len(s1_sent),
        "of_which_are_train_sentences": len(s1_sent & skey),
        "train_sentences_used": len(skey & s1_sent),
        "s1_with_no_train_sentence": len(un),
        "unmatched_examples": [{"row": r["row"], "s1": r["s1"]} for r in un[:8]],
        "unmatched_with_first_person_or_web_markers": sum(
            1 for r in un if re.search(r"\b(Source:|copyright|http|www\.|Figure|Diagram)\b", r["s1"], re.I)),
    }

# ---- 5. MCQ noun distractors sharing a sentence with source
m = load_mcq(GH_MCQ)


def sset(s):
    return {norm(x) for x in sent_split.split(s.strip()) if len(x.split()) >= 3}


share = Counter()
for q in m:
    src = sset(q["source"])
    for c, t in zip(q["choices"], q["types"]):
        if sset(c) & src:
            share[t] += 1
out["5_mcq_choices_sharing_a_sentence_with_source"] = dict(share)

# ---- 6. representative examples
grp = {}
gp = os.path.join(OUT, "03_group_ids.tsv")
if os.path.exists(gp):
    with open(gp) as f:
        next(f)
        for line in f:
            a = line.rstrip("\n").split("\t")
            grp[int(a[0])] = a[3]
crit = [
    ("propara, far analogy (RelSim 3.0, EntSim <= 0.5)", lambda r: r["domain"] == "propara" and r["rel"] == 3.0 and r["ent"] <= 0.5),
    ("propara, literal similarity (RelSim >= 2.75, EntSim >= 2.75)", lambda r: r["domain"] == "propara" and r["rel"] >= 2.75 and r["ent"] >= 2.75),
    ("rocstories, typical (RelSim 3.0, EntSim 2.0-2.4)", lambda r: r["domain"] == "rocstories" and r["rel"] == 3.0 and 2.0 <= r["ent"] <= 2.4),
    ("rocstories, low RelSim (<= 1.0)", lambda r: r["domain"] == "rocstories" and r["rel"] <= 1.0),
    ("wordanalogy, high RelSim / low EntSim (RelSim >= 2.75, EntSim <= 1.0)", lambda r: r["domain"] == "wordanalogy" and r["rel"] >= 2.75 and r["ent"] <= 1.0),
    ("wordanalogy, low RelSim (<= 0.5)", lambda r: r["domain"] == "wordanalogy" and r["rel"] <= 0.5),
    ("conceptnet, high RelSim / low EntSim (RelSim >= 2.75, EntSim <= 1.0)", lambda r: r["domain"] == "conceptnet" and r["rel"] >= 2.75 and r["ent"] <= 1.0),
    ("conceptnet, anomaly (RelSim <= 0.5, EntSim <= 0.5)", lambda r: r["domain"] == "conceptnet" and r["rel"] <= 0.5 and r["ent"] <= 0.5),
]
ex = []
for label, pred in crit:
    r = next((r for r in rows if pred(r)), None)
    if r:
        ex.append({"why": label, "row (0-based data row)": r["row"], "s1": r["s1"], "s2": r["s2"], "entity": r["entity"],
                   "relation": r["relation"], "domain": r["domain"],
                   "alpha=relation/(1+entity) [derived]": round(alpha(r["ent"], r["rel"]), 3),
                   "benchmark four-word match": r["row"] in flag4})
out["6_examples"] = ex
out["6_mcq_example"] = m[2]

with open(os.path.join(OUT, "08_extras_examples.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
