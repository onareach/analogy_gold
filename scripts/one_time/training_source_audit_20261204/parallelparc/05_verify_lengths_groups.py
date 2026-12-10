"""Verification of reported numbers, length statistics (h), grouping components (d), policies (k)."""
import json, os, re, sys
from collections import Counter, defaultdict
from common import RAW_REPO, SCRATCH, read_csv, norm, pct

D, P, E = 'datasets/', 'pipeline/', 'evaluation/'


def key(r):
    return (norm(r['source_paragraph']), norm(r['target_paragraph']))


_, mt = read_csv(P + 'human_validation_and_data_analysis/mturk_data.csv')
mtk = {key(r): r for r in mt}

print('=== auto-labeller vs human votes (re-computed, per batch row, keyed on paragraph text) ===')
rows_all = []
for b in range(1, 9):
    _, rows = read_csv(P + f'human_validation_and_data_analysis/auto_labeling_predictions/predictions_batch_{b}.csv')
    rows_all += rows
byk = defaultdict(list)
for r in rows_all:
    byk[key(r)].append(r['predicted_label'])
dup = {k: v for k, v in byk.items() if len(v) > 1}
print('batch rows', len(rows_all), 'distinct pairs', len(byk), 'pairs predicted more than once', len(dup),
      'of which with conflicting predictions', sum(len(set(v)) > 1 for v in dup.values()))
f = [r for r in rows_all if r['predicted_label'] in ('0', '3')]
print('rows predicted 0 or 3:', len(f), '| distinct pairs', len({key(r) for r in f}), '| with human votes', sum(mtk[key(r)]['sum_vote_analogy'] != '' for r in f))
tp = fp = tn = fn = 0
seen = set()
for r in f:
    k = key(r)
    v = mtk[k]['sum_vote_analogy']
    if v == '':
        continue
    gt = int(v) >= 2
    pr = r['predicted_label'] == '3'
    tp += gt and pr; fp += (not gt) and pr; tn += (not gt) and (not pr); fn += gt and (not pr)
n = tp + fp + tn + fn
prec = tp / (tp + fp); rec = tp / (tp + fn)
print(f'n={n} acc={100*(tp+tn)/n:.2f}% precision(pred=3)={100*prec:.2f}% precision(pred=0)={100*tn/(tn+fn):.2f}% recall={100*rec:.2f}% F1={100*2*prec*rec/(prec+rec):.2f}%  (tp {tp} fp {fp} tn {tn} fn {fn})')
strict = sum(1 for r in f if mtk[key(r)]['sum_vote_analogy'] == '3' and r['predicted_label'] == '3')
print(f'pred=3 rows with human votes: {tp+fp}; of these all-3-annotators analogy: {strict} ({100*strict/(tp+fp):.1f}%), majority(>=2): {tp} ({100*tp/(tp+fp):.1f}%)')

print('\n=== Table 1 style: issues among annotated candidates ===')
ann = [r for r in mt if r['sum_vote_analogy'] != '']
for mx in (0, 1, 2):
    sub = [r for r in ann if int(r['sum_vote_analogy']) <= mx]
    out = []
    for lab, pat in (('Drel', 'not analogy - dissimilar relation'), ('Minfo', 'not analogy - misinformation'), ('Cyclic', 'not analogy - cyclic/non-cyclic'), ('Other', 'not analogy - other')):
        out.append(f'{lab} {100*sum(pat in r["not_analogy_reasons"].lower() for r in sub)/len(sub):.0f}%')
    print(f'votes<={mx}: size {len(sub)}', ', '.join(out))
for mn in (3, 2, 1):
    sub = [r for r in ann if int(r['sum_vote_analogy']) >= mn and r['analogy_type'].strip()]
    c = Counter(r['analogy_type'].strip().lower() for r in sub)
    print(f'votes>={mn}: n={len(sub)} close {c["close analogy"]} far {c["far analogy"]} ({100*c["far analogy"]/len(sub):.1f}% far)')

print('\n=== human evaluation (majority vote, re-computed) ===')
def clean(s):
    return ' '.join(s.split()).lower()
