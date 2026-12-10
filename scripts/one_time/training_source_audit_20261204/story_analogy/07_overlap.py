"""Overlap of StoryAnalogy with the project's evaluation benchmarks (read-only on benchmark files).

Part A  story-text overlap with ARN and AnaloBench (exact / normalised / punctuation-stripped /
        sentence level / near-duplicate token Jaccard).
Part B  word-pair benchmarks. StoryAnalogy has NO seed-pair field, so the only possible check is
        indirect: do the four words of a benchmark analogy (stem pair + correct answer pair) occur
        in the two stories of one row (stem words in one story, answer words in the other)?
Part C  ProPara provenance check of `propara` s1 texts against ProPara train paragraphs that happen
        to be retained by another acquisition (parallelparc), if that file exists.
"""
import csv
import json
import os
import re
from collections import Counter, defaultdict

from common import GH_MCQ, HF_CSV, OUT, RAW, load_mcq, load_pairs, norm

rows = load_pairs(HF_CSV)
out = {}
doms = ["wordanalogy", "conceptnet", "propara", "rocstories"]

punct = re.compile(r"[^a-z0-9 ]+")
ws = re.compile(r"\s+")
sent_split = re.compile(r"(?<=[.!?])\s+")
tok_re = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")


def norm2(s):
    """Aggressive: lowercase, drop all punctuation, collapse whitespace."""
    return ws.sub(" ", punct.sub(" ", norm(s))).strip()


def sents(s):
    return [norm2(x) for x in sent_split.split(s.strip()) if x.strip()]


# ---------------------------------------------------------------- Part A
sa_texts = {}
for r in rows:
    for f in ("s1", "s2"):
        sa_texts.setdefault(r[f], []).append((r["row"], f, r["domain"]))
sa_exact = set(sa_texts)
sa_norm = defaultdict(list)
sa_norm2 = defaultdict(list)
sa_sent = defaultdict(list)
for t, where in sa_texts.items():
    sa_norm[norm(t)].append(where[0])
    sa_norm2[norm2(t)].append(where[0])
    for s in set(sents(t)):
        if len(s.split()) >= 5:
            sa_sent[s].append(where[0])

bench_texts = {}  # name -> list of (id, field, text)
csv.field_size_limit(10 ** 9)

p = os.path.join(RAW, "arn_zenodo_11044026", "arn.csv")
with open(p, newline="", encoding="utf-8") as f:
    arn = list(csv.DictReader(f))
bench_texts["ARN arn.csv"] = [
    (a["id"], fld, a[fld]) for a in arn for fld in ("proverb", "query_narrative", "first_choice", "second_choice") if a.get(fld)
]

opt_re = re.compile(r"(?:^|\n)([A-Z])\. ")


def split_options(s):
    parts = opt_re.split(s)
    # parts = ['', 'A', text, 'B', text, ...]
    res = []
    for i in range(1, len(parts) - 1, 2):
        res.append((parts[i], parts[i + 1].strip()))
    return res


for fn in ("AnaloBench-T1-Subset-S1.csv", "AnaloBench-T1-Full-S1.csv"):
    p = os.path.join(RAW, "analobench", fn)
    with open(p, newline="", encoding="utf-8") as f:
        ab = list(csv.DictReader(f))
    items = []
    nopt = Counter()
    for a in ab:
        items.append((a["Index"], "Sentence", a["Sentence"]))
        opts = split_options(a["Options"])
        nopt[len(opts)] += 1
        for lab, t in opts:
            items.append((a["Index"], "Option " + lab, t))
    bench_texts["AnaloBench " + fn] = items
    out[f"analobench_option_counts {fn}"] = dict(nopt)


def toks(s):
    return tok_re.findall(s.lower())


# inverted index of StoryAnalogy story tokens for near-duplicate search
sa_list = list(sa_texts)
sa_tok = [set(toks(t)) for t in sa_list]
inv = defaultdict(list)
df = Counter()
for i, ts in enumerate(sa_tok):
    for w in ts:
        df[w] += 1
for i, ts in enumerate(sa_tok):
    for w in ts:
        if df[w] <= 300:  # index only reasonably rare tokens
            inv[w].append(i)

