"""Quality-selection threshold grids (g), length statistics (i), and usable-volume estimates (l).

Run with the project interpreter for everything except FLAN-T5 token counts; token counts are
added when the optional `tokenizers` package and tokenizer/flan-t5-large.tokenizer.json exist
(a Python that has `tokenizers`; the project's own environment does not).
"""
import json
import os
from collections import Counter

from common import HF_CSV, OUT, SCRATCH, alpha, load_pairs, norm, quantile

rows = load_pairs(HF_CSV)
doms = ["propara", "rocstories", "wordanalogy", "conceptnet"]
for r in rows:
    r["ent"], r["rel"] = float(r["entity"]), float(r["relation"])
    r["alpha"] = alpha(r["ent"], r["rel"])
out = {}


def count(pred):
    c = Counter(r["domain"] for r in rows if pred(r))
    d = {dm: c.get(dm, 0) for dm in doms}
    d["all"] = sum(d.values())
    return d


# ---- g. threshold grids
grid = {}
for t in (1.0, 1.5, 1.8, 2.0, 2.2, 2.4, 2.5, 2.6, 2.75, 3.0):
    grid[f"RelSim >= {t}"] = count(lambda r, t=t: r["rel"] >= t)
grid["RelSim > 2.0"] = count(lambda r: r["rel"] > 2.0)
for t in (0.5, 1.0, 1.5, 2.0):
    grid[f"EntSim <= {t}"] = count(lambda r, t=t: r["ent"] <= t)
grid["EntSim < 1.0"] = count(lambda r: r["ent"] < 1.0)
out["single_thresholds"] = grid

joint = {}
for rt in (1.5, 2.0, 2.4, 2.5, 2.75):
    for et in (1.0, 1.5, 2.0, 3.0):
        joint[f"RelSim >= {rt} & EntSim <= {et}"] = count(lambda r, rt=rt, et=et: r["rel"] >= rt and r["ent"] <= et)
joint["RelSim > 2.0 & EntSim < 1.0 (paper MCQ text)"] = count(lambda r: r["rel"] > 2.0 and r["ent"] < 1.0)
joint["RelSim >= 2.0 & EntSim <= 1.0 (paper RoBERTa-CL positives; matches released MCQ)"] = count(
    lambda r: r["rel"] >= 2.0 and r["ent"] <= 1.0
)
joint["RelSim >= 2.0 & EntSim < 2.0"] = count(lambda r: r["rel"] >= 2.0 and r["ent"] < 2.0)
joint["RelSim >= 2.0 & RelSim > EntSim"] = count(lambda r: r["rel"] >= 2.0 and r["rel"] > r["ent"])
joint["RelSim >= 2.0 & RelSim - EntSim >= 0.5"] = count(lambda r: r["rel"] >= 2.0 and r["rel"] - r["ent"] >= 0.5)
joint["RelSim >= 2.0 & RelSim - EntSim >= 1.0"] = count(lambda r: r["rel"] >= 2.0 and r["rel"] - r["ent"] >= 1.0)
out["joint_thresholds"] = joint

ag = {}
for t in (0.75, 1.0, 1.25, 1.5, 2.0):
    ag[f"alpha >= {t}"] = count(lambda r, t=t: r["alpha"] >= t)
ag["alpha >= 1.0 & RelSim >= 2.0"] = count(lambda r: r["alpha"] >= 1.0 and r["rel"] >= 2.0)
ag["alpha >= 1.25 & RelSim >= 2.0"] = count(lambda r: r["alpha"] >= 1.25 and r["rel"] >= 2.0)
out["alpha_thresholds"] = ag

