"""Field audit of the four AnalogyKB files. Reads only. Prints counts."""
import json, sys, statistics, collections
from pathlib import Path
D = Path(sys.argv[1])
FILES = ["Same_Relation_ConceptNet", "Same_Relation_Wikidata", "Analogous_Relation_ConceptNet", "Analogous_Relation_Wikidata"]
def q(xs, p):
    xs = sorted(xs); return xs[min(len(xs)-1, int(p*len(xs)))]
all_occ = 0; all_seq = set(); occ_by_file = {}; by_len = collections.Counter()
seq_files = collections.defaultdict(set)
for f in FILES:
    recs = [json.loads(l) for l in (D/f"{f}.json").read_text(encoding="utf-8").split("\n") if l.strip()]
    print(f"\n## {f}: {len(recs)} records")
    keysets = collections.Counter(tuple(r.keys()) for r in recs)
    print(" top-level key sets:", dict(keysets))
    occ = 0; shapes = collections.Counter(); weights = []; wtypes = collections.Counter()
    len_mismatch = 0; list_sizes = []; dup_in_list = 0; ws = 0; empty = 0; nonstr = 0
    rel_types = collections.Counter()
    for r in recs:
        lists = []
        if "tuple" in r: lists.append(("tuple", r["tuple"], r.get("len")))
        if "tuple_r1" in r: lists.append(("tuple_r1", r["tuple_r1"], r.get("len1"))); lists.append(("tuple_r2", r["tuple_r2"], r.get("len2")))
        for k in ("relation", "relation1", "relation2"):
            if k in r: rel_types[(k, type(r[k]).__name__, len(r[k]) if isinstance(r[k], list) else 0)] += 1
        for name, items, ln in lists:
            list_sizes.append(len(items))
            if ln is not None and ln != len(items): len_mismatch += 1
            seen = set()
            for it in items:
                if isinstance(it[0], list):      # [[terms...], weight]
                    terms, w = it[0], it[1]; shape = (name, "nested", len(it), len(terms))
                else:                             # [a, b, weight]
                    terms, w = it[:-1], it[-1]; shape = (name, "flat", len(it), len(terms))
                shapes[shape] += 1; wtypes[type(w).__name__] += 1; weights.append(w)
                t = tuple(terms)
                if any(not isinstance(x, str) for x in t): nonstr += 1
                else:
                    if any(x != x.strip() for x in t): ws += 1
                    if any(x == "" for x in t): empty += 1
                if t in seen: dup_in_list += 1
                seen.add(t); all_seq.add(t); seq_files[t].add(f); occ += 1; by_len[len(t)] += 1
    all_occ += occ; occ_by_file[f] = occ
    print(" relation field types (key, type, list length):", dict(rel_types))
    print(" item shapes (list, form, item length, number of terms):", dict(shapes))
    print(" weight types:", dict(wtypes), "| min", min(weights), "| median", statistics.median(weights), "| max", max(weights))
    print(" occurrences:", occ, "| lists:", len(list_sizes), "| list size min/median/max:", min(list_sizes), statistics.median(list_sizes), max(list_sizes))
    print(" lists whose 'len' differs from their actual length:", len_mismatch, "| repeated term sequence within one list:", dup_in_list)
    print(" occurrences with a non-string term:", nonstr, "| with surrounding whitespace:", ws, "| with an empty term:", empty)
print("\n## all files")
print(" records:", 27+813+5+98, "| occurrences:", all_occ, occ_by_file)
print(" distinct term sequences:", len(all_seq), "| occurrences by number of terms:", dict(by_len))
print(" distinct sequences by number of terms:", dict(collections.Counter(len(t) for t in all_seq)))
print(" distinct sequences found in more than one file:", sum(1 for s in seq_files.values() if len(s) > 1))
