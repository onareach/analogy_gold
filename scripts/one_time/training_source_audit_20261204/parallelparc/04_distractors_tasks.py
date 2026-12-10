"""Distractors, task files, human-evaluation files (sections a, e, f of the findings)."""
import json, os, re
from collections import Counter, defaultdict
from common import RAW_REPO, read_csv, norm

D = 'datasets/'
P = 'pipeline/'
E = 'evaluation/'

with open(os.path.join(RAW_REPO, D + 'propara/grids.v1.train.json'), encoding='utf-8') as f:
    pp = [json.loads(l) for l in f if l.strip()]
with open(os.path.join(RAW_REPO, D + 'propara/grids.v1.train.tsv'), encoding='utf-8') as f:
    titles = [l[l.find('\t\tPROMPT:') + len('\t\tPROMPT:') + 1:l.find('\t-')] for l in f if '\t\tPROMPT:' in l]
pp_nl = {'\n'.join(p['sentence_texts']): (p['para_id'], t) for p, t in zip(pp, titles)}
pp_norm = {norm(' '.join(p['sentence_texts'])): (p['para_id'], t) for p, t in zip(pp, titles)}
print('ProPara paragraphs with duplicate normalised text:', len(pp) - len(pp_norm))


def toks(s):
    return re.findall(r"[a-z0-9']+", s.lower())


def sents(s):
    return [x.strip() for x in re.split(r'(?<=[.!?])\s+', s.strip()) if x.strip()]


_, gfull = read_csv(D + 'gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv')
_, sfull = read_csv(D + 'silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv')
_, g0 = read_csv(D + 'gold_test_set/gold_set_analogies.csv')
_, g1 = read_csv(D + 'gold_test_set/gold_set_analogies_w_challenging_distractors.csv')
_, s0 = read_csv(D + 'silver_training_set/silver_set_analogies.csv')
_, s1 = read_csv(D + 'silver_training_set/silver_set_analogies_w_challenging_distractors.csv')

print('\n=== consistency of the three files per set ===')
for nm, a, b, c in (('gold', g0, g1, gfull), ('silver', s0, s1, sfull)):
    ka = {(r['source_paragraph'], r['target_paragraph']) for r in a}
    kb = {(r['source_paragraph'], r['target_paragraph']) for r in b}
    kc = {(r['source_paragraph'], r['target_paragraph']) for r in c}
    print(nm, 'same (source,target) pairs in all three files (exact):', ka == kb == kc, len(ka), len(kb), len(kc))
    db = {(norm(r['source_paragraph']), norm(r['target_paragraph'])): r['distractor_target_paragraph'] for r in b}
    print('   distractor identical between _w_challenging_distractors and _w_random(s):',
          sum(db[(norm(r['source_paragraph']), norm(r['target_paragraph']))] == r['distractor_target_paragraph'] for r in c), 'of', len(c))
    na = {(norm(r['source_paragraph']), norm(r['target_paragraph'])) for r in a}
    nb = {(norm(r['source_paragraph']), norm(r['target_paragraph'])) for r in b}
    nc = {(norm(r['source_paragraph']), norm(r['target_paragraph'])) for r in c}
    print('   same pairs after case/whitespace normalisation:', na == nb == nc, '| exact pairs shared analogies.csv vs _w_challenging_distractors.csv:', len(ka & kb),
          '| _w_challenging_distractors vs _w_random(s):', len(kb & kc))
    cols = [x for x in a[0] if not x.startswith('<unnamed') and x in b[0]]
    da = {(norm(r['source_paragraph']), norm(r['target_paragraph'])): r for r in a}
    diff, ndiff = Counter(), Counter()
    for r in b:
        o = da[(norm(r['source_paragraph']), norm(r['target_paragraph']))]
        for col in cols:
            if o[col] != r[col]:
                diff[col] += 1
            if norm(o[col]) != norm(r[col]):
                ndiff[col] += 1
    print('   exact column-value differences between analogies.csv and _w_challenging_distractors.csv:', dict(diff))
    print('   differences remaining after case/whitespace normalisation:', dict(ndiff))

