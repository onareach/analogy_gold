"""Shared paths/helpers for the ParallelPARC audit scripts (read-only on project data)."""
import csv, os, re, sys

csv.field_size_limit(sys.maxsize)

PROJECT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
RAW = os.path.join(PROJECT, 'data', 'raw')
RETAINED = os.path.join(RAW, 'parallelparc')
RAW_REPO = os.path.join(RETAINED, 'github_orensul_ParallelPARC')
SCRATCH = os.path.join(PROJECT, "data", "exports", "training_source_audit", "parallelparc")
OUT = os.path.join(SCRATCH, 'out')
os.makedirs(OUT, exist_ok=True)


def iter_files(root):
    res = []
    for d, _, fs in os.walk(root):
        for f in fs:
            res.append(os.path.relpath(os.path.join(d, f), root))
    return sorted(res)


def read_csv(rel, root=RAW_REPO):
    """Return (header, list-of-dict rows). Every value is the raw string; nothing is coerced."""
    with open(os.path.join(root, rel), newline='', encoding='utf-8') as f:
        r = csv.reader(f)
        rows = list(r)
    header = rows[0]
    # pandas-written unnamed index columns have an empty header cell
    names = []
    for i, h in enumerate(header):
        names.append(h if h != '' else f'<unnamed:{i}>')
    out = []
    for row in rows[1:]:
        assert len(row) == len(names), (rel, len(row), len(names))
        out.append(dict(zip(names, row)))
    return names, out


def norm(s):
    """Case/whitespace-normalised text key."""
    return re.sub(r'\s+', ' ', s).strip().lower()


def pct(vals, q):
    """Nearest-rank-with-linear-interpolation percentile (same as numpy default)."""
    v = sorted(vals)
    if not v:
        return float('nan')
    k = (len(v) - 1) * q / 100.0
    lo = int(k)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)
