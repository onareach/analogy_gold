"""Representative examples (j) -> out/examples.md ; policy volumes (k) and extra counts -> stdout."""
import json, os, re
from collections import Counter, defaultdict
from common import RAW_REPO, OUT, read_csv, norm, pct

D, P, E = 'datasets/', 'pipeline/', 'evaluation/'
_, g = read_csv(D + 'gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv')
_, g0 = read_csv(D + 'gold_test_set/gold_set_analogies.csv')
_, s = read_csv(D + 'silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv')
_, gd = read_csv(P + 'distractors_generation/gold_set_distractors/distractors.csv')
_, sd = read_csv(P + 'distractors_generation/silver_set_distractors/distractors.csv')
_, mca = read_csv(E + 'models_evaluation/proparalogy/experiments/data_for_eval_random_distractor_multiple_choice_task.csv')
_, mcb = read_csv(E + 'models_evaluation/proparalogy/experiments/data_for_eval_random_candidates_multiple_choice_task.csv')
_, bt = read_csv(E + 'models_evaluation/proparalogy/experiments/data_for_eval_balanced_shuffled_binary_task.csv')
_, gi = read_csv(D + 'gold_set_candidates_for_further_inspection.csv')
_, gdis = read_csv(D + 'gold_set_annotators_disagreements.csv')
_, sdis = read_csv(D + 'silver_set_annotators_disagreements.csv')
_, mt = read_csv(P + 'human_validation_and_data_analysis/mturk_data.csv')


def k(r):
    return (norm(r['source_paragraph']), norm(r['target_paragraph']))


gdk = {k(r): r for r in gd}
sdk = {k(r): r for r in sd}
g0k = {k(r): r for r in g0}
mtk = {k(r): r for r in mt}


def words(r):
    return len((r['source_paragraph'] + ' ' + r['target_paragraph']).split())


def pick(rows, cond, lo=85, hi=100):
    for r in rows:
        if cond(r) and lo <= words(r) <= hi:
            return r
    return next(r for r in rows if cond(r))


def clean(r):
    return {('(unnamed index column)' if c.startswith('<unnamed') else c): v for c, v in r.items()}


md = []


def block(title, note, obj, file):
    md.append(f'#### {title}\n')
    md.append(f'Source file: `{file}`. {note}\n')
    md.append('```json\n' + json.dumps(obj, indent=1, ensure_ascii=False) + '\n```\n')


e1 = pick(g, lambda r: r['analogy_type'] == 'close analogy' and r['source_domain'] == r['target_domain'])
tr = gdk[k(e1)]
block('Example 1 - GOLD, close analogy, with challenging distractor, random distractor and distractor-generation trace',
      'All 14 columns of the full gold file, then `sum_vote_analogy` from `gold_set_analogies.csv` and the GPT-4 trace columns from `pipeline/distractors_generation/gold_set_distractors/distractors.csv`.',
      {'record': clean(e1), 'sum_vote_analogy (gold_set_analogies.csv)': g0k[k(e1)]['sum_vote_analogy'],
       'distractor_trace': {c: tr[c] for c in ('target_events_order', 'target_new_events_order', 'explanation', 'new_paragraph')}},
      D + 'gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv')
e2 = pick(g, lambda r: r['analogy_type'] == 'far analogy' and r['target_domain'] == 'Social Sciences')
block('Example 2 - GOLD, far analogy (natural-science base, social-science target)', 'All 14 columns.', clean(e2),
      D + 'gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv')
m = next(r for r in mca if r['sample_id'] == e2['sample_id'])
block('Example 3 - Multiple-choice ADVANCED item built from Example 2',
      'Four candidates: the analogous target, its challenging distractor, a random ProPara paragraph, and a GPT-4 distractor of that random paragraph. `ground_truth` is the position (C1-C4) of the analogous target in `shuffled_candidates`.',
      clean(m), E + 'models_evaluation/proparalogy/experiments/data_for_eval_random_distractor_multiple_choice_task.csv')
e4 = pick(s, lambda r: r['source_domain'] == r['target_domain'])
tr = sdk[k(e4)]
block('Example 4 - SILVER positive, same broad domain (close/far label NOT supplied for silver), with both distractors and trace',
      'All 13 columns of the full silver file plus the GPT-4 trace columns from `pipeline/distractors_generation/silver_set_distractors/distractors.csv`. Note the single-line `relations` format used in silver files.',
      {'record': clean(e4), 'distractor_trace': {c: tr[c] for c in ('target_events_order', 'target_new_events_order', 'explanation', 'new_paragraph')}},
      D + 'silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv')
e5 = pick(s, lambda r: r['source_domain'] != r['target_domain'] and r['target_domain'] == 'Engineering')
block('Example 5 - SILVER positive, cross-domain (natural-science/biomedical base, engineering target)', 'All 13 columns.', clean(e5),
      D + 'silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv')
rows = [r for r in bt if r['sample_id'] == e1['sample_id']]
other = next(r for r in bt if r['type'] == 'random' and 85 <= words(r) <= 110)
dis = next(r for r in bt if r['type'] == 'distractor' and 85 <= words(r) <= 110)
block('Example 6 - Binary-task rows (one simple/random negative, one challenging negative)',
      'Each binary row is (base, one target paragraph, label). All 310 gold positives are present; the 310 negatives are 155 random paragraphs and 155 challenging distractors, spread unevenly over the records: 81 gold records have no negative row, 148 have one and 81 have both.',
      [clean(other), clean(dis)], E + 'models_evaluation/proparalogy/experiments/data_for_eval_balanced_shuffled_binary_task.csv')