print('\n=== challenging distractors (distractor_target_paragraph) ===')
for nm, rows in (('gold', gfull), ('silver', sfull)):
    ident = sum(norm(r['target_paragraph']) == norm(r['distractor_target_paragraph']) for r in rows)
    jac, same_sentset, same_tokbag, lr, lead_same = [], 0, 0, [], 0
    for r in rows:
        a, b = toks(r['target_paragraph']), toks(r['distractor_target_paragraph'])
        A, B = set(a), set(b)
        jac.append(len(A & B) / len(A | B))
        lr.append(len(b) / len(a))
        if sorted(a) == sorted(b):
            same_tokbag += 1
        sa, sb = sents(r['target_paragraph']), sents(r['distractor_target_paragraph'])
        if sorted(norm(x) for x in sa) == sorted(norm(x) for x in sb):
            same_sentset += 1
        if sa and sb and norm(sa[0]) == norm(sb[0]):
            lead_same += 1
    jac.sort(); lr.sort()
    n = len(rows)
    print(f'{nm}: n={n} non-empty {sum(bool(r["distractor_target_paragraph"].strip()) for r in rows)} identical to analogous target {ident}; '
          f'pure sentence permutation {same_sentset}; identical bag of words {same_tokbag}; same first sentence {lead_same}')
    print(f'   word-type Jaccard(target, distractor): min {jac[0]:.2f} p10 {jac[n//10]:.2f} median {jac[n//2]:.2f} max {jac[-1]:.2f}; '
          f'length ratio distractor/target (words): min {lr[0]:.2f} median {lr[n//2]:.2f} max {lr[-1]:.2f}')
    mark = Counter()
    for r in rows:
        d = r['distractor_target_paragraph']
        for w in ('After', 'Finally', 'Before', 'Then', 'Following', 'Afterwards', 'Subsequently', 'Once'):
            if re.search(r'\b' + w + r'\b', d):
                mark['dist:' + w] += 1
            if re.search(r'\b' + w + r'\b', r['target_paragraph']):
                mark['tgt:' + w] += 1
        if re.search(r'\[\d+\]', d):
            mark['dist:leftover [n] marker'] += 1
        if d != d.strip():
            mark['dist:leading/trailing whitespace'] += 1
    print('   discourse-marker counts (records containing word):', sorted(mark.items()))
    print('   distractor distinct texts', len({norm(r['distractor_target_paragraph']) for r in rows}),
          '| distractor text equal to any analogous target in gold+silver:',
          sum(norm(r['distractor_target_paragraph']) in {norm(x['target_paragraph']) for x in gfull + sfull} for r in rows))

print('\n=== generation trace files (pipeline/distractors_generation/*/distractors.csv) ===')
for nm, rel, full in (('gold', P + 'distractors_generation/gold_set_distractors/distractors.csv', gfull),
                      ('silver', P + 'distractors_generation/silver_set_distractors/distractors.csv', sfull)):
    _, rows = read_csv(rel)
    nsw = Counter()
    nev = Counter()
    for r in rows:
        a = [x.split(':', 1)[1].strip() for x in r['target_events_order'].splitlines() if re.match(r'\s*\[\d+\]', x)]
        b = [x.split(':', 1)[1].strip() for x in r['target_new_events_order'].splitlines() if re.match(r'\s*\[\d+\]', x)]
        nev[len(a)] += 1
        if len(a) != len(b):
            nsw['different number of events'] += 1
        elif sorted(a) != sorted(b):
            nsw['events reworded'] += 1
        else:
            moved = sum(x != y for x, y in zip(a, b))
            nsw[f'{moved} positions changed'] += 1
    fd = {(norm(r['source_paragraph']), norm(r['target_paragraph'])): r['distractor_target_paragraph'] for r in full}
    cleaned = 0
    for r in rows:
        x = re.sub(r'\[\d\]', '', r['new_paragraph']).replace('  ', ' ')
        if norm(x) == norm(fd.get((norm(r['source_paragraph']), norm(r['target_paragraph'])), '')):
            cleaned += 1
    print(nm, 'rows', len(rows), 'events per target paragraph', sorted(nev.items()))
    print('   original vs new event order:', sorted(nsw.items()))
    print('   new_paragraph with "[n]" markers removed == released distractor_target_paragraph:', cleaned, 'of', len(rows))