for tag in ('zero_shot', 'supervised'):
    _, gt = read_csv(E + f'human_evaluation/binary_task/mturk_for_eval_{tag}.csv')
    _, res = read_csv(E + f'human_evaluation/binary_task/mturk_results_{tag}.csv')
    g = {}
    for r in gt:
        g.setdefault((clean(r['source_paragraph']), clean(r['target_paragraph'])), r)
    votes = defaultdict(list)
    for r in res:
        votes[(clean(r['source_paragraph']), clean(r['target_paragraph']))].append(r['prediction'])
    unmatched = sum(k not in g for k in votes)
    ok = agree = 0
    per = defaultdict(lambda: [0, 0])
    for k, v in votes.items():
        if k not in g:
            continue
        maj = Counter(v).most_common(1)[0][0]
        c = maj == g[k]['ground_truth']
        ok += c
        agree += len(set(v)) == 1
        t = 'analogy' if 'analogy' in g[k]['type'] else g[k]['type']
        per[t][0] += 1; per[t][1] += c
    m = len(votes) - unmatched
    print(f'binary {tag}: items in eval file {len(gt)} (distinct pairs {len(g)}), judged pairs {len(votes)}, unmatched {unmatched}, votes/pair {Counter(len(v) for v in votes.values()).most_common()}; '
          f'majority accuracy {100*ok/m:.1f}% full agreement {100*agree/m:.1f}%; per type', {t: f'{100*c/n:.0f}% of {n}' for t, (n, c) in per.items()})
for tag in ('basic', 'advanced'):
    _, gt = read_csv(E + f'human_evaluation/multiple_choice/eval_mc_{tag}.csv')
    _, res = read_csv(E + f'human_evaluation/multiple_choice/mturk_results_mc_{tag}.csv')
    g = {r['sample_id']: r['ground_truth'] for r in gt}
    votes = defaultdict(list)
    for r in res:
        votes[r['sample_id']].append(r['answer'])
    ok = sum(Counter(v).most_common(1)[0][0] == g[k] for k, v in votes.items())
    agree = sum(len(set(v)) == 1 for v in votes.values())
    print(f'MC {tag}: items {len(gt)} judged {len(votes)} majority accuracy {100*ok/len(votes):.1f}% full agreement {100*agree/len(votes):.1f}%')

print('\n=== model accuracy from released prediction files ===')
for rel in ('data_for_eval_random_candidates_multiple_choice_task_predictions_metadata.csv', 'data_for_eval_random_distractor_multiple_choice_task_predictions_metadata.csv'):
    _, rows = read_csv(E + 'models_evaluation/proparalogy/experiments_results/' + rel)
    by = defaultdict(lambda: [0, 0])
    for r in rows:
        by[r['model']][0] += 1
        by[r['model']][1] += r['prediction_index'] == r['ground_truth']
    print(rel, {m: f'{100*c/n:.1f}%' for m, (n, c) in by.items()})
_, rows = read_csv(E + 'models_evaluation/proparalogy/experiments_results/data_for_eval_balanced_shuffled_binary_task_predictions_metadata.csv')
by = defaultdict(lambda: [0, 0])
for r in rows:
    t = 'analogy' if 'analogy' in r['type'] else r['type']
    by[(r['model'], t)][0] += 1
    by[(r['model'], t)][1] += r['prediction'] == r['ground_truth']
print('binary zero-shot per type:', {k: f'{100*c/n:.1f}%' for k, (n, c) in sorted(by.items())})

print('\n=== length statistics ===')
_, g = read_csv(D + 'gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv')
_, s = read_csv(D + 'silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv')
sp = None
spm = os.path.join(SCRATCH, 'tokenizer', 'spiece.model')
if os.path.exists(spm):
    try:
        import sentencepiece
        sp = sentencepiece.SentencePieceProcessor(model_file=spm)
        print('(T5 SentencePiece token counts use', spm, '; +1 for </s> is NOT added)')
    except Exception as ex:
        print('sentencepiece unavailable:', ex)


def stats(name, texts, fh):
    texts = [' '.join(t.split()) for t in texts]
    w = [len(t.split()) for t in texts]
    c = [len(t) for t in texts]
    line = [name, len(texts)]
    for v in (w, c):
        line += [min(v), round(pct(v, 50), 1), round(pct(v, 90), 1), round(pct(v, 99), 1), max(v), round(sum(v) / len(v), 1)]
    if sp:
        t = [len(sp.encode(x)) for x in texts]
        line += [min(t), round(pct(t, 50), 1), round(pct(t, 90), 1), round(pct(t, 99), 1), max(t), round(sum(t) / len(t), 1), round(sum(t) / sum(w), 3)]
    else:
        line += [''] * 7
    fh.write('\t'.join(str(x) for x in line) + '\n')
    print('  ', line)


