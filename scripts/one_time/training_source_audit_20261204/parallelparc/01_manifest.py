"""Write sha256.txt (every retained file) and file_inventory.tsv (bytes + record counts).

Also verifies that each retained repo file is byte-identical to the file in the clone.
"""
import csv, hashlib, json, os, sys
from common import RETAINED, RAW_REPO, SCRATCH, iter_files

CLONE = os.path.join(SCRATCH, 'clones', 'ParallelPARC')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def records(p):
    """(count, unit) or ('', 'n/a')."""
    if p.endswith('.csv'):
        with open(p, newline='', encoding='utf-8') as f:
            rows = list(csv.reader(f))
        hdr, body = rows[0], rows[1:]
        named = [i for i, h in enumerate(hdr) if h and not h.startswith('Unnamed')]
        filled = sum(1 for r in body if any(r[i].strip() for i in named))
        unit = 'CSV data rows (header excluded)'
        if filled != len(body):
            unit += f'; only {filled} rows have any non-index value'
        return len(body), unit
    if p.endswith('.jsonl'):
        with open(p, encoding='utf-8') as f:
            n = sum(1 for l in f if l.strip())
        return n, 'JSON lines'
    if p.endswith('grids.v1.train.json'):
        with open(p, encoding='utf-8') as f:
            n = sum(1 for l in f if l.strip())
        return n, 'JSON lines (one ProPara paragraph each)'
    if p.endswith('grids.v1.train.tsv'):
        with open(p, encoding='utf-8') as f:
            lines = f.readlines()
        n = sum(1 for l in lines if '\t\tPROMPT:' in l)
        return n, f'ProPara paragraphs (PROMPT rows; {len(lines)} physical lines)'
    if p.endswith('.arrow'):
        import pyarrow as pa
        with pa.memory_map(p) as src:
            try:
                t = pa.ipc.open_stream(src).read_all()
            except Exception:
                t = pa.ipc.open_file(src).read_all()
        return t.num_rows, f'Arrow rows ({t.num_columns} columns)'
    return '', 'n/a (documentation/code/prompt/metadata)'


files = iter_files(RETAINED)
mismatch = 0
with open(os.path.join(SCRATCH, 'sha256.txt'), 'w') as fs, \
        open(os.path.join(SCRATCH, 'file_inventory.tsv'), 'w') as ft:
    ft.write('relative_path\tbytes\trecords\trecord_unit\tsha256\n')
    for rel in files:
        p = os.path.join(RETAINED, rel)
        h = sha(p)
        fs.write(f'{h}  {rel}\n')
        n, unit = records(p)
        ft.write(f'{rel}\t{os.path.getsize(p)}\t{n}\t{unit}\t{h}\n')
        if rel.startswith('github_orensul_ParallelPARC/'):
            c = os.path.join(CLONE, rel.split('/', 1)[1])
            if sha(c) != h:
                mismatch += 1
                print('MISMATCH vs clone:', rel)
print('retained files:', len(files), 'total bytes:', sum(os.path.getsize(os.path.join(RETAINED, r)) for r in files))
print('mismatches vs clone:', mismatch)
