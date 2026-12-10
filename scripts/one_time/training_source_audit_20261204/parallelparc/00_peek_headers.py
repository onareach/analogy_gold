"""Print header + row count for every CSV/JSONL in the retained ParallelPARC tree."""
import csv, json, os, sys
from common import RAW_REPO, iter_files

csv.field_size_limit(sys.maxsize)
for rel in iter_files(RAW_REPO):
    p = os.path.join(RAW_REPO, rel)
    if rel.endswith('.csv'):
        with open(p, newline='', encoding='utf-8') as f:
            r = csv.reader(f)
            rows = list(r)
        print(f"{rel}\n   rows={len(rows)-1} ncols={len(rows[0])} widths={sorted(set(len(x) for x in rows))}\n   {rows[0]}")
    elif rel.endswith('.jsonl'):
        with open(p, encoding='utf-8') as f:
            objs = [json.loads(l) for l in f if l.strip()]
        keys = sorted({k for o in objs for k in o})
        print(f"{rel}\n   rows={len(objs)} keys={keys}")
