"""Candidates whose target copies the one-shot example of the generation prompt (water pump)."""
from collections import Counter
from common import read_csv, norm
_, mt = read_csv('pipeline/human_validation_and_data_analysis/mturk_data.csv')
sets = {}
for nm, rel in (('gold', 'datasets/gold_test_set/gold_set_analogies.csv'), ('silver', 'datasets/silver_training_set/silver_set_analogies.csv')):
    for r in read_csv(rel)[1]:
        sets[(norm(r['source_paragraph']), norm(r['target_paragraph']))] = nm
ex = 'how does a mechanical system of water pump works?'
c_exact, c_any = Counter(), Counter()
for r in mt:
    s = sets.get((norm(r['source_paragraph']), norm(r['target_paragraph'])), 'other candidate (votes %s)' % (r['sum_vote_analogy'] or 'none'))
    t = norm(r['target_subject'])
    if t == ex:
        c_exact[s] += 1
        if s in ('gold', 'silver'):
            print('  ', s, r['sample_id'], '| base:', r['source_subject'], '| relations:', ' '.join(r['relations'].split()))
    if 'water pump' in t:
        c_any[s] += 1
print('target_subject == one-shot example title:', sum(c_exact.values()), sorted(c_exact.items()))
print('target_subject contains "water pump":', sum(c_any.values()), sorted(c_any.items()))
print('base title mentions circuit:', sum('circuit' in norm(r['source_subject']) for r in mt), '| target title mentions circuit:', sum('circuit' in norm(r['target_subject']) for r in mt))
