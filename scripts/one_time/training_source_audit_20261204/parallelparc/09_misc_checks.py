"""Small remaining checks referenced in findings.md."""
import json, os, re
from collections import Counter
from common import RAW_REPO, read_csv, norm

D, P, E = 'datasets/', 'pipeline/', 'evaluation/'
_, mt = read_csv(P + 'human_validation_and_data_analysis/mturk_data.csv')
_, g = read_csv(D + 'gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv')
_, s = read_csv(D + 'silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv')
print('sample_id == source_id + target_subject (no separator):', sum(r['sample_id'] == r['source_id'] + r['target_subject'] for r in mt), 'of', len(mt))
print('   ... after stripping whitespace:', sum(r['sample_id'].strip() == (r['source_id'] + r['target_subject']).strip() for r in mt))
for nm, rows in (('gold', g), ('silver', s)):
    print(nm, 'sample_id == source_id + target_subject:', sum(r['sample_id'] == r['source_id'] + r['target_subject'] for r in rows), 'of', len(rows))

gk = {(norm(r['source_paragraph']), norm(r['target_paragraph'])) for r in g}
tr = [r for r in mt if r['is_train'] != '']
print('mturk_data is_train-flagged rows', len(tr), 'votes', Counter(r['sum_vote_analogy'] for r in tr).most_common(),
      '| of these in gold analogies:', sum((norm(r['source_paragraph']), norm(r['target_paragraph'])) in gk for r in tr))

with open(os.path.join(RAW_REPO, D + 'propara/grids.v1.train.json'), encoding='utf-8') as f:
    pp = [json.loads(l) for l in f if l.strip()]
with open(os.path.join(RAW_REPO, D + 'propara/grids.v1.train.tsv'), encoding='utf-8') as f:
    titles = [l[l.find('\t\tPROMPT:') + len('\t\tPROMPT:') + 1:l.find('\t-')] for l in f if '\t\tPROMPT:' in l]
ppn = {norm(' '.join(p['sentence_texts'])): t for p, t in zip(pp, titles)}
for nm, rows in (('gold', g), ('silver', s)):
    t_eq = sum(norm(ppn[norm(r['random_target_paragraph'])]) == norm(r['target_subject']) for r in rows)
    print(f'{nm}: random paragraph\'s ProPara title equals the record\'s target_subject: {t_eq}')
    w = Counter(len(ppn[norm(r['random_target_paragraph'])].split()) > 0 for r in rows)

# topics list for the report
c = Counter(r['source_subject'] for r in g + s)
print('distinct ProPara titles used as base topic in gold+silver:', len(c), 'of', len(set(titles)), 'ProPara train titles')
print('target_field distinct: gold', len({r['target_field'] for r in g}), 'silver', len({r['target_field'] for r in s}), '| top', Counter(r['target_field'] for r in g + s).most_common(8))
print('source_domain x target_domain (gold):', sorted(Counter((r['source_domain'], r['target_domain']) for r in g).items(), key=lambda x: -x[1])[:8])
# whitespace artefacts
for nm, rows in (('gold', g), ('silver', s)):
    for col in ('source_paragraph', 'target_paragraph', 'distractor_target_paragraph', 'random_target_paragraph', 'relations'):
        print(f'{nm} {col}: contains newline {sum(chr(10) in r[col] for r in rows)}, leading space {sum(r[col][:1] == " " for r in rows)}, double space {sum("  " in r[col] for r in rows)}, non-ASCII {sum(any(ord(ch) > 127 for ch in r[col]) for r in rows)}')
# typo propagation example: ProPara titles are crowd-written
print('example base titles with typos:', [t for t in sorted(set(r['source_subject'] for r in g + s)) if 'causs' in t or 'disburse' in t][:5])
# cross-set leakage of distractor-only cues
for nm, rows in (('gold', g), ('silver', s)):
    fin_d = sum(bool(re.search(r'\b(Finally|After|Following|Then|Subsequently|Afterward|Afterwards)\b', r['distractor_target_paragraph'])) for r in rows)
    fin_t = sum(bool(re.search(r'\b(Finally|After|Following|Then|Subsequently|Afterward|Afterwards)\b', r['target_paragraph'])) for r in rows)
    print(f'{nm}: records with a sequencing cue word (Finally/After/Following/Then/Subsequently/Afterward(s)) in distractor {fin_d} ({100*fin_d/len(rows):.1f}%) vs in analogous target {fin_t} ({100*fin_t/len(rows):.1f}%)')
