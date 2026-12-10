"""Field inventory, domain counts, score distributions for StoryAnalogy.csv and the MCQ JSON."""
import json
import os
from collections import Counter, defaultdict
from fractions import Fraction

from common import GH_CSV, GH_MCQ, HF_CSV, OUT, alpha, load_mcq, load_pairs, quantile

rows = load_pairs(HF_CSV)
rows_gh = load_pairs(GH_CSV)
out = {}

# ---- a. counts and identity of the two CSV copies
out["n_rows_hf"] = len(rows)
out["n_rows_github"] = len(rows_gh)
out["csv_copies_identical_content"] = all(
    all(a[k] == b[k] for k in ("s1", "s2", "entity", "relation", "domain")) for a, b in zip(rows, rows_gh)
) and len(rows) == len(rows_gh)
raw = open(HF_CSV, "rb").read()
out["hf_csv_bytes"] = len(raw)
out["hf_csv_physical_lines"] = raw.count(b"\n")
out["hf_csv_crlf"] = raw.count(b"\r\n")
out["hf_csv_non_ascii_bytes"] = sum(1 for b in raw if b > 127)
out["rows_with_embedded_newline"] = sum(1 for r in rows if "\n" in r["s1"] or "\n" in r["s2"])
out["rows_with_leading_trailing_ws"] = sum(
    1 for r in rows if r["s1"] != r["s1"].strip() or r["s2"] != r["s2"].strip()
)
out["rows_with_double_space"] = sum(1 for r in rows if "  " in r["s1"] or "  " in r["s2"])
out["rows_with_non_ascii_text"] = sum(1 for r in rows if not (r["s1"] + r["s2"]).isascii())
out["columns"] = [k for k in rows[0].keys() if k != "row"]

# ---- b. field inventory, CSV
inv = {}
for k in out["columns"]:
    vals = [r[k] for r in rows]
    c = Counter(vals)
    entry = {
        "n": len(vals),
        "non_empty": sum(1 for v in vals if v.strip()),
        "distinct": len(c),
        "examples": [v for v, _ in c.most_common(3)] if k in ("entity", "relation", "domain") else vals[:2],
    }
    if k in ("entity", "relation"):
        f = [float(v) for v in vals]
        entry["type"] = "float (string-encoded decimal)"
        entry["min"], entry["max"] = min(f), max(f)
    else:
        entry["type"] = "string"
    inv[k] = entry
out["csv_field_inventory"] = inv

# ---- domains
dom = Counter(r["domain"] for r in rows)
out["domain_counts"] = dict(dom.most_common())

# ---- d. scores
for r in rows:
    r["ent"] = float(r["entity"])
    r["rel"] = float(r["relation"])
    r["alpha"] = alpha(r["ent"], r["rel"])


def denom(v):
    """Smallest annotator count (<=10) consistent with a mean of integer 0-3 ratings."""
    return Fraction(v).limit_denominator(10).denominator


def stats(vals):
    s = sorted(vals)
    return {
        "n": len(s),
        "min": s[0],
        "p05": round(quantile(s, 0.05), 4),
        "p10": round(quantile(s, 0.10), 4),
        "p25": round(quantile(s, 0.25), 4),
        "median": round(quantile(s, 0.5), 4),
        "p75": round(quantile(s, 0.75), 4),
        "p90": round(quantile(s, 0.90), 4),
        "p95": round(quantile(s, 0.95), 4),
        "max": s[-1],
        "mean": round(sum(s) / len(s), 4),
    }


def hist(vals, edges):
    """Half-open bins [lo, hi), last bin closed."""
    h = []
    for i in range(len(edges) - 1):
        lo, hi = edges[i], edges[i + 1]
        last = i == len(edges) - 2
        n = sum(1 for v in vals if (lo <= v < hi) or (last and v == hi))
        h.append((f"[{lo:.1f},{hi:.1f}{']' if last else ')'}", n))
    return h


