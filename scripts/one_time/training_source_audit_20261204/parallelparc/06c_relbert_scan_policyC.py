"""(i) relbert_scientific_and_creative_analogy/data.jsonl vs the SCAN CSV and vs ProPara-Logy titles; (ii) policy C topic count."""
import csv, json, os, re
from collections import Counter
from common import RAW, read_csv, norm
with open(os.path.join(RAW, 'scan_analogies/data/SCAN_dataset.csv'), newline='', encoding='utf-8') as f:
    scan = {(norm(r['target']), norm(r['source'])) for r in csv.DictReader(f)}
rb = [json.loads(l) for l in open(os.path.join(RAW, 'relbert_scientific_and_creative_analogy/data.jsonl'), encoding='utf-8')]
pairs = [(norm(r['target'][0]), norm(r['source'][0])) for r in rb]
print('relbert_scientific_and_creative_analogy rows', len(rb), 'types', dict(Counter(r['type'] for r in rb)), 'distinct (target, source) heads', len(set(pairs)))
print('   heads that are a SCAN_dataset.csv (target, source) mapping:', sum(p in scan for p in set(pairs)), '| not in SCAN csv:', sorted(p for p in set(pairs) if p not in scan))
_, mt = read_csv('pipeline/human_validation_and_data_analysis/mturk_data.csv')
hits = Counter()
for t, s in set(pairs):
    rt = re.compile(r'\b' + re.escape(t) + r'(?:s|es)?\b', re.I); rs = re.compile(r'\b' + re.escape(s) + r'(?:s|es)?\b', re.I)
    for r in mt:
        a, b = r['source_subject'], r['target_subject']
        if (rt.search(a) and rs.search(b)) or (rs.search(a) and rt.search(b)):
            hits[(t, s, r['sum_vote_analogy'] or 'no votes')] += 1
print('   literal title-level coincidences (no synonyms) among all 4288 candidates:', sorted(hits.items()))
_, g = read_csv('datasets/gold_test_set/gold_set_analogies.csv')
_, d = read_csv('datasets/gold_set_annotators_disagreements.csv')
two = [r for r in d if r['sum_vote_analogy'] == '2.0']
pc = g + two
print('policy C: records', len(pc), 'distinct source_subject', len({norm(r['source_subject']) for r in pc}), 'distinct source_id', len({r['source_id'] for r in pc}),
      '| the 108 alone: source_subject', len({norm(r['source_subject']) for r in two}), 'new topics not in gold', len({norm(r['source_subject']) for r in two} - {norm(r['source_subject']) for r in g}))
w = [len((r['source_paragraph'] + ' ' + r['target_paragraph']).split()) for r in pc]
print('policy C: pair words total', sum(w), 'est. T5 tokens at 1.325/word', round(sum(w) * 1.325))