_, ev = read_csv(P + 'distractors_generation/evaluation/100_samples_labeled_distractors.csv')
print('\n100_samples_labeled_distractors.csv rows', len(ev))
for c in ('is_change_order_correct', 'coherent new paragraph', "can't apply distractor", 'sum_is_change_order_correct', 'sum_coherent_new_paragraph', "sum_can't_apply_distractor"):
    print('  ', c, Counter(r[c] for r in ev).most_common())
lab = [r for r in ev if r['is_change_order_correct'] != '' or r["can't apply distractor"] != '' or r['coherent new paragraph'] != '']
print('   rows with any label', len(lab))

print('\n=== random (simple) distractors ===')
for nm, rows in (('gold', gfull), ('silver', sfull)):
    hit = [pp_nl.get(r['random_target_paragraph']) for r in rows]
    hitn = [pp_norm.get(norm(r['random_target_paragraph'])) for r in rows]
    print(f'{nm}: n={len(rows)} exact match to "\\n".join(ProPara sentence_texts): {sum(h is not None for h in hit)}; normalised match: {sum(h is not None for h in hitn)}')
    same_title = sum(1 for r, h in zip(rows, hitn) if h and h[1] == r['source_subject'])
    same_id = sum(1 for r, h in zip(rows, hitn) if h and h[0] == r['source_id'])
    print('   random paragraph has the SAME ProPara title as the paired base:', same_title, '| same para_id as base source_id:', same_id)
    c = Counter(h[0] for h in hitn if h)
    print('   distinct ProPara paragraphs used as randoms:', len(c), 'max reuse', max(c.values()), 'reuse histogram', sorted(Counter(c.values()).items()))
    base_titles = Counter(r['source_subject'] for r in rows)
    rt = [h[1] for h in hitn if h]
    conflict = sum(1 for t in rt if t in base_titles)
    print('   random paragraphs whose ProPara title is the base topic (source_subject) of at least one OTHER record in the same set:', conflict, 'of', len(rt))
    print('   random paragraphs containing newline:', sum('\n' in r['random_target_paragraph'] for r in rows),
          '| analogous targets containing newline:', sum('\n' in r['target_paragraph'] for r in rows),
          '| distractors containing newline:', sum('\n' in r['distractor_target_paragraph'] for r in rows),
          '| source paragraphs containing newline:', sum('\n' in r['source_paragraph'] for r in rows))
gr = {norm(r['random_target_paragraph']) for r in gfull}
sr = {norm(r['random_target_paragraph']) for r in sfull}
print('random paragraphs shared between gold and silver:', len(gr & sr), 'gold distinct', len(gr), 'silver distinct', len(sr))

print('\n=== model-evaluation task files (gold) ===')
gk = {r['sample_id']: r for r in gfull}
_, bt = read_csv(E + 'models_evaluation/proparalogy/experiments/data_for_eval_balanced_shuffled_binary_task.csv')
print('binary: rows', len(bt), 'type', Counter(r['type'] for r in bt).most_common(), 'ground_truth', Counter(r['ground_truth'] for r in bt).most_common())
print('   type x gt', sorted(Counter((r['type'], r['ground_truth']) for r in bt).items()))
print('   distinct sample_id', len({r['sample_id'] for r in bt}), 'rows per sample_id', sorted(Counter(Counter(r['sample_id'] for r in bt).values()).items()),
      'all sample_ids in gold:', all(r['sample_id'] in gk for r in bt))