A = {}
for name, items in bench_texts.items():
    distinct = {}
    for id_, fld, t in items:
        distinct.setdefault(t, (id_, fld))
    res = {
        "benchmark_text_items": len(items),
        "benchmark_distinct_texts": len(distinct),
        "exact_identical": 0,
        "normalized_identical (lowercase+whitespace)": 0,
        "punctuation_stripped_identical": 0,
        "benchmark_texts_sharing_a_full_sentence(>=5 words)": 0,
        "near_duplicates_token_jaccard>=0.6": 0,
        "max_token_jaccard": 0.0,
        "examples": [],
    }
    best_overall = (0.0, None, None)
    for t, (id_, fld) in distinct.items():
        if t in sa_exact:
            res["exact_identical"] += 1
            res["examples"].append({"kind": "exact", "bench": (id_, fld, t), "sa": sa_texts[t][:2]})
        if norm(t) in sa_norm:
            res["normalized_identical (lowercase+whitespace)"] += 1
        if norm2(t) in sa_norm2:
            res["punctuation_stripped_identical"] += 1
        hit = [s for s in set(sents(t)) if len(s.split()) >= 5 and s in sa_sent]
        if hit:
            res["benchmark_texts_sharing_a_full_sentence(>=5 words)"] += 1
            if len(res["examples"]) < 6:
                res["examples"].append({"kind": "sentence", "bench": (id_, fld, t[:300]), "sentence": hit[0], "sa": sa_sent[hit[0]][:2]})
        bt = set(toks(t))
        cand = Counter()
        for w in bt:
            for i in inv.get(w, ()):
                cand[i] += 1
        best = 0.0
        besti = None
        for i, c in cand.most_common(50):
            j = len(bt & sa_tok[i]) / len(bt | sa_tok[i])
            if j > best:
                best, besti = j, i
        if best >= 0.6:
            res["near_duplicates_token_jaccard>=0.6"] += 1
        if best > best_overall[0]:
            best_overall = (best, (id_, fld, t[:300]), sa_list[besti])
    res["max_token_jaccard"] = round(best_overall[0], 3)
    res["closest_pair"] = {"bench": best_overall[1], "storyanalogy": best_overall[2]}
    A[name] = res
out["A_story_text_overlap"] = A

# ---------------------------------------------------------------- Part B


def stem(w):
    """Crude uniform stemmer (applied to benchmark words and story tokens alike)."""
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


# per-row token sets
for r in rows:
    for f in ("s1", "s2"):
        t = toks(r[f])
        r[f + "_tok"] = set(t)
        r[f + "_stem"] = {stem(x) for x in t}

idx = {}
for level in ("tok", "stem"):
    for f in ("s1", "s2"):
        d = defaultdict(set)
        for r in rows:
            for w in r[f"{f}_{level}"]:
                d[w].add(r["row"])
        idx[(level, f)] = d
N = len(rows)
dom_of = [r["domain"] for r in rows]


def rows_with(words, level, f):
    """Rows whose story `f` contains every word of every term in `words` (terms may be multiword)."""
    need = []
    for term in words:
        for w in toks(term):
            need.append(stem(w) if level == "stem" else w)
    if not need:
        return set()
    sets = [idx[(level, f)].get(w, set()) for w in need]
    sets.sort(key=len)
    res = set(sets[0])
    for s in sets[1:]:
        res &= s
        if not res:
            break
    return res


def load_relbert(name):
    qs = []
    for split in ("test", "valid"):
        p = os.path.join(RAW, "relbert_analogy_questions", "dataset", name, f"{split}.jsonl")
        with open(p, encoding="utf-8") as f:
            for i, line in enumerate(f):
                q = json.loads(line)
                qs.append({"id": f"{name}/{split}/{i}", "stem": q["stem"], "answer": q["choice"][q["answer"]],
                           "choices": q["choice"]})
    return qs


bench = {}
for name in ("sat", "u2", "u4", "scan", "google", "bats"):
    bench[f"relbert {name}"] = load_relbert(name)

# E-KAR (word tuples "a:b" or "a:b:c")
ek = []
for split in ("test", "validation"):
    p = os.path.join(RAW, "ekar_english", f"{split}.json")
    with open(p, encoding="utf-8") as f:
        raw = f.read()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        data = [json.loads(l) for l in raw.splitlines() if l.strip()]
    for q in data:
        labels = q["choices"]["label"]
        texts = q["choices"]["text"]
        ans = texts[labels.index(q["answerKey"])]
        ek.append({"id": f"ekar/{split}/{q['id']}", "stem": q["question"].split(":"), "answer": ans.split(":"),
                   "choices": [t.split(":") for t in texts]})
bench["ekar_english"] = ek

