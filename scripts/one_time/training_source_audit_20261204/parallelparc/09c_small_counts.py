"""A few small counts quoted in findings.md."""
from collections import Counter
from common import read_csv, norm
_, ev = read_csv('pipeline/distractors_generation/evaluation/100_samples_labeled_distractors.csv')
lab = [r for r in ev if r['is_change_order_correct'] != '']
print('labelled distractor rows', len(lab), Counter((r['is_change_order_correct'], r['coherent new paragraph'], r["can't apply distractor"]) for r in lab).most_common())
_, g = read_csv('datasets/gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv')
gk = {(norm(r['source_paragraph']), norm(r['target_paragraph'])): r for r in g}
ing = [r for r in lab if (norm(r['source_paragraph']), norm(r['target_paragraph'])) in gk]
print('labelled rows that are gold records:', len(ing))
same = sum(norm(__import__('re').sub(r'\[\d\]', '', r['new paragraph'])) == norm(gk[(norm(r['source_paragraph']), norm(r['target_paragraph']))]['distractor_target_paragraph']) for r in ing)
print('   whose evaluated distractor text == released gold distractor:', same)
good = [r for r in ing if r['is_change_order_correct'] == '1' and r['coherent new paragraph'] == '1' and r["can't apply distractor"] == '']
print('   labelled fully good (order correct, coherent, applicable):', len(good))
_, tr = read_csv('pipeline/auto_labeling/auto_label_data/auto_label_train.csv')
print('auto_label_train rows with a human label:', sum(r['isAnalogy(0-3)'] != '' for r in tr))
_, mt = read_csv('pipeline/human_validation_and_data_analysis/mturk_data.csv')
ann = [r for r in mt if r['sum_vote_analogy'] != '']
print('annotated', len(ann), 'perfect agreement', sum(r['sum_vote_analogy'] in ('0', '3') for r in ann), 'majority analogies (>=2)', sum(r['sum_vote_analogy'] in ('2', '3') for r in ann),
      '(%.1f%%)' % (100 * sum(r['sum_vote_analogy'] in ('2', '3') for r in ann) / len(ann)), 'strict', '%.1f%%' % (100 * sum(r['sum_vote_analogy'] == '3' for r in ann) / len(ann)))
_, zs = read_csv('evaluation/human_evaluation/binary_task/mturk_for_eval_zero_shot.csv')
print('zero-shot human file rows', len(zs), 'distinct (source,target)', len({(norm(r['source_paragraph']), norm(r['target_paragraph'])) for r in zs}))
_, s = read_csv('datasets/silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv')
print('gold same-domain x type', Counter((r['analogy_type'], r['source_domain'] == r['target_domain']) for r in g).most_common())
print('gold far by target_domain', Counter(r['target_domain'] for r in g if r['analogy_type'] == 'far analogy').most_common())
print('gold close by target_domain', Counter(r['target_domain'] for r in g if r['analogy_type'] == 'close analogy').most_common())
_, gdis = read_csv('datasets/gold_set_annotators_disagreements.csv')
print('gold disagreements: votes x type', sorted(Counter((r['sum_vote_analogy'], r['analogy_type'].strip().lower()) for r in gdis).items()))
