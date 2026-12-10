"""AnalogyKB: relation sizes, numerical indicators, obscurity proxies, ambiguity, overlap with AEH items. Reads only."""
import json, sys, statistics, collections, re
from pathlib import Path
D = Path(sys.argv[1]); MANIFEST = Path(sys.argv[2])
def recs(f): return [json.loads(l) for l in (D/f"{f}.json").read_text(encoding="utf-8").split("\n") if l.strip()]
def qs(xs, ps=(.1,.25,.5,.75,.9,.99)):
    xs = sorted(xs); return [xs[min(len(xs)-1, int(p*len(xs)))] for p in ps]
norm = lambda s: re.sub(r"\s+", " ", s.strip().lower())
DET = re.compile(r"^(a|an|the) ")

print("## Same_Relation_ConceptNet: relation, pairs, weight>2, >=3, >=4, single-word both, determiner-led term, heads with >1 tail")
cn = recs("Same_Relation_ConceptNet"); tot = collections.Counter()
for r in sorted(cn, key=lambda r: -len(r["tuple"])):
    ws = [w for _, w in r["tuple"]]; pairs = [p for p, _ in r["tuple"]]
    heads = collections.Counter(p[0] for p in pairs)
    row = (len(pairs), sum(w > 2 for w in ws), sum(w >= 3 for w in ws), sum(w >= 4 for w in ws),
           sum(1 for a, b in pairs if " " not in a and " " not in b), sum(1 for a, b in pairs if DET.match(a) or DET.match(b)),
           sum(1 for h, c in heads.items() if c > 1))
    for k, v in zip(("pairs", "w>2", "w>=3", "w>=4", "single", "det", "multi_head"), row): tot[k] += v
    print(f"  {r['relation']:28}", *[f"{v:>6}" for v in row])
print("  TOTAL".ljust(30), *[f"{tot[k]:>6}" for k in ("pairs", "w>2", "w>=3", "w>=4", "single", "det", "multi_head")])

print("\n## Same_Relation_Wikidata")
wd = recs("Same_Relation_Wikidata")
sizes = [len(r["tuple"]) for r in wd]
print(" relations:", len(wd), "| size quantiles (10,25,50,75,90,99%):", qs(sizes), "| at the cap of 10000:", sum(s == 10000 for s in sizes),
      "| with <=10 pairs:", sum(s <= 10 for s in sizes), "| with >=100:", sum(s >= 100 for s in sizes))
pv = [t[2] for r in wd for t in r["tuple"]]
print(" page views quantiles:", qs(pv), "| pairs >=100k:", sum(v >= 100_000 for v in pv), "| >=1M:", sum(v >= 1_000_000 for v in pv), "| >=10M:", sum(v >= 10_000_000 for v in pv))
for th in (100_000, 1_000_000):
    per = [sum(1 for t in r["tuple"] if t[2] >= th) for r in wd]
    print(f" relations with >=20 pairs at page views >= {th:,}: {sum(p >= 20 for p in per)}; with >=100: {sum(p >= 100 for p in per)}; pairs in them capped at 200 per relation: {sum(min(p, 200) for p in per if p >= 20):,}")
# is the page-view count a property of the pair, the head or the tail?
by_head = collections.defaultdict(set); by_tail = collections.defaultdict(set)
for r in wd:
    for a, b, v in r["tuple"]:
        by_head[a].add(v); by_tail[b].add(v)
print(" heads that always carry one page-view value:", sum(1 for v in by_head.values() if len(v) == 1), "of", len(by_head),
      "| tails that always carry one value:", sum(1 for v in by_tail.values() if len(v) == 1), "of", len(by_tail))
r = wd[0]; srt = [t[2] for t in r["tuple"]]
print(" lists sorted by page views, descending:", sum(1 for r in wd if [t[2] for t in r["tuple"]] == sorted((t[2] for t in r["tuple"]), reverse=True)), "of", len(wd))
print(" largest 25 relations:", [(r["relation"][1], len(r["tuple"])) for r in sorted(wd, key=lambda r: -len(r["tuple"]))[:25]])
multi = []
for r in wd:
    heads = collections.Counter(t[0] for t in r["tuple"]); multi.append(sum(c for c in heads.values() if c > 1) / len(r["tuple"]))