# SCAN original CSV: within one (target, source) domain mapping, two mappings i,j give the
# analogy (src_i : src_j) :: (targ_i : targ_j)
p = os.path.join(RAW, "scan_analogies", "data", "SCAN_dataset.csv")
with open(p, newline="", encoding="utf-8") as f:
    sc = list(csv.DictReader(f))
by_map = defaultdict(list)
for x in sc:
    by_map[(x["target"], x["source"])].append((x["targ_word"], x["src_word"]))
scq = []
for (tg, src), lst in by_map.items():
    for i in range(len(lst)):
        for j in range(i + 1, len(lst)):
            scq.append({"id": f"scan_csv/{src}->{tg}/{i}-{j}", "stem": [lst[i][1], lst[j][1]],
                        "answer": [lst[i][0], lst[j][0]], "choices": []})
    # the domain-name pair itself with each mapping: (source : src_word) :: (target : targ_word)
    for i in range(len(lst)):
        scq.append({"id": f"scan_csv/{src}->{tg}/topic-{i}", "stem": [src, lst[i][1]], "answer": [tg, lst[i][0]],
                    "choices": []})
bench["scan_analogies SCAN_dataset.csv (derived pairs)"] = scq
out["scan_csv_domain_mappings"] = len(by_map)

B = {}
flag_rows = defaultdict(set)  # level -> rows in wordanalogy matched by SAT/U2/U4/SCAN 4-word test
examples = {}
for name, qs in bench.items():
    res = {"questions": len(qs)}
    for level in ("tok", "stem"):
        q_hit = 0
        q_hit_wa = 0
        row_hits = set()
        ex = []
        perm_hits = 0
        for q in qs:
            a1 = rows_with(q["stem"], level, "s1")
            b2 = rows_with(q["answer"], level, "s2")
            a2 = rows_with(q["stem"], level, "s2")
            b1 = rows_with(q["answer"], level, "s1")
            hit = (a1 & b2) | (a2 & b1)
            # permutation control: stem words in s1 of row i, answer words in s2 of row i+1
            perm_hits += len({i for i in a1 if ((i + 1) % N) in b2}) + len({i for i in b1 if ((i + 1) % N) in a2})
            if hit:
                q_hit += 1
                if any(dom_of[i] == "wordanalogy" for i in hit):
                    q_hit_wa += 1
                row_hits |= hit
                if len(ex) < 4:
                    i = sorted(hit)[0]
                    ex.append({"question": q["id"], "stem": q["stem"], "answer": q["answer"], "row": i,
                               "domain": dom_of[i], "s1": rows[i]["s1"], "s2": rows[i]["s2"],
                               "entity": rows[i]["entity"], "relation": rows[i]["relation"]})
        bydom = Counter(dom_of[i] for i in row_hits)
        res[level] = {
            "questions_with_>=1_matching_row": q_hit,
            "questions_with_>=1_matching_wordanalogy_row": q_hit_wa,
            "matching_rows_total": len(row_hits),
            "matching_rows_by_domain": {d: bydom.get(d, 0) for d in doms},
            "permutation_control_row_hits (s1 of row i with s2 of row i+1)": perm_hits,
        }
        if level == "stem":
            examples[name] = ex
        if name in ("relbert sat", "relbert u2", "relbert u4", "relbert scan",
                    "scan_analogies SCAN_dataset.csv (derived pairs)"):
            flag_rows[level] |= {i for i in row_hits if dom_of[i] == "wordanalogy"}
            flag_rows[level + "_alldom"] |= row_hits
    # weaker signal: any single benchmark pair (stem or any choice) fully inside one story
    pairs = set()
    for q in qs:
        pairs.add(tuple(q["stem"]))
        for c in q["choices"] or [q["answer"]]:
            pairs.add(tuple(c))
        pairs.add(tuple(q["answer"]))
    one_story_rows = set()
    stem_pairs_found = 0
    stem_pairs = {tuple(q["stem"]) for q in qs}
    for pr in pairs:
        h = rows_with(pr, "stem", "s1") | rows_with(pr, "stem", "s2")
        one_story_rows |= h
        if pr in stem_pairs and any(dom_of[i] == "wordanalogy" for i in h):
            stem_pairs_found += 1
    bd = Counter(dom_of[i] for i in one_story_rows)
    res["single_pair_inside_one_story (stem level)"] = {
        "distinct_benchmark_pairs": len(pairs),
        "distinct_stem_pairs": len(stem_pairs),
        "stem_pairs_found_in_a_wordanalogy_story": stem_pairs_found,
        "rows_with_some_benchmark_pair_in_s1_or_s2_by_domain": {d: bd.get(d, 0) for d in doms},
    }
    B[name] = res