edges = [0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0]
score = {}
for name, key in (("EntSim(entity)", "ent"), ("RelSim(relation)", "rel"), ("alpha=rel/(1+ent)", "alpha")):
    d = {"all": stats([r[key] for r in rows])}
    for dm in dom:
        d[dm] = stats([r[key] for r in rows if r["domain"] == dm])
    score[name] = d
out["score_stats"] = score
out["hist_entity"] = {"all": hist([r["ent"] for r in rows], edges)}
out["hist_relation"] = {"all": hist([r["rel"] for r in rows], edges)}
for dm in dom:
    out["hist_entity"][dm] = hist([r["ent"] for r in rows if r["domain"] == dm], edges)
    out["hist_relation"][dm] = hist([r["rel"] for r in rows if r["domain"] == dm], edges)
out["hist_alpha"] = {"all": hist([r["alpha"] for r in rows], [0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0])}
for dm in dom:
    out["hist_alpha"][dm] = hist([r["alpha"] for r in rows if r["domain"] == dm], [0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0])

# implied number of annotators behind each mean
out["implied_denominator_entity"] = dict(sorted(Counter(denom(r["ent"]) for r in rows).items()))
out["implied_denominator_relation"] = dict(sorted(Counter(denom(r["rel"]) for r in rows).items()))
out["implied_denominator_pair(ent,rel)"] = {
    str(k): v for k, v in sorted(Counter((denom(r["ent"]), denom(r["rel"])) for r in rows).items())
}
out["distinct_entity_values"] = sorted({r["entity"] for r in rows}, key=float)
out["distinct_relation_values"] = sorted({r["relation"] for r in rows}, key=float)

# SMT quadrants (thresholds 1.5 = scale midpoint)
quad = Counter()
quad_dom = defaultdict(Counter)
for r in rows:
    q = ("highRel" if r["rel"] >= 1.5 else "lowRel") + "/" + ("highEnt" if r["ent"] >= 1.5 else "lowEnt")
    quad[q] += 1
    quad_dom[r["domain"]][q] += 1
out["smt_quadrants_midpoint_1.5"] = dict(quad)
out["smt_quadrants_by_domain"] = {k: dict(v) for k, v in quad_dom.items()}

# Pearson correlation entity vs relation
n = len(rows)
me = sum(r["ent"] for r in rows) / n
mr = sum(r["rel"] for r in rows) / n
cov = sum((r["ent"] - me) * (r["rel"] - mr) for r in rows)
ve = sum((r["ent"] - me) ** 2 for r in rows)
vr = sum((r["rel"] - mr) ** 2 for r in rows)
out["pearson_entity_relation"] = round(cov / (ve * vr) ** 0.5, 4)

# ---- b. field inventory, MCQ
m = load_mcq(GH_MCQ)
minv = {
    "n_questions": len(m),
    "keys": dict(Counter(tuple(q.keys()) for q in m).most_common()).__repr__(),
    "source": {
        "type": "string",
        "non_empty": sum(1 for q in m if q["source"].strip()),
        "distinct": len({q["source"] for q in m}),
        "example": m[0]["source"],
    },
    "choices": {
        "type": "list[string]",
        "lengths": dict(Counter(len(q["choices"]) for q in m)),
        "non_empty_items": sum(1 for q in m for c in q["choices"] if c.strip()),
        "total_items": sum(len(q["choices"]) for q in m),
        "distinct_items": len({c for q in m for c in q["choices"]}),
        "example": m[0]["choices"],
    },
    "answer": {
        "type": "int (0-based index into choices)",
        "distribution": dict(sorted(Counter(q["answer"] for q in m).items())),
    },
    "types": {
        "type": "list[string], parallel to choices",
        "lengths": dict(Counter(len(q["types"]) for q in m)),
        "value_counts": dict(Counter(t for q in m for t in q["types"])),
        "answer_points_to_target": sum(1 for q in m if q["types"][q["answer"]] == "target"),
        "per_question_composition": dict(Counter(str(sorted(q["types"])) for q in m)),
    },
}
out["mcq_field_inventory"] = minv

with open(os.path.join(OUT, "02_inventory.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)
print(json.dumps(out, indent=1, ensure_ascii=False))
