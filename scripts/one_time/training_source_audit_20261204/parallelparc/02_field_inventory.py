"""Complete source-field inventory for every retained data file.

Output: out/field_inventory.tsv  (file, n_records, field, inferred_type, non_empty, distinct, min_len, max_len, example)
"""
import json, os, re
from collections import OrderedDict
from common import RAW_REPO, OUT, iter_files, read_csv


def infer(vals):
    nz = [v for v in vals if v != '']
    if not nz:
        return 'empty'
    if all(re.fullmatch(r'-?\d+', v) for v in nz):
        return 'int'
    if all(re.fullmatch(r'-?\d+(\.\d+)?([eE]-?\d+)?', v) for v in nz):
        return 'float' if any('.' in v for v in nz) else 'int'
    if all(v in ('True', 'False') for v in nz):
        return 'bool'
    js = 0
    for v in nz[:200]:
        if v[:1] in '[{':
            try:
                o = json.loads(v)
                js += 1
            except Exception:
                pass
    if js == len(nz[:200]):
        o = json.loads(nz[0])
        if isinstance(o, list):
            lens = sorted({len(json.loads(v)) for v in nz})
            return f'JSON list (lengths {lens}) of {type(o[0]).__name__}'
        return 'JSON object'
    return 'str'


def ex(v, n=110):
    v = v.replace('\t', ' ').replace('\r', ' ').replace('\n', ' \\n ')
    return v if len(v) <= n else v[:n] + '…'


rows_out = []


def add(file, nrec, field, vals):
    nz = [v for v in vals if v != '']
    lens = [len(v) for v in nz] or [0]
    rows_out.append([file, nrec, field, infer(vals), len(nz), len(set(nz)), min(lens), max(lens), ex(nz[0]) if nz else ''])


for rel in iter_files(RAW_REPO):
    p = os.path.join(RAW_REPO, rel)
    if rel.endswith('.csv'):
        names, rows = read_csv(rel)
        for n in names:
            add(rel, len(rows), n, [r[n] for r in rows])
    elif rel.endswith('.jsonl') or rel.endswith('grids.v1.train.json'):
        with open(p, encoding='utf-8') as f:
            objs = [json.loads(l) for l in f if l.strip()]
        keys = OrderedDict()
        for o in objs:
            for k in o:
                keys[k] = 1
        for k in keys:
            vals = []
            types = set()
            for o in objs:
                v = o.get(k, '')
                types.add(type(v).__name__)
                vals.append(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))
            add(rel, len(objs), k, vals)
            rows_out[-1][3] = 'JSON ' + '/'.join(sorted(types))
            if any(isinstance(o.get(k), list) for o in objs):
                lens = [len(o[k]) for o in objs]
                inner = {type(x).__name__ for o in objs for x in o[k]}
                rows_out[-1][3] += f' (len {min(lens)}–{max(lens)}; items {"/".join(sorted(inner))})'
    elif rel.endswith('.arrow'):
        import pyarrow as pa
        with pa.memory_map(p) as src:
            try:
                t = pa.ipc.open_stream(src).read_all()
            except Exception:
                t = pa.ipc.open_file(src).read_all()
        for name in t.column_names:
            col = t.column(name).to_pylist()
            vals = [v if isinstance(v, str) else json.dumps(v) for v in col]
            add(rel, t.num_rows, name, vals)
            rows_out[-1][3] = 'arrow ' + str(t.schema.field(name).type)
    elif rel.endswith('grids.v1.train.tsv'):
        with open(p, encoding='utf-8') as f:
            lines = [l.rstrip('\n') for l in f]
        widths = {}
        for l in lines:
            widths[len(l.split('\t'))] = widths.get(len(l.split('\t')), 0) + 1
        rows_out.append([rel, len(lines), '<grid lines>', f'tab-separated state grid; column-count histogram {dict(sorted(widths.items()))}',
                         sum(1 for l in lines if l.strip()), '', '', '', ex(next(l for l in lines if 'PROMPT' in l))])

with open(os.path.join(OUT, 'field_inventory.tsv'), 'w', encoding='utf-8') as f:
    f.write('file\tn_records\tfield\tinferred_type\tnon_empty\tdistinct\tmin_len\tmax_len\texample\n')
    for r in rows_out:
        f.write('\t'.join(str(x) for x in r) + '\n')
print('fields:', len(rows_out))