rej = pick(gi, lambda r: 'misinformation' in r['analogy_type'].lower())
block('Example 7 - Human-REJECTED candidate (0 of 3 votes; "for further inspection")',
      'In this file the column named `analogy_type` actually holds the annotators\' rejection reasons (concatenated with " ; ").', clean(rej),
      D + 'gold_set_candidates_for_further_inspection.csv')
dz = pick(gdis, lambda r: r['sum_vote_analogy'] == '2.0')
block('Example 8 - Annotator DISAGREEMENT (2 of 3 votes for analogy)',
      '`not_analogy_reasons` for this record is taken from `pipeline/human_validation_and_data_analysis/mturk_data.csv`.',
      {'record': clean(dz), 'not_analogy_reasons (mturk_data.csv)': mtk[k(dz)]['not_analogy_reasons']}, D + 'gold_set_annotators_disagreements.csv')
with open(os.path.join(OUT, 'examples.md'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(md))
print('examples written:', len([x for x in md if x.startswith('####')]))

# ---------------- extra counts ----------------
print('\n=== relation mappings ===')
rel_rx = re.compile(r'\(([^()]*)\)\s*like\s*\(([^()]*)\)')
for nm, rows in (('gold', g), ('silver', s)):
    n = Counter(); tri = 0; tot = 0; same_verb = 0
    for r in rows:
        ms = rel_rx.findall(r['relations'])
        n[len(ms)] += 1
        for a, b in ms:
            tot += 1
            pa, pb = [x.strip() for x in a.split(',')], [x.strip() for x in b.split(',')]
            if len(pa) == 3 and len(pb) == 3:
                tri += 1
                same_verb += pa[1].lower() == pb[1].lower()
    print(f'{nm}: "(…) like (…)" mappings per record {sorted(n.items())}; total {tot}; well-formed triples on both sides {tri}; identical verb on both sides {same_verb}')
    print('   records with newline-separated relations:', sum('\n' in r['relations'] for r in rows), '| single line:', sum('\n' not in r['relations'] for r in rows))

print('\n=== silver near-duplicate keys ===')
c = Counter((r['source_id'], norm(r['target_subject'])) for r in s)
print('silver (source_id, target_subject) used by >1 record:', sum(v > 1 for v in c.values()), 'covering', sum(v for v in c.values() if v > 1), 'records')
c = Counter((norm(r['source_subject']), norm(r['target_subject'])) for r in g + s)
print('gold+silver (source_subject, target_subject) topic pairs: distinct', len(c), '; pairs used by >1 record', sum(v > 1 for v in c.values()), 'covering', sum(v for v in c.values() if v > 1), 'records; max', max(c.values()))
gs = {(norm(r['source_subject']), norm(r['target_subject'])) for r in g}
print('silver records whose (source_subject, target_subject) topic pair also occurs in gold:', sum((norm(r['source_subject']), norm(r['target_subject'])) in gs for r in s))

print('\n=== MC human tie-breaking ===')
_, gt = read_csv(E + 'human_evaluation/multiple_choice/eval_mc_advanced.csv')
_, res = read_csv(E + 'human_evaluation/multiple_choice/mturk_results_mc_advanced.csv')
gtd = {r['sample_id']: r['ground_truth'] for r in gt}
v = defaultdict(list)
for r in res:
    v[r['sample_id']].append(r['answer'])
three = sum(len(set(x)) == 3 for x in v.values())
strict = sum(Counter(x).most_common(1)[0][1] >= 2 and Counter(x).most_common(1)[0][0] == gtd[kk] for kk, x in v.items())
pandas_mode = sum(sorted(c for c, n in Counter(x).items() if n == max(Counter(x).values()))[0] == gtd[kk] for kk, x in v.items())
anyc = sum(gtd[kk] in x for kk, x in v.items())
print(f'MC advanced: items {len(v)}; 3-way splits {three}; correct with >=2 agreeing votes {strict}; correct with pandas mode()[0] tie-break {pandas_mode}; individual-vote accuracy {100*sum(a == gtd[kk] for kk, x in v.items() for a in x)/sum(len(x) for x in v.values()):.1f}%')

print('\n=== policy volumes ===')
cal = json.load(open(os.path.join(OUT, 'token_calibration.json')))
tw = cal['tokens_per_word_generated']
def W(t):
    return len(t.split())
def toks(rows, cols):
    return sum(W(r[c]) for r in rows for c in cols) * tw
maj2 = [r for r in gdis if r['sum_vote_analogy'] == '2.0']
print('gold positives', len(g), '| gold 2/3-vote records', len(maj2), '| silver positives', len(s), '| silver predicted_label=2', sum(r['predicted_label'] == '2' for r in sdis), '| =1', sum(r['predicted_label'] == '1' for r in sdis))
for nm, rows in (('A gold only', g), ('B gold+silver', g + s), ('silver only', s)):
    pos = toks(rows, ('source_paragraph', 'target_paragraph'))
    dist = toks(rows, ('source_paragraph', 'distractor_target_paragraph'))
    rnd = sum(W(r['source_paragraph']) * tw + W(r['random_target_paragraph']) * cal['tokens_per_word_propara'] for r in rows)
    print(f'{nm}: positives {len(rows)}; pair examples pos-only {len(rows)}, +challenging {2*len(rows)}, +challenging+random {3*len(rows)}; '
          f'est. T5 content tokens/epoch: pos {pos:,.0f}; pos+challenging {pos+dist:,.0f}; pos+challenging+random {pos+dist+rnd:,.0f}')
    print(f'    distinct source_subject groups {len({norm(r["source_subject"]) for r in rows})}; distinct source_id {len({r["source_id"] for r in rows})}')
