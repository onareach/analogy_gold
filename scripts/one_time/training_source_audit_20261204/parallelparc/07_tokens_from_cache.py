"""Exact T5 (FLAN-T5 SentencePiece) token counts recovered from the authors' cached tokenised training set.

The repo ships datasets/annotated_dataset.hf/cache-*.arrow = annotated_data.jsonl tokenised with the
google/flan-t5-small tokenizer (same vocabulary as flan-t5-large) for input
   binary_prompt.format(source_paragraph, target_paragraph)
The instruction prefix and the "Second Paragraph:" marker are constant, so
   tokens(source)+tokens(target) = len(input_ids) - len(common prefix) - len(marker) - 1 (</s>)
No tokenizer download is needed.
"""
import json, os
from collections import Counter
import pyarrow as pa
from common import RAW_REPO, pct

base = os.path.join(RAW_REPO, 'evaluation/models_evaluation/proparalogy_fine_tune_flanT5Small/datasets/annotated_dataset.hf')
tabs = {}
for fn in sorted(os.listdir(base)):
    if fn.endswith('.arrow'):
        with pa.memory_map(os.path.join(base, fn)) as src:
            tabs[fn] = pa.ipc.open_stream(src).read_all()
        print(fn, tabs[fn].num_rows, tabs[fn].column_names)
c1, c2 = [tabs[k] for k in tabs if k.startswith('cache-')]
print('two cache files identical in content:', c1.equals(c2))
t = c1
ids = t.column('input_ids').to_pylist()
src = t.column('source_paragraph').to_pylist()
tgt = t.column('target_paragraph').to_pylist()
gt = t.column('ground_truth').to_pylist()
print('all sequences end with </s> (id 1):', all(x[-1] == 1 for x in ids), '| max length', max(len(x) for x in ids), '(truncation limit in flan_t5_ft.py is 1024)')
# common prefix
P = 0
while all(len(x) > P and x[P] == ids[0][P] for x in ids):
    P += 1
print('common prefix tokens (instruction + "First Paragraph:"):', P)
tri = ids[0][P - 3:P]  # expected to be the pieces of "Paragraph:" at the end of the prefix
pos = []
for x in ids:
    hits = [i for i in range(P, len(x) - 2) if x[i:i + 3] == tri]
    pos.append(hits)
print('occurrences of the marker trigram after the prefix per row:', Counter(len(h) for h in pos).most_common())
marker = 4  # "Second" + the trigram
tok_src, tok_tgt, words_src, words_tgt = [], [], [], []
for x, h, s, g in zip(ids, pos, src, tgt):
    i = h[0]
    tok_src.append(i - 1 - P)
    tok_tgt.append(len(x) - 1 - (i + 3))
    words_src.append(len(s.split()))
    words_tgt.append(len(g.split()))
print('the token before the marker trigram is constant ("Second"):', len({x[h[0] - 1] for x, h in zip(ids, pos)}) == 1)


def show(name, v):
    print(f'{name}: n={len(v)} min {min(v)} p50 {pct(v, 50):.0f} p90 {pct(v, 90):.0f} p99 {pct(v, 99):.0f} max {max(v)} mean {sum(v)/len(v):.1f}')


pos_i = [i for i, g in enumerate(gt) if str(g) == '1']
neg_i = [i for i, g in enumerate(gt) if str(g) == '0']
print('rows', len(ids), 'positives', len(pos_i), 'negatives', len(neg_i))
show('T5 tokens, base paragraph (GPT-3.5, silver)', [tok_src[i] for i in pos_i])
show('T5 tokens, analogous target paragraph (GPT-3.5, silver)', [tok_tgt[i] for i in pos_i])
show('T5 tokens, random ProPara target paragraph (negatives)', [tok_tgt[i] for i in neg_i])
show('T5 tokens, base + analogous target (positive pairs)', [tok_src[i] + tok_tgt[i] for i in pos_i])
show('T5 tokens, base + random target (negative pairs)', [tok_src[i] + tok_tgt[i] for i in neg_i])
show('T5 tokens, full model input incl. 233-word instruction (all 806)', [len(x) for x in ids])
r_gen = sum(tok_src[i] + tok_tgt[i] for i in pos_i) / sum(words_src[i] + words_tgt[i] for i in pos_i)
r_pp = sum(tok_tgt[i] for i in neg_i) / sum(words_tgt[i] for i in neg_i)
print(f'tokens per whitespace word: GPT-generated paragraphs {r_gen:.3f}; ProPara paragraphs {r_pp:.3f}')
print('instruction overhead (prefix + marker + </s>):', P + marker + 1, 'tokens')
json.dump({'tokens_per_word_generated': r_gen, 'tokens_per_word_propara': r_pp, 'instruction_tokens': P + marker + 1},
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'token_calibration.json'), 'w'))