out["B_word_pair_benchmarks"] = B
out["B_examples_stem_level"] = examples
out["B_wordanalogy_rows_flagged_by_sat_u2_u4_scan"] = {
    "exact_token_level": len(flag_rows["tok"]),
    "stem_level": len(flag_rows["stem"]),
    "of_wordanalogy_rows": sum(1 for d in dom_of if d == "wordanalogy"),
    "all_domain_rows_flagged_stem_level": dict(Counter(dom_of[i] for i in flag_rows["stem_alldom"])),
}
with open(os.path.join(OUT, "07_wordanalogy_seed_candidates_rows.txt"), "w") as f:
    f.write("\n".join(map(str, sorted(flag_rows["stem"]))) + "\n")
with open(os.path.join(OUT, "07_all_domain_seed_candidates_rows.txt"), "w") as f:
    f.write("\n".join(map(str, sorted(flag_rows["stem_alldom"]))) + "\n")

# How many MCQ questions rest on rows flagged above?
m = load_mcq(GH_MCQ)
pair_idx = {(r["s1"], r["s2"]): r["row"] for r in rows}
mq = 0
for q in m:
    t = q["choices"][q["answer"]]
    i = pair_idx.get((q["source"], t), pair_idx.get((t, q["source"])))
    if i in flag_rows["stem_alldom"]:
        mq += 1
out["mcq_questions_on_flagged_rows"] = mq

# ---------------------------------------------------------------- Part C
pp = os.path.join(RAW, "parallelparc", "github_orensul_ParallelPARC", "datasets", "propara", "grids.v1.train.json")
C = {"file": pp, "available": os.path.exists(pp)}
if C["available"]:
    paras = []
    with open(pp, encoding="utf-8") as f:
        raw = f.read()
    try:
        data = json.loads(raw)
        data = data if isinstance(data, list) else list(data.values())
    except json.JSONDecodeError:
        data = [json.loads(l) for l in raw.splitlines() if l.strip()]
    for d in data:
        ss = d.get("sentence_texts") or d.get("sentences") or []
        if ss and isinstance(ss[0], list):
            ss = [" ".join(x) for x in ss]
        paras.append((d.get("para_id"), d.get("prompt") or d.get("topic"), ss))
    C["propara_train_paragraphs"] = len(paras)

    def key(s):
        return re.sub(r"[^a-z0-9]", "", s.lower())

    win = {}
    sent_keys = {}
    for pid, topic, ss in paras:
        for i in range(len(ss)):
            sent_keys.setdefault(key(ss[i]), (pid, topic))
            if i + 1 < len(ss):
                win.setdefault(key(ss[i] + ss[i + 1]), (pid, topic, i))
    pp_rows = [r for r in rows if r["domain"] == "propara"]
    s1_hit = [r for r in pp_rows if key(r["s1"]) in win]
    s2_hit = [r for r in pp_rows if key(r["s2"]) in win]
    C["propara_rows"] = len(pp_rows)
    C["s1_equal_to_two_consecutive_train_sentences"] = len(s1_hit)
    C["s2_equal_to_two_consecutive_train_sentences"] = len(s2_hit)
    C["distinct_train_paragraphs_among_matched_s1"] = len({win[key(r["s1"])][0] for r in s1_hit})
    part = 0
    for r in pp_rows:
        if key(r["s1"]) in win:
            continue
        if any(key(s) in sent_keys for s in sent_split.split(r["s1"]) if s.strip()):
            part += 1
    C["s1_not_window_but_containing_a_train_sentence"] = part
    C["note"] = ("Only the ProPara *train* grids file is available locally (dev/test paragraphs are not), so unmatched "
                 "s1 may come from dev/test paragraphs or have been edited.")
    per = Counter(win[key(r["s1"])][0] for r in s1_hit)
    v = sorted(per.values())
    C["matched_rows_per_paragraph"] = {"min": v[0], "median": v[len(v) // 2], "max": v[-1]} if v else None
    C["example"] = [{"row": r["row"], "s1": r["s1"], "para": win[key(r["s1"])]} for r in s1_hit[:2]]
out["C_propara_provenance"] = C

with open(os.path.join(OUT, "07_overlap.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
