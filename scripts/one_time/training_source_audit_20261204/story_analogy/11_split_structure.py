"""Is there any hidden train/validation/test structure in the row order of StoryAnalogy.csv?
The paper says 500 pairs per domain were held out for test and 500 per domain for validation."""
from collections import Counter

from common import OUT, load_pairs

rows = load_pairs()
N = len(rows)
doms = ["propara", "rocstories", "wordanalogy", "conceptnet"]
print("domain counts (propara, rocstories, wordanalogy, conceptnet) per 2,000-row block:")
for i in range(0, N, 2000):
    c = Counter(r["domain"] for r in rows[i:i + 2000])
    print(i, tuple(c.get(d, 0) for d in doms))
for a, b in ((0, 2000), (0, 4000), (N - 4000, N - 2000), (N - 2000, N), (N - 4000, N)):
    c = Counter(r["domain"] for r in rows[a:b])
    print(f"rows [{a},{b}):", tuple(c.get(d, 0) for d in doms))
runs = Counter()
cur, n = None, 0
for r in rows:
    if r["domain"] == cur:
        n += 1
    else:
        if cur:
            runs[n] += 1
        cur, n = r["domain"], 1
runs[n] += 1
print("lengths of runs of identical domain:", sorted(runs.items()))
t = [int(x) for x in open(OUT + "/04_mcq_target_rows.txt").read().split()]
print("MCQ target rows per 4,000-row block:", sorted(Counter(x // 4000 for x in t).items()))
