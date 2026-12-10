"""Hash every retained file; write sha256.txt (sha256sum format) and sha256_sizes.tsv."""
import csv
import hashlib
import json
import os

from common import RETAINED, SCRATCH

rows = []
for root, dirs, files in os.walk(RETAINED):
    dirs.sort()
    for fn in sorted(files):
        p = os.path.join(root, fn)
        rel = os.path.relpath(p, RETAINED)
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        size = os.path.getsize(p)
        records = ""
        note = ""
        if fn.endswith(".csv"):
            with open(p, newline="", encoding="utf-8") as f:
                n = sum(1 for _ in csv.reader(f)) - 1
            with open(p, "rb") as f:
                phys = f.read().count(b"\n")
            records = str(n)
            note = f"CSV data rows excluding 1 header row; {phys} physical lines"
        elif fn.endswith(".json"):
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            records = str(len(d))
            note = "JSON array elements (multiple-choice questions)"
        rows.append((h.hexdigest(), size, rel, records, note))

rows.sort(key=lambda r: r[2])
with open(os.path.join(SCRATCH, "sha256.txt"), "w", encoding="utf-8") as f:
    for sha, size, rel, records, note in rows:
        f.write(f"{sha}  {rel}\n")
with open(os.path.join(SCRATCH, "sha256_sizes.tsv"), "w", encoding="utf-8") as f:
    f.write("sha256\tbytes\trecords\trelative_path\tnote\n")
    for sha, size, rel, records, note in rows:
        f.write(f"{sha}\t{size}\t{records}\t{rel}\t{note}\n")
for r in rows:
    print(r[0][:16], r[1], r[3] or "-", r[2])
print("files:", len(rows), "total bytes:", sum(r[1] for r in rows))
