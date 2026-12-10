"""Datasets, splits, provenance, grouping keys (sections a, c, d, e of the findings)."""
import json, os, re
from collections import Counter, defaultdict
from common import RAW_REPO, read_csv, norm

D = 'datasets/'
P = 'pipeline/'


def key(r):
    return (norm(r['source_paragraph']), norm(r['target_paragraph']))


print('=== ProPara (datasets/propara) ===')
with open(os.path.join(RAW_REPO, D + 'propara/grids.v1.train.json'), encoding='utf-8') as f:
    pp = [json.loads(l) for l in f if l.strip()]
with open(os.path.join(RAW_REPO, D + 'propara/grids.v1.train.tsv'), encoding='utf-8') as f:
    lines = f.readlines()
titles = []
tsv_ids = []
for l in lines:
    if '\t\tPROMPT:' in l:
        s = l.find('\t\tPROMPT:') + len('\t\tPROMPT:')
        titles.append(l[s + 1:l.find('\t-')])
        tsv_ids.append(l.split('\t')[0])
print('json paragraphs', len(pp), 'tsv PROMPT rows', len(titles), 'ids aligned', [p['para_id'] for p in pp] == tsv_ids)
pid2title = {p['para_id']: t for p, t in zip(pp, titles)}
print('distinct para_id', len(pid2title), 'distinct titles (exact)', len(set(titles)), 'distinct titles (normalised)', len({norm(t) for t in titles}))
tc = Counter(titles)
print('paragraphs per title: min/median/max', min(tc.values()), sorted(tc.values())[len(tc) // 2], max(tc.values()), 'histogram', sorted(Counter(tc.values()).items()))
pp_text = {norm(' '.join(p['sentence_texts'])): p['para_id'] for p in pp}
pp_text_nl = {'\n'.join(p['sentence_texts']): p['para_id'] for p in pp}

print('\n=== Candidate generation files ===')
_, allc = read_csv(P + 'analogy_candidates_generation/analogy_candidates_dataset/GPT3_analogies_propara_topics_relations_mappings.csv')
_, filt = read_csv(P + 'analogy_candidates_generation/analogy_candidates_dataset/GPT3_analogies_propara_topics_relations_filtered.csv')
for name, rows in (('mappings(all)', allc), ('filtered', filt)):
    per = Counter(r['source_id'] for r in rows)
    print(name, 'rows', len(rows), 'distinct source_id', len(per), 'distinct source_subject', len({r['source_subject'] for r in rows}),
          'cands per source_id histogram', sorted(Counter(per.values()).items()))
    print('   target_domain', Counter(r['target_domain'] for r in rows).most_common())
    print('   source_domain', Counter(r['source_domain'] for r in rows).most_common())
    print('   n "like" per relations', sorted(Counter(r['relations'].split().count('like') for r in rows).items()))
missing = sorted(set(pid2title) - {r['source_id'] for r in allc}, key=int)
print('ProPara para_ids with no candidate rows:', missing)
bad = [r for r in allc if r['source_id'] in pid2title and pid2title[r['source_id']] != r['source_subject']]
print('rows whose source_subject != ProPara title of source_id:', len(bad), 'unknown source_id:', sum(1 for r in allc if r['source_id'] not in pid2title))
# Is the source paragraph the ProPara paragraph?
same = sum(1 for r in filt if norm(r['source_paragraph']) in pp_text)
print('filtered candidates whose source_paragraph is (normalised) identical to a ProPara paragraph:', same, 'of', len(filt))
print('distinct source_paragraph texts in filtered:', len({norm(r['source_paragraph']) for r in filt}))
filt_keys = Counter(key(r) for r in filt)
print('filtered distinct (source_par,target_par) keys', len(filt_keys))
allc_keys = {key(r) for r in allc}
print('filtered subset of mappings by key:', all(k in allc_keys for k in filt_keys))

print('\n=== mturk_data.csv (all 4288 candidates + human votes) ===')
_, mt = read_csv(P + 'human_validation_and_data_analysis/mturk_data.csv')
mt_by_key = {key(r): r for r in mt}
print('rows', len(mt), 'distinct keys', len(mt_by_key), 'same key set as filtered:', set(mt_by_key) == set(filt_keys))
print('sample_id distinct', len({r['sample_id'] for r in mt}), '| sample_id == source_id + "_" + target_subject?',
      sum(1 for r in mt if r['sample_id'] == r['source_id'] + '_' + r['target_subject']), 'of', len(mt))
print('sum_vote_analogy', sorted(Counter(r['sum_vote_analogy'] for r in mt).items()))
print('analogy_type', Counter(r['analogy_type'] for r in mt).most_common())
print('is_train', Counter(r['is_train'] for r in mt).most_common(), 'count_annotations', Counter(r['count_annotations'] for r in mt).most_common())
ann = [r for r in mt if r['sum_vote_analogy'] != '']
print('annotated', len(ann), 'perfect agreement (0 or 3) %.2f%%' % (100 * sum(r['sum_vote_analogy'] in '03' for r in ann) / len(ann)))
print('vote x analogy_type(lower):')
for v in '0123':
    print('  ', v, Counter(r['analogy_type'].lower() for r in ann if r['sum_vote_analogy'] == v).most_common())
print('non-empty not_analogy_reasons by vote', sorted(Counter(r['sum_vote_analogy'] for r in ann if r['not_analogy_reasons']).items()))

print('\n=== auto-labelling ===')
_, tr = read_csv(P + 'auto_labeling/auto_label_data/auto_label_train.csv')
print('auto_label_train rows', len(tr), 'isAnalogy', sorted(Counter(r['isAnalogy(0-3)'] for r in tr).items()), 'is_train', Counter(r['is_train'] for r in tr).most_common())
print('   is_train==1 by label', sorted(Counter(r['isAnalogy(0-3)'] for r in tr if r['is_train'] in ('1', '1.0')).items()))
_, sh = read_csv(P + 'auto_labeling/auto_label_data/shuffled_data_for_prediction_2905.csv')
print('shuffled_data_for_prediction rows', len(sh), 'sum_vote', sorted(Counter(r['sum_vote_analogy'] for r in sh).items()))
preds = {}
tot = 0
for b in range(1, 9):
    _, rows = read_csv(P + f'human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_{b}.csv')
    tot += len(rows)
    c = Counter(r['predicted_label'] for r in rows)
    print('  batch', b, len(rows), sorted(c.items()))
    for r in rows:
        preds[key(r)] = r['predicted_label']
print('batches total rows', tot, 'distinct keys', len(preds), 'pred dist', sorted(Counter(preds.values()).items()),
      '0-or-3:', sum(v in '03' for v in preds.values()))
print('batch keys all in mturk_data:', all(k in mt_by_key for k in preds))
x = Counter((preds[k], mt_by_key[k]['sum_vote_analogy']) for k in preds)
print('pred x human sum_vote (batches):', sorted(x.items()))

print('\n=== gold / silver sets ===')
sets = {}
for name, rel in [('gold_analogies', D + 'gold_test_set/gold_set_analogies.csv'),
                  ('gold_disagree', D + 'gold_set_annotators_disagreements.csv'),
                  ('gold_inspect', D + 'gold_set_candidates_for_further_inspection.csv'),
                  ('silver_analogies', D + 'silver_training_set/silver_set_analogies.csv'),
                  ('silver_disagree', D + 'silver_set_annotators_disagreements.csv'),
                  ('silver_inspect', D + 'silver_set_candidates_for_further_inspection.csv')]:
    _, rows = read_csv(rel)
    sets[name] = rows
    ks = [key(r) for r in rows]
    inm = sum(k in mt_by_key for k in ks)
    votes = Counter(mt_by_key[k]['sum_vote_analogy'] for k in ks if k in mt_by_key)
    pr = Counter(preds.get(k, 'not in batches 1-8') for k in ks)
    print(f'{name}: rows {len(rows)} distinct keys {len(set(ks))} distinct sample_id {len({r["sample_id"] for r in rows})} in mturk_data {inm}')
    print('    human sum_vote (from mturk_data):', sorted(votes.items()))
    print('    GPT-4 predicted_label (from batches 1-8):', sorted(pr.items()))
    for c in ('analogy_type', 'sum_vote_analogy', 'predicted_label'):
        if c in rows[0]:
            cc = Counter(r[c] for r in rows)
            print(f'    own column {c}:', cc.most_common(6), '(distinct %d)' % len(cc))
    print('    source_id', len({r['source_id'] for r in rows}), 'source_subject', len({r['source_subject'] for r in rows}),
          'target_subject', len({r['target_subject'] for r in rows}))
    print('    source_domain', Counter(r['source_domain'] for r in rows).most_common())
    print('    target_domain', Counter(r['target_domain'] for r in rows).most_common())
allkeys = Counter()
for n, rows in sets.items():
    for r in rows:
        allkeys[key(r)] += 1
print('union of the six files: distinct keys', len(allkeys), 'keys in >1 file', sum(v > 1 for v in allkeys.values()),
      'mturk_data keys in none of the six:', sum(k not in allkeys for k in mt_by_key))
rest = [mt_by_key[k] for k in mt_by_key if k not in allkeys]
print('   those leftover rows: sum_vote', Counter(r['sum_vote_analogy'] for r in rest).most_common(), 'pred', Counter(preds.get(key(r), 'none') for r in rest).most_common(),
      'is_train', Counter(r['is_train'] for r in rest).most_common())

g, s = sets['gold_analogies'], sets['silver_analogies']
print('\n=== grouping keys gold vs silver positives ===')
for col in ('source_id', 'source_subject', 'target_subject', 'source_paragraph', 'target_paragraph'):
    a, b = {norm(r[col]) for r in g}, {norm(r[col]) for r in s}
    print(f'{col}: gold distinct {len(a)}, silver distinct {len(b)}, shared {len(a & b)}; silver rows whose value also occurs in gold: {sum(norm(r[col]) in a for r in s)}; gold rows whose value occurs in silver: {sum(norm(r[col]) in b for r in g)}')
for nm, rows in (('gold', g), ('silver', s), ('gold+silver', g + s)):
    for col in ('source_id', 'source_subject'):
        c = Counter(r[col] for r in rows)
        v = sorted(c.values())
        print(f'{nm} analogies per {col}: groups {len(c)} min {v[0]} median {v[len(v)//2]} mean {sum(v)/len(v):.2f} max {v[-1]} hist {sorted(Counter(v).items())}')
    c = Counter(r['source_subject'] for r in rows)
    print('   top topics', c.most_common(5))
print('gold analogy_type', Counter(r['analogy_type'] for r in g).most_common())
print('gold analogy_type x same-domain(source_domain==target_domain):', Counter((r['analogy_type'], r['source_domain'] == r['target_domain']) for r in g).most_common())
print('silver same-domain:', Counter(r['source_domain'] == r['target_domain'] for r in s).most_common())
print('relations per record ("like" count): gold', sorted(Counter(r['relations'].split().count('like') for r in g).items()),
      'silver', sorted(Counter(r['relations'].split().count('like') for r in s).items()))
rx = re.compile(r'^\s*\(([^()]*)\)\s*like\s*\(([^()]*)\)\.?\s*$')
for nm, rows in (('gold', g), ('silver', s)):
    ok = tot = tri = 0
    for r in rows:
        for line in r['relations'].splitlines():
            if not line.strip():
                continue
            tot += 1
            m = rx.match(line)
            if m:
                ok += 1
                if len(m.group(1).split(',')) == 3 and len(m.group(2).split(',')) == 3:
                    tri += 1
    print(f'{nm}: relation lines {tot}, match "(..) like (..)" {ok}, both sides exactly 3 comma-separated parts {tri}; lines/record {Counter(len([l for l in r["relations"].splitlines() if l.strip()]) for r in rows).most_common()}')
# duplicated sample ids in silver
c = Counter(r['sample_id'] for r in s)
print('silver duplicated sample_id values:', [(k, v) for k, v in c.items() if v > 1])
