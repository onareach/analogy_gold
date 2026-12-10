"""Do the released GPT-4 prediction batches contain the predictions behind the silver set?"""
from collections import defaultdict, Counter
from common import read_csv, norm
P = 'pipeline/human_validation_and_data_analysis/auto_labeling_predictions/'
byk = defaultdict(list)
for b in range(1, 9):
    _, rows = read_csv(P + f'predictions_batch_{b}.csv')
    for r in rows:
        byk[(norm(r['source_paragraph']), norm(r['target_paragraph']))].append((b, r['predicted_label']))
for nm, rel in (('silver_analogies', 'datasets/silver_training_set/silver_set_analogies.csv'),
                ('silver_disagreements', 'datasets/silver_set_annotators_disagreements.csv'),
                ('silver_further_inspection', 'datasets/silver_set_candidates_for_further_inspection.csv'),
                ('gold_analogies', 'datasets/gold_test_set/gold_set_analogies.csv')):
    _, rows = read_csv(rel)
    hit = [(r, byk[(norm(r['source_paragraph']), norm(r['target_paragraph']))]) for r in rows if (norm(r['source_paragraph']), norm(r['target_paragraph'])) in byk]
    print(nm, 'records', len(rows), 'present in batches 1-8:', len(hit), 'prediction sets:', Counter(tuple(sorted({p for _, p in h})) for _, h in hit).most_common())
    if nm == 'silver_disagreements':
        print('   own predicted_label vs batch label agree:', sum(r['predicted_label'] in {p for _, p in h} for r, h in hit), 'of', len(hit))
_, sh = read_csv('pipeline/auto_labeling/auto_label_data/shuffled_data_for_prediction_2905.csv')
shk = {(norm(r['source_paragraph']), norm(r['target_paragraph'])) for r in sh}
print('shuffled_data_for_prediction rows', len(sh), '| batch pairs inside it:', sum(k in shk for k in byk), 'of', len(byk))
for nm, rel in (('silver_analogies', 'datasets/silver_training_set/silver_set_analogies.csv'), ('gold_analogies', 'datasets/gold_test_set/gold_set_analogies.csv')):
    _, rows = read_csv(rel)
    print(nm, 'in shuffled_data_for_prediction:', sum((norm(r['source_paragraph']), norm(r['target_paragraph'])) in shk for r in rows), 'of', len(rows))