# negatives / contrast material
neg = {
    "RelSim <= 1.0 (poor relational alignment)": count(lambda r: r["rel"] <= 1.0),
    "RelSim <= 1.0 & EntSim >= 2.0 (mere appearance)": count(lambda r: r["rel"] <= 1.0 and r["ent"] >= 2.0),
    "RelSim < 1.5 & EntSim >= 1.5 (mere appearance, midpoint)": count(lambda r: r["rel"] < 1.5 and r["ent"] >= 1.5),
    "RelSim >= 2.5 & EntSim >= 2.5 (literal similarity)": count(lambda r: r["rel"] >= 2.5 and r["ent"] >= 2.5),
    "RelSim <= 1.0 & EntSim <= 1.0 (anomaly)": count(lambda r: r["rel"] <= 1.0 and r["ent"] <= 1.0),
}
out["contrast_material"] = neg

# ---- l. policies (with and without exclusions)
mcq_touched = set()
p = os.path.join(OUT, "04_mcq_touched_rows.txt")
if os.path.exists(p):
    mcq_touched = {int(x) for x in open(p).read().split()}
wa_flag = set()
p = os.path.join(OUT, "07_wordanalogy_seed_candidates_rows.txt")
if os.path.exists(p):
    wa_flag = {int(x) for x in open(p).read().split()}

bench_flag = set()
p = os.path.join(OUT, "07_all_domain_seed_candidates_rows.txt")
if os.path.exists(p):
    bench_flag = {int(x) for x in open(p).read().split()}
out["exclusion_sets"] = {"rows_sharing_story_with_mcq": len(mcq_touched), "rows_with_four_word_benchmark_match_all_domains": len(bench_flag)}

policies = {
    "P1 strict far analogy: RelSim >= 2.0 & EntSim <= 1.0": lambda r: r["rel"] >= 2.0 and r["ent"] <= 1.0,
    "P2 balanced: RelSim >= 2.0 & EntSim < 2.0": lambda r: r["rel"] >= 2.0 and r["ent"] < 2.0,
    "P3 relational only: RelSim >= 2.0": lambda r: r["rel"] >= 2.0,
    "P2b balanced, stricter RelSim: RelSim >= 2.4 & EntSim < 2.0": lambda r: r["rel"] >= 2.4 and r["ent"] < 2.0,
}
pol = {}
for name, pred in policies.items():
    d = {"all domains": count(pred)}
    d["excluding wordanalogy domain"] = count(lambda r, pred=pred: pred(r) and r["domain"] != "wordanalogy")
    d["excluding wordanalogy domain and rows sharing a story with the 360 MCQ"] = count(
        lambda r, pred=pred: pred(r) and r["domain"] != "wordanalogy" and r["row"] not in mcq_touched
    )
    d["excluding rows sharing a story with the 360 MCQ only"] = count(
        lambda r, pred=pred: pred(r) and r["row"] not in mcq_touched
    )
    d["LEAK-SAFE: excl. wordanalogy domain, MCQ-sharing rows, and other-domain rows with a four-word benchmark match"] = count(
        lambda r, pred=pred: pred(r) and r["domain"] != "wordanalogy" and r["row"] not in mcq_touched
        and r["row"] not in bench_flag
    )
    # group counts for the selected rows (group = connected component from 03_groups)
    gp = os.path.join(OUT, "03_group_ids.tsv")
    if os.path.exists(gp):
        g = {}
        with open(gp) as f:
            next(f)
            for line in f:
                row, dm, ga, gb = line.rstrip("\n").split("\t")
                g[int(row)] = gb
        sel = [r for r in rows if pred(r) and r["domain"] != "wordanalogy"]
        d["distinct sentence-sharing groups among selected rows (excl. wordanalogy)"] = len({g[r["row"]] for r in sel})
    pol[name] = d
out["policies"] = pol

# ---- i. length statistics


def lstats(vals):
    s = sorted(vals)
    return {
        "min": s[0],
        "median": quantile(s, 0.5),
        "mean": round(sum(s) / len(s), 2),
        "p90": quantile(s, 0.9),
        "p99": quantile(s, 0.99),
        "max": s[-1],
    }