with open(os.path.join(SCRATCH, 'out', 'length_stats.tsv'), 'w') as fh:
    hdr = ['text', 'n'] + [f'{u}_{q}' for u in ('words', 'chars') for q in ('min', 'p50', 'p90', 'p99', 'max', 'mean')] + [f't5tok_{q}' for q in ('min', 'p50', 'p90', 'p99', 'max', 'mean')] + ['t5tok_per_word']
    fh.write('\t'.join(hdr) + '\n')
    print('  ', hdr)
    for nm, rows in (('gold', g), ('silver', s)):
        stats(f'{nm} source_paragraph (base)', [r['source_paragraph'] for r in rows], fh)
        stats(f'{nm} target_paragraph (analogous)', [r['target_paragraph'] for r in rows], fh)
        stats(f'{nm} distractor_target_paragraph', [r['distractor_target_paragraph'] for r in rows], fh)
        stats(f'{nm} random_target_paragraph (ProPara)', [r['random_target_paragraph'] for r in rows], fh)
        stats(f'{nm} relations', [r['relations'] for r in rows], fh)
        stats(f'{nm} source_subject', [r['source_subject'] for r in rows], fh)
        stats(f'{nm} target_subject', [r['target_subject'] for r in rows], fh)
        stats(f'{nm} PAIR base + analogous target', [r['source_paragraph'] + ' ' + r['target_paragraph'] for r in rows], fh)
        stats(f'{nm} PAIR base + distractor', [r['source_paragraph'] + ' ' + r['distractor_target_paragraph'] for r in rows], fh)
        stats(f'{nm} PAIR base + random', [r['source_paragraph'] + ' ' + r['random_target_paragraph'] for r in rows], fh)
    stats('gold+silver PAIR base + analogous target', [r['source_paragraph'] + ' ' + r['target_paragraph'] for r in g + s], fh)
    for nm, rel, cols in (('MC basic item (base + 4 candidates)', 'data_for_eval_random_candidates_multiple_choice_task.csv', None),
                          ('MC advanced item (base + 4 candidates)', 'data_for_eval_random_distractor_multiple_choice_task.csv', None)):
        _, rows = read_csv(E + 'models_evaluation/proparalogy/experiments/' + rel)
        stats(nm, [r['source_paragraph'] + ' ' + ' '.join(json.loads(r['shuffled_candidates'])) for r in rows], fh)
    for nm in ('binary_prompt.txt', 'multiple_choice_prompt.txt'):
        with open(os.path.join(RAW_REPO, E + 'models_evaluation/proparalogy/prompts/' + nm), encoding='utf-8') as f2:
            stats('instruction ' + nm, [f2.read()], fh)

# exact T5 token counts of the authors' cached, tokenised training set
try:
    import pyarrow as pa
    p = os.path.join(RAW_REPO, E + 'models_evaluation/proparalogy_fine_tune_flanT5Small/datasets/annotated_dataset.hf/cache-531c342c3d2463b9.arrow')
    with pa.memory_map(p) as src:
        t = pa.ipc.open_stream(src).read_all()
    L = [len(x) for x in t.column('input_ids').to_pylist()]
    print('authors\' cached tokenised train set (binary prompt + base + target), input_ids length: n', len(L), 'min', min(L), 'p50', pct(L, 50), 'p90', pct(L, 90), 'p99', pct(L, 99), 'max', max(L),
          '| label lengths', Counter(len(x) for x in t.column('labels').to_pylist()).most_common())
except Exception as ex:
    print('arrow read failed', ex)

print('\n=== grouping (connected components) over gold + silver positives ===')
recs = [('gold', r) for r in g] + [('silver', r) for r in s]


def comps(keys_fn):
    parent = list(range(len(recs)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    first = {}
    for i, (_, r) in enumerate(recs):
        for k in keys_fn(r):
            if k in first:
                parent[find(i)] = find(first[k])
            else:
                first[k] = i
    groups = defaultdict(list)
    for i in range(len(recs)):
        groups[find(i)].append(i)
    return list(groups.values())


for nm, fn in (('source_id (ProPara paragraph)', lambda r: [('sid', r['source_id'])]),
               ('source_subject (ProPara title)', lambda r: [('ss', norm(r['source_subject']))]),
               ('source_subject OR target_subject', lambda r: [('ss', norm(r['source_subject'])), ('ts', norm(r['target_subject']))]),
               ('source_subject OR target_subject OR subject used on either side', lambda r: [('x', norm(r['source_subject'])), ('x', norm(r['target_subject']))])):
    cs = comps(fn)
    sz = sorted((len(c) for c in cs), reverse=True)
    mixed = sum(1 for c in cs if len({recs[i][0] for i in c}) == 2)
    print(f'{nm}: {len(cs)} groups; largest {sz[:5]}; median {sz[len(sz)//2]}; singletons {sum(x == 1 for x in sz)}; groups containing both gold and silver records {mixed}; '
          f'largest group share {100*sz[0]/len(recs):.1f}%')

# near-duplicate target topics, e.g. same title text
c = Counter(norm(r['target_subject']) for _, r in recs)
print('most frequent target_subject values:', c.most_common(8))
print('records where target_subject equals some ProPara-derived source_subject in gold+silver:', sum(norm(r['target_subject']) in {norm(x['source_subject']) for _, x in recs} for _, r in recs))
