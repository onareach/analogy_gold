"""Follow-up to 06: full records for the SCAN coincidences, StoryAnalogy sentence-overlap breakdown."""
import csv, json, os, re
from collections import Counter, defaultdict
from common import RAW, RAW_REPO, read_csv, norm

_, g = read_csv('datasets/gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv')
_, s = read_csv('datasets/silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv')
print('=== records behind the SCAN coincidences ===')
for nm, rows in (('gold', g), ('silver', s)):
    for r in rows:
        a, b = r['source_subject'].lower(), r['target_subject'].lower()
        if ('respiration' in a and 'combustion' in b) or ('virus' in a and 'computer virus' in b) or ('auditory' in a and 'visual' in b):
            print(f'[{nm}] sample_id={r["sample_id"]!r} source_id={r["source_id"]} {r["source_domain"]} -> {r["target_domain"]} ({r["target_field"]}) type={r.get("analogy_type", "n/a")}')
            print('   base  :', r['source_subject'], '|', ' '.join(r['source_paragraph'].split()))
            print('   target:', r['target_subject'], '|', ' '.join(r['target_paragraph'].split()))
            print('   relations:', ' '.join(r['relations'].split()))

print('\n=== StoryAnalogy sentence overlap breakdown ===')
with open(os.path.join(RAW_REPO, 'datasets/propara/grids.v1.train.json'), encoding='utf-8') as f:
    pp = [json.loads(l) for l in f if l.strip()]
pp_sent = {norm(x) for p in pp for x in p['sentence_texts']}
gen_sent = set()
for rows in (g, s):
    for r in rows:
        for c in ('source_paragraph', 'target_paragraph', 'distractor_target_paragraph'):
            for x in re.split(r'(?<=[.!?])\s+|\n', r[c]):
                if len(x.split()) >= 4:
                    gen_sent.add(norm(x))
_, cand = read_csv('pipeline/human_validation_and_data_analysis/mturk_data.csv')
for r in cand:
    for c in ('source_paragraph', 'target_paragraph'):
        for x in re.split(r'(?<=[.!?])\s+|\n', r[c]):
            if len(x.split()) >= 4:
                gen_sent.add(norm(x))
p = os.path.join(RAW, 'story_analogy/github_loginaway_StoryAnalogy/src/data/StoryAnalogy.csv')
with open(p, newline='', encoding='utf-8') as f:
    sa = list(csv.DictReader(f))
dom = Counter(r['domain'] for r in sa)
hit_pp = Counter(); hit_gen = Counter(); rows_pp = 0
sa_sents = set()
for r in sa:
    any_pp = False
    for c in ('s1', 's2'):
        for x in re.split(r'(?<=[.!?])\s+', r[c]):
            n = norm(x)
            sa_sents.add(n)
            if n in pp_sent:
                hit_pp[r['domain']] += 1; any_pp = True
            if n in gen_sent and len(n.split()) >= 4:
                hit_gen[r['domain']] += 1
    rows_pp += any_pp
print('StoryAnalogy rows', len(sa), 'domain column', dict(dom))
print('StoryAnalogy sentences identical to a ProPara (train) sentence, by domain:', dict(hit_pp), '| rows with >=1 such sentence:', rows_pp)
print('StoryAnalogy sentences identical to a GPT-generated ProPara-Logy sentence (>=4 words):', dict(hit_gen))
print('ProPara train sentences (distinct, normalised):', len(pp_sent), '| of these present in StoryAnalogy:', len(pp_sent & sa_sents))
rand = {norm(r['random_target_paragraph']) for r in g + s}
n_aff = 0
for t in rand:
    pass
aff = 0
for r in g + s:
    ss = [norm(x) for x in r['random_target_paragraph'].split('\n')]
    aff += any(x in sa_sents for x in ss)
print('gold+silver records whose random_target_paragraph contains >=1 sentence that is also in StoryAnalogy:', aff, 'of', len(g + s))