L = {}
for field in ("s1", "s2"):
    L[f"{field} words (whitespace split)"] = {"all": lstats([len(r[field].split()) for r in rows])}
    L[f"{field} characters"] = {"all": lstats([len(r[field]) for r in rows])}
    for dm in doms:
        sub = [r for r in rows if r["domain"] == dm]
        L[f"{field} words (whitespace split)"][dm] = lstats([len(r[field].split()) for r in sub])
        L[f"{field} characters"][dm] = lstats([len(r[field]) for r in sub])
L["s1+s2 words"] = {"all": lstats([len(r["s1"].split()) + len(r["s2"].split()) for r in rows])}
L["s1+s2 characters"] = {"all": lstats([len(r["s1"]) + len(r["s2"]) for r in rows])}
L["mean words per story (both fields pooled)"] = round(
    sum(len(r["s1"].split()) + len(r["s2"].split()) for r in rows) / (2 * len(rows)), 3
)
longest = sorted(rows, key=lambda r: -max(len(r["s1"]), len(r["s2"])))[:3]
L["longest_examples"] = [{"row": r["row"], "domain": r["domain"], "s1": r["s1"], "s2": r["s2"]} for r in longest]
shortest = sorted(rows, key=lambda r: min(len(r["s1"]), len(r["s2"])))[:3]
L["shortest_examples"] = [{"row": r["row"], "domain": r["domain"], "s1": r["s1"], "s2": r["s2"]} for r in shortest]

# optional: exact FLAN-T5 token counts
tokp = os.path.join(SCRATCH, "tokenizer", "flan-t5-large.tokenizer.json")
try:
    from tokenizers import Tokenizer

    tk = Tokenizer.from_file(tokp)
    tk.no_truncation()
    tk.no_padding()
    e1 = tk.encode_batch([r["s1"] for r in rows])
    e2 = tk.encode_batch([r["s2"] for r in rows])
    n1 = [len(e.ids) for e in e1]  # includes the trailing </s>
    n2 = [len(e.ids) for e in e2]
    tmpl = "Write an analogy for story 1.\n \nStory 1: {}\nStory 2:"
    ein = tk.encode_batch([tmpl.format(r["s1"]) for r in rows])
    nin = [len(e.ids) for e in ein]
    T = {
        "tokenizer": "google/flan-t5-large tokenizer.json (counts include the final </s>)",
        "s1 tokens": lstats(n1),
        "s2 tokens": lstats(n2),
        "generation input (paper template + s1) tokens": lstats(nin),
        "sum s1 tokens": sum(n1),
        "sum s2 tokens": sum(n2),
        "sum generation-input tokens": sum(nin),
        "unk_token_rows": sum(1 for a, b in zip(e1, e2) if 2 in a.ids or 2 in b.ids),
    }
    # an MCQ-style input: question + source + 4 candidates (rough upper bound using this pair's stories)
    for dm in doms:
        idx = [i for i, r in enumerate(rows) if r["domain"] == dm]
        T[f"s1 tokens {dm}"] = lstats([n1[i] for i in idx])
        T[f"s2 tokens {dm}"] = lstats([n2[i] for i in idx])
    T["estimated 4-option MCQ input tokens (template ~45 + source + 4 choices)"] = {
        "typical (medians)": 45 + quantile(sorted(n1), 0.5) + 4 * quantile(sorted(n2), 0.5),
        "p99-ish (p99s)": 45 + quantile(sorted(n1), 0.99) + 4 * quantile(sorted(n2), 0.99),
    }
    # token totals per policy (generation format: input = template+s1, label = s2)
    pt = {}
    for name, pred in policies.items():
        idx = [i for i, r in enumerate(rows) if pred(r)]
        pt[name] = {"pairs": len(idx), "input_tokens": sum(nin[i] for i in idx), "label_tokens": sum(n2[i] for i in idx)}
    T["policy_token_totals_generation_format"] = pt
    L["flan_t5_tokens"] = T
except Exception as ex:  # tokenizers not installed in the project venv
    L["flan_t5_tokens"] = f"not computed in this interpreter ({type(ex).__name__}: {ex})"
out["lengths"] = L

with open(os.path.join(OUT, "05_selection_lengths.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