print(" share of pairs whose head has more than one tail in its relation, quantiles over relations:", [round(x, 2) for x in qs(multi)])

print("\n## Analogous_Relation_ConceptNet")
for r in recs("Analogous_Relation_ConceptNet"):
    ws = [w for _, w in r["tuple"]]
    print(f"  {r['relation']:20} {len(r['tuple']):>6}  score quantiles {[round(x,1) for x in qs(ws)]}  e.g. {r['tuple'][0][0]} | {r['tuple'][len(r['tuple'])//2][0]}")
print("\n## Analogous_Relation_Wikidata")
aw = recs("Analogous_Relation_Wikidata")
pairs = [r for r in aw if "relation1" in r]; trip = [r for r in aw if "relation" in r]
print(" relation-pair records:", len(pairs), "| distinct relation1:", len({tuple(r['relation1']) for r in pairs}), "| distinct relation2:", len({tuple(r['relation2']) for r in pairs}),
      "| distinct relations in either place:", len({tuple(r[k]) for r in pairs for k in ('relation1','relation2')}))
same_ids = {r["relation"][0] for r in wd}
print(" relation ids of the pair records that are also a record of Same_Relation_Wikidata:", sum(1 for r in pairs for k in ('relation1','relation2') if r[k][0] in same_ids), "of", 2*len(pairs))
lists = collections.defaultdict(set)
for r in pairs:
    lists[tuple(r["relation1"])].add(json.dumps(r["tuple_r1"])); lists[tuple(r["relation2"])].add(json.dumps(r["tuple_r2"]))
print(" relations whose list is the same wherever the relation appears:", sum(1 for v in lists.values() if len(v) == 1), "of", len(lists))
same_lists = {r["relation"][0]: {(a, b) for a, b, _ in r["tuple"]} for r in wd}
sub = 0; tot = 0
for rel, ls in lists.items():
    got = {tuple(p) for p, _ in json.loads(next(iter(ls)))}; tot += 1
    if rel[0] in same_lists and got <= same_lists[rel[0]]: sub += 1
print(" relations whose pair list is contained in the Same_Relation_Wikidata list of that relation:", sub, "of", tot)
for r in pairs[:78]:
    print(f"   {r['relation1'][1]} ({r['len1']}) ~ {r['relation2'][1]} ({r['len2']})")
print(" three-term records:")
for r in trip:
    print(f"   {r['relation']:30} {r['len']:>6}  e.g. {r['tuple'][0][0]}")

print("\n## Overlap of AnalogyKB two-term sequences with AEH word items (lower case, whitespace collapsed; also with a leading a/an/the removed from KB terms)")
kb = set(); kb_len = set()
for f in ("Same_Relation_ConceptNet",):
    for r in recs(f):
        for p, _ in r["tuple"]: kb.add((norm(p[0]), norm(p[1]))); kb_len.add((DET.sub("", norm(p[0])), DET.sub("", norm(p[1]))))
for r in wd:
    for a, b, _ in r["tuple"]: kb.add((norm(a), norm(b)))
for r in pairs:
    for k in ("tuple_r1", "tuple_r2"):
        for p, _ in r[k]: kb.add((norm(p[0]), norm(p[1])))
kb_len |= kb
res = collections.defaultdict(collections.Counter)
for line in MANIFEST.open(encoding="utf-8"):
    it = json.loads(line)
    if it["kind"] != "word" or len(it["stem"]) != 2: continue
    key = (it["benchmark"], it["split"], "principal" if it["in_principal_evaluation"] else "")
    stem = tuple(norm(t) for t in it["stem"]); gold = tuple(norm(t) for t in it["options"][it["answer_no"] - 1])
    c = res[key]; c["n"] += 1
    c["stem"] += stem in kb_len; c["gold"] += gold in kb_len; c["both"] += (stem in kb_len and gold in kb_len)
    c["stem_rev"] += stem[::-1] in kb_len; c["either"] += (stem in kb_len or gold in kb_len)
print(" benchmark split use | items | stem pair in KB | gold pair in KB | both | either | stem reversed in KB")
for k in sorted(res): c = res[k]; print(f"  {k[0]:8} {k[1]:10} {k[2]:9} {c['n']:>5} {c['stem']:>5} {c['gold']:>5} {c['both']:>5} {c['either']:>5} {c['stem_rev']:>5}")