chk = Counter()
for r in bt:
    g = gk[r['sample_id']]
    if r['type'] == 'distractor':
        chk['distractor==gold distractor (norm)'] += norm(r['target_paragraph']) == norm(g['distractor_target_paragraph'])
    elif r['type'] == 'random':
        chk['random==gold random_target (norm)'] += norm(r['target_paragraph']) == norm(g['random_target_paragraph'])
        chk['random is a ProPara paragraph'] += norm(r['target_paragraph']) in pp_norm
    else:
        chk['analogy target==gold target'] += norm(r['target_paragraph']) == norm(g['target_paragraph'])
        chk['analogy type==gold analogy_type'] += r['type'] == g['analogy_type']
    chk['source==gold source'] += norm(r['source_paragraph']) == norm(g['source_paragraph'])
print('  ', dict(chk))
for nm, rel, cols in (('MC basic', E + 'models_evaluation/proparalogy/experiments/data_for_eval_random_candidates_multiple_choice_task.csv',
                       ['random1_target_paragraph', 'random2_target_paragraph', 'random3_target_paragraph', 'analogous_target_paragraph']),
                      ('MC advanced', E + 'models_evaluation/proparalogy/experiments/data_for_eval_random_distractor_multiple_choice_task.csv',
                       ['random_target_paragraph', 'random_distractor_target_paragraph', 'distractor_target_paragraph', 'analogous_target_paragraph'])):
    _, rows = read_csv(rel)
    print(nm, 'rows', len(rows), 'distinct sample_id', len({r['sample_id'] for r in rows}), 'all in gold', all(r['sample_id'] in gk for r in rows),
          'ground_truth', sorted(Counter(r['ground_truth'] for r in rows).items()), 'analogy_type', Counter(r['analogy_type'] for r in rows).most_common())
    ok = n4 = 0
    for r in rows:
        c = json.loads(r['shuffled_candidates'])
        n4 += len(c) == 4
        ok += sorted(c) == sorted(r[x] for x in cols) and c[int(r['ground_truth'][1]) - 1] == r['analogous_target_paragraph']
    print('   4 candidates:', n4, '| candidates == the four paragraph columns and ground_truth points at analogous target:', ok)
    for col in cols:
        print('   ', col, 'is ProPara paragraph:', sum(norm(r[col]) in pp_norm for r in rows), '| equals gold file column:',
              {k: sum(norm(r[col]) == norm(gk[r['sample_id']][k]) for r in rows) for k in ('target_paragraph', 'distractor_target_paragraph', 'random_target_paragraph')})

print('\n=== FlanT5-small fine-tuning files ===')
ft = E + 'models_evaluation/proparalogy_fine_tune_flanT5Small/'
with open(os.path.join(RAW_REPO, ft + 'train_samples/annotated_data.jsonl'), encoding='utf-8') as f:
    trn = [json.loads(l) for l in f if l.strip()]
with open(os.path.join(RAW_REPO, ft + 'test_sets/gold_test_-1_samples_test.jsonl'), encoding='utf-8') as f:
    tst = [json.loads(l) for l in f if l.strip()]
st = {norm(r['target_paragraph']): r for r in sfull}
sd = {norm(r['distractor_target_paragraph']): r for r in sfull}
srn = {norm(r['random_target_paragraph']) for r in sfull}
kinds = Counter()
for o in trn:
    t = norm(o['target_paragraph'])
    k = 'silver analogous target' if t in st else 'silver distractor' if t in sd else 'silver random_target column' if t in srn else 'other ProPara paragraph' if t in pp_norm else 'unmatched'
    kinds[(k, o['ground_truth'])] += 1
