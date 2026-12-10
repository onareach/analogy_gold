"""Assemble findings.md from findings_template.md + generated fragments."""
import csv, os
from common import SCRATCH, OUT

def rd(p):
    with open(p, encoding='utf-8') as f:
        return f.read().rstrip('\n')

t = rd(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'findings_template.md'))

# length table
with open(os.path.join(OUT, 'length_stats.tsv'), newline='', encoding='utf-8') as f:
    L = list(csv.DictReader(f, delimiter='\t'))
def n(x):
    x = float(x)
    return str(int(x)) if x == int(x) else f'{x:.1f}'
rows = ['| Text | n | Words: min | median | p90 | p99 | max | Chars: min | median | p90 | p99 | max |', '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for r in L:
    rows.append('| ' + ' | '.join([r['text'], r['n']] + [n(r[c]) for c in ('words_min', 'words_p50', 'words_p90', 'words_p99', 'words_max', 'chars_min', 'chars_p50', 'chars_p90', 'chars_p99', 'chars_max')]) + ' |')
lengths = '\n'.join(rows)

# retained-file table
with open(os.path.join(SCRATCH, 'file_inventory.tsv'), newline='', encoding='utf-8') as f:
    F = list(csv.DictReader(f, delimiter='\t'))
rows = ['| # | Relative path | Bytes | Records | sha256 (first 12) |', '|---:|---|---:|---:|---|']
tot = 0
for i, r in enumerate(F, 1):
    tot += int(r['bytes'])
    rows.append(f"| {i} | `{r['relative_path']}` | {int(r['bytes']):,} | {r['records']} | `{r['sha256'][:12]}` |")
rows.append(f'| | **{len(F)} files** | **{tot:,}** | | |')
retained = '\n'.join(rows)

# examples: demote headings one level is not needed (#### already)
subs = {'{{CORE_FIELDS}}': rd(os.path.join(OUT, 'frag_core_fields.md')), '{{GLOSSARY}}': rd(os.path.join(OUT, 'frag_field_glossary.md')),
        '{{FILE_COLUMNS}}': rd(os.path.join(OUT, 'frag_file_columns.md')), '{{LENGTHS}}': lengths, '{{EXAMPLES}}': rd(os.path.join(OUT, 'examples.md')), '{{RETAINED}}': retained}
for k, v in subs.items():
    assert t.count(k) == 1, k
    t = t.replace(k, v)
assert '{{' not in t
with open(os.path.join(SCRATCH, 'findings.md'), 'w', encoding='utf-8') as f:
    f.write(t + '\n')
print('findings.md written:', len(t.split()), 'words,', len(t), 'chars,', t.count('\n') + 1, 'lines; retained files', len(F), 'bytes', tot)