print('train jsonl rows', len(trn), 'ground_truth', Counter(o['ground_truth'] for o in trn).most_common(), 'value types', Counter(type(o['ground_truth']).__name__ for o in trn))
print('   (target kind, ground_truth):', sorted(kinds.items()))
print('   distinct sample_id', len({o['sample_id'] for o in trn}), 'rows per sample_id', sorted(Counter(Counter(o['sample_id'] for o in trn).values()).items()))
ss = {norm(r['source_paragraph']) for r in sfull}
print('   source paragraphs all in silver:', all(norm(o['source_paragraph']) in ss for o in trn), '| distinct sources', len({norm(o['source_paragraph']) for o in trn}))
print('test jsonl rows', len(tst), 'type', Counter(o['type'] for o in tst).most_common(), 'gt', Counter(o['ground_truth'] for o in tst).most_common())
btk = Counter((norm(r['source_paragraph']), norm(r['target_paragraph']), str(r['ground_truth'])) for r in bt)
tk = Counter((norm(o['source_paragraph']), norm(o['target_paragraph']), str(o['ground_truth'])) for o in tst)
print('   test jsonl == binary task csv (as multiset of source,target,label):', btk == tk)
_, fr = read_csv(ft + 'fine_tuning_results.csv')
acc = Counter()
for r in fr:
    acc[(r['type'], r['predictions'] == r['ground_truth'])] += 1
print('fine_tuning_results rows', len(fr), 'overall acc %.4f' % (sum(r['predictions'] == r['ground_truth'] for r in fr) / len(fr)), sorted(acc.items()))

print('\n=== human-evaluation files ===')
for rel in ('binary_task/mturk_for_eval_zero_shot.csv', 'binary_task/mturk_for_eval_supervised.csv'):
    _, rows = read_csv(E + 'human_evaluation/' + rel)
    print(rel, len(rows), 'type', Counter(r['type'] for r in rows).most_common(), 'gt', Counter(r['ground_truth'] for r in rows).most_common(),
          'sample_ids in gold', sum(r['sample_id'] in gk for r in rows), 'distinct sample_id', len({r['sample_id'] for r in rows}))
for rel in ('binary_task/mturk_results_zero_shot.csv', 'binary_task/mturk_results_supervised.csv', 'multiple_choice/mturk_results_mc_basic.csv', 'multiple_choice/mturk_results_mc_advanced.csv'):
    _, rows = read_csv(E + 'human_evaluation/' + rel)
    print(rel, len(rows), 'WorkerId values', Counter(r['WorkerId'] for r in rows).most_common(),
          'answers', Counter(r.get('prediction', r.get('answer')) for r in rows).most_common())
for rel in ('multiple_choice/eval_mc_basic.csv', 'multiple_choice/eval_mc_advanced.csv'):
    _, rows = read_csv(E + 'human_evaluation/' + rel)
    print(rel, len(rows), 'sample_ids in gold', sum(r['sample_id'] in gk for r in rows), 'ground_truth', sorted(Counter(r['ground_truth'] for r in rows).items()),
          'n candidates', Counter(len(json.loads(r['candidates_paragraphs'])) for r in rows).most_common(), 'analogy_type', Counter(r['analogy_type'] for r in rows).most_common())

print('\n=== model prediction files ===')
for rel in ('data_for_eval_balanced_shuffled_binary_task_predictions_metadata.csv', 'data_for_eval_balanced_shuffled_binary_task_few_shot_predictions_metadata.csv',
            'data_for_eval_random_candidates_multiple_choice_task_predictions_metadata.csv', 'data_for_eval_random_distractor_multiple_choice_task_predictions_metadata.csv'):
    _, rows = read_csv(E + 'models_evaluation/proparalogy/experiments_results/' + rel)
    by = defaultdict(lambda: [0, 0])
    for r in rows:
        by[r['model']][0] += 1
        by[r['model']][1] += str(r['prediction']).strip() == str(r['ground_truth']).strip()
    print(rel, len(rows))
    for m, (n, c) in by.items():
        print(f'    {m}: n={n} acc={100*c/n:.1f}%')
_, rows = read_csv(E + 'models_evaluation/proparalogy/experiments_results/flan_t5_xxl_zero_shot_vs_flan_t5_small_ft.csv')
print('flan_t5_xxl_zero_shot_vs_flan_t5_small_ft rows', len(rows), 'xxl acc %.1f%%' % (100 * sum(r['flan_t5_xxl_zero_shot_prediction'] == r['ground_truth'] for r in rows) / len(rows)),
      'small-ft acc %.1f%%' % (100 * sum(r['flan_t5_small_ft_prediction'] == r['ground_truth'] for r in rows) / len(rows)))
