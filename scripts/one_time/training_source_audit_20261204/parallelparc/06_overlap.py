"""Overlap of ParallelPARC / ProPara-Logy with the project's retained evaluation benchmarks (read-only)."""
import csv, json, os, re, sys
from collections import Counter, defaultdict, OrderedDict
from common import RAW, RAW_REPO, OUT, read_csv, norm

D, P, E = 'datasets/', 'pipeline/', 'evaluation/'
log = open(os.path.join(OUT, '06_overlap_details.txt'), 'w', encoding='utf-8')


def out(*a):
    s = ' '.join(str(x) for x in a)
    print(s)
    log.write(s + '\n')


# ---------------- ParallelPARC material ----------------
_, g = read_csv(D + 'gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv')
_, s = read_csv(D + 'silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv')
_, cand = read_csv(P + 'human_validation_and_data_analysis/mturk_data.csv')
gk = {(norm(r['source_paragraph']), norm(r['target_paragraph'])) for r in g}
sk = {(norm(r['source_paragraph']), norm(r['target_paragraph'])) for r in s}
for r in cand:
    k = (norm(r['source_paragraph']), norm(r['target_paragraph']))
    r['_set'] = 'gold' if k in gk else 'silver' if k in sk else 'other-candidate'
with open(os.path.join(RAW_REPO, D + 'propara/grids.v1.train.json'), encoding='utf-8') as f:
    pp = [json.loads(l) for l in f if l.strip()]

paras = {}  # normalised paragraph -> description


def addp(t, d):
    paras.setdefault(norm(t), d)


for nm, rows in (('gold', g), ('silver', s)):
    for r in rows:
        addp(r['source_paragraph'], f'{nm} source_paragraph {r["sample_id"]}')
        addp(r['target_paragraph'], f'{nm} target_paragraph {r["sample_id"]}')
        addp(r['distractor_target_paragraph'], f'{nm} distractor {r["sample_id"]}')
        addp(r['random_target_paragraph'], f'{nm} random {r["sample_id"]}')
for r in cand:
    addp(r['source_paragraph'], f'candidate source_paragraph {r["sample_id"]}')
    addp(r['target_paragraph'], f'candidate target_paragraph {r["sample_id"]}')
for p in pp:
    addp(' '.join(p['sentence_texts']), f'ProPara para {p["para_id"]}')
    for st in p['sentence_texts']:
        pass
_, adv = read_csv(E + 'models_evaluation/proparalogy/experiments/data_for_eval_random_distractor_multiple_choice_task.csv')
for r in adv:
    addp(r['random_distractor_target_paragraph'], f'MC-advanced random_distractor {r["sample_id"]}')
out('distinct normalised ParallelPARC/ProPara paragraph texts checked:', len(paras))


def sent_set(t):
    return {norm(x) for x in re.split(r'(?<=[.!?])\s+|\n', t) if len(x.split()) >= 6}


pp_sents = defaultdict(set)
for k, d in paras.items():
    for x in sent_set(k):
        pp_sents[x].add(d)

# ---------------- (2) ARN and AnaloBench paragraph identity ----------------
out('\n=== (2) identical paragraph texts: ARN, AnaloBench (+ StoryAnalogy as an extra) ===')
bench_texts = []
with open(os.path.join(RAW, 'arn_zenodo_11044026/arn.csv'), newline='', encoding='utf-8') as f:
    arn = list(csv.DictReader(f))
for r in arn:
    for c in ('query_narrative', 'first_choice', 'second_choice'):
        bench_texts.append(('ARN', f'id {r["id"]} {c}', r[c]))
    bench_texts.append(('ARN', f'id {r["id"]} proverb', r['proverb']))
for fn in ('AnaloBench-T1-Full-S1.csv', 'AnaloBench-T1-Subset-S1.csv'):
    with open(os.path.join(RAW, 'analobench', fn), newline='', encoding='utf-8') as f:
        ab = list(csv.DictReader(f))
    for r in ab:
        bench_texts.append(('AnaloBench', f'{fn} Index {r["Index"]} Sentence', r['Sentence']))
        bench_texts.append(('AnaloBench', f'{fn} Index {r["Index"]} Options(whole)', r['Options']))
        for i, o in enumerate(re.split(r'(?:^|\n)\s*[A-Z]\.\s', r['Options'])):
            if o.strip():
                bench_texts.append(('AnaloBench', f'{fn} Index {r["Index"]} option#{i}', o))
sa_path = os.path.join(RAW, 'story_analogy/github_loginaway_StoryAnalogy/src/data/StoryAnalogy.csv')
if os.path.exists(sa_path):
    with open(sa_path, newline='', encoding='utf-8') as f:
        for i, r in enumerate(csv.DictReader(f)):
            bench_texts.append(('StoryAnalogy(extra)', f'row {i} s1', r['s1']))
            bench_texts.append(('StoryAnalogy(extra)', f'row {i} s2', r['s2']))
cnt = Counter(b for b, _, _ in bench_texts)
out('benchmark text units checked:', dict(cnt))
exact = defaultdict(list)
contain = defaultdict(list)
sent = defaultdict(list)
all_norm = list(paras.items())
for b, where, t in bench_texts:
    n = norm(t)
    if not n:
        continue
    if n in paras:
        exact[b].append((where, paras[n]))
    for x in sent_set(t):
        if x in pp_sents:
            sent[b].append((where, x, sorted(pp_sents[x])[:2]))
# containment: a ParallelPARC paragraph inside a benchmark text (only long benchmark texts need checking)
long_units = [(b, w, norm(t)) for b, w, t in bench_texts if len(t) >= 150]
big = {}
for b, w, n in long_units:
    big.setdefault(b, []).append(n)
for b, lst in big.items():
    blob = '\n'.join(lst)
    hits = [d for k, d in all_norm if len(k) >= 80 and k in blob]
    contain[b] = hits
for b in cnt:
    out(f'{b}: exact (case/whitespace-normalised) identical texts: {len(exact[b])}; ParallelPARC paragraphs contained verbatim inside a benchmark text: {len(contain.get(b, []))}; '
        f'shared normalised sentences (>=6 words): {len(sent[b])}')
    for x in exact[b][:5] + sent[b][:5]:
        out('    ', x)

# ---------------- (1) SCAN system mappings ----------------
out('\n=== (1) SCAN system mappings vs ParallelPARC base/target topics ===')
with open(os.path.join(RAW, 'scan_analogies/data/SCAN_dataset.csv'), newline='', encoding='utf-8') as f:
    scan = list(csv.DictReader(f))
maps = OrderedDict()
for r in scan:
    maps.setdefault((r['target'].strip(), r['source'].strip(), r['analogy_type']), []).append((r['targ_word'].strip(), r['src_word'].strip()))
out('SCAN rows', len(scan), 'system mappings', len(maps), dict(Counter(k[2] for k in maps)))
# extra classic pairs named in the task statement (not SCAN rows, checked for completeness)
extra = [('heart', 'pump', 'named-in-task'), ('electric circuit', 'water flow', 'named-in-task'), ('electrical circuit', 'water pump', 'named-in-task'),
         ('eye', 'camera', 'named-in-task'), ('cell', 'factory', 'named-in-task'), ('brain', 'computer', 'named-in-task')]
SYN = {'solar system': ['solar system', 'planets orbit', 'planetary system'], 'atom': ['atom', 'atomic'], 'sounds': ['sound'], 'waves': ['wave'],
       'mind': ['mind', 'brain'], 'gas molecules': ['gas molecule', 'gas particles', 'gas'], 'billiard balls': ['billiard', 'pool ball'],
       'electric circuit': ['electric circuit', 'electrical circuit', 'circuit'], 'electrical circuit': ['electrical circuit', 'electric circuit', 'circuit'],
       'water flow': ['water flow', 'flow of water', 'water flows', 'plumbing', 'water pump', 'pipes'], 'heat transfer': ['heat transfer', 'heat flow', 'conduction', 'transfer of heat'],
       'bacterial mutation': ['bacterial mutation', 'bacteria mutate', 'mutation'], 'natural selection': ['natural selection', 'evolution'],
       'artificial selection': ['artificial selection', 'selective breeding', 'breeding'], 'projectile': ['projectile', 'cannonball', 'thrown ball'],
       'planet': ['planet', 'orbit'], 'computer': ['computer'], 'respiration': ['respiration', 'breathing', 'breathe'], 'combustion': ['combustion', 'burning', 'burn'],
       'code': ['computer code', 'software', 'malware', 'computer virus'], 'virus': ['virus']}


def rx(term):
    alts = SYN.get(term, [term])
    return re.compile('|'.join(r'\b' + re.escape(a) + r'(?:s|es)?\b' for a in alts), re.I)


def check(a, b, kind):
    ra, rb = rx(a), rx(b)
    strict, loose = [], []
    for r in cand:
        ss, ts = r['source_subject'], r['target_subject']
        sf, tf = ss + ' ' + r['source_paragraph'], ts + ' ' + r['target_paragraph']
        if (ra.search(ss) and rb.search(ts)) or (rb.search(ss) and ra.search(ts)):
            strict.append(r)
        elif (ra.search(sf) and rb.search(tf)) or (rb.search(sf) and ra.search(tf)):
            loose.append(r)
    return strict, loose


tot_strict = Counter()
tot_loose = Counter()
rows_tsv = []
for (a, b, kind) in list(maps.keys()) + extra:
    strict, loose = check(a, b, kind)
    cs, cl = Counter(r['_set'] for r in strict), Counter(r['_set'] for r in loose)
    if kind != 'named-in-task':
        tot_strict.update(cs); tot_loose.update(cl)
    rows_tsv.append([a, b, kind, cs['gold'], cs['silver'], cs['other-candidate'], cl['gold'], cl['silver'], cl['other-candidate']])
    if strict or (loose and kind in ('science', 'named-in-task')):
        out(f'\nSCAN mapping target="{a}" source="{b}" [{kind}]: TITLE-level hits {dict(cs)}; paragraph-level-only hits {dict(cl)}')
        for r in strict:
            out(f'    TITLE  [{r["_set"]}] sample_id={r["sample_id"]!r} source_id={r["source_id"]} | base: {r["source_subject"]} | target: {r["target_subject"]} | votes={r["sum_vote_analogy"] or "n/a"}')
        for r in [x for x in loose if x['_set'] != 'other-candidate'][:12]:
            out(f'    PARA   [{r["_set"]}] sample_id={r["sample_id"]!r} | base: {r["source_subject"]} | target: {r["target_subject"]}')
with open(os.path.join(OUT, 'scan_mapping_hits.tsv'), 'w') as f:
    f.write('scan_target\tscan_source\ttype\ttitle_hits_gold\ttitle_hits_silver\ttitle_hits_other_candidates\tpara_only_hits_gold\tpara_only_hits_silver\tpara_only_hits_other_candidates\n')
    for r in rows_tsv:
        f.write('\t'.join(str(x) for x in r) + '\n')
out('\nTOTAL over the 65 SCAN mappings: title-level', dict(tot_strict), '| paragraph-level-only', dict(tot_loose))
n_sci = [r for r in rows_tsv if r[2] == 'science']
out('science mappings: title hits gold/silver/other =', sum(r[3] for r in n_sci), sum(r[4] for r in n_sci), sum(r[5] for r in n_sci),
    '| paragraph-only hits gold/silver/other =', sum(r[6] for r in n_sci), sum(r[7] for r in n_sci), sum(r[8] for r in n_sci))

# word-level: SCAN (src_word -> targ_word) pairs inside ParallelPARC relation mappings
rel_rx = re.compile(r'\(([^()]*)\)\s*like\s*\(([^()]*)\)')


def quads(r):
    """Yield (base_e1, base_verb, base_e2, tgt_e1, tgt_verb, tgt_e2) from the relations field."""
    for m in rel_rx.finditer(r['relations']):
        a = [x.strip().lower() for x in m.group(1).split(',')]
        b = [x.strip().lower() for x in m.group(2).split(',')]
        if len(a) == 3 and len(b) == 3:
            yield a + b


def ent_pairs(r):
    ps = set()
    for q in quads(r):
        ps.add(frozenset((q[0], q[3]))); ps.add(frozenset((q[2], q[5]))); ps.add(frozenset((q[1], q[4])))
    return ps


scan_pairs = defaultdict(set)
for (a, b, kind), ws in maps.items():
    for tw, sw in ws:
        if tw.lower() != sw.lower():
            scan_pairs[(a, b)].add(frozenset((tw.lower(), sw.lower())))
hits = []
for r in cand:
    ep = ent_pairs(r)
    for k, sp in scan_pairs.items():
        c = ep & sp
        if c:
            hits.append((len(c), k, r, c))
out('\nword-level: ParallelPARC candidates whose relation mapping contains >=1 SCAN (source word <-> target word) correspondence (non-identical words):', len(hits),
    '| with >=2 correspondences of the same SCAN mapping:', sum(h[0] >= 2 for h in hits), '| by set', dict(Counter(h[2]['_set'] for h in hits)))
for n, k, r, c in sorted(hits, key=lambda h: -h[0])[:15]:
    out(f'    [{r["_set"]}] SCAN {k}: {[tuple(sorted(x)) for x in c]} | base: {r["source_subject"]} | target: {r["target_subject"]}')

# ---------------- (3) word-pair benchmarks ----------------
out('\n=== (3) word-pair benchmarks vs ParallelPARC relation quadruples (A, B) like (C, D) ===')
pq = defaultdict(list)    # (A,B,C,D) -> records
ppair = defaultdict(list)  # (A,B) ordered pair within one side -> records
for r in cand:
    for q in quads(r):
        pq[(q[0], q[2], q[3], q[5])].append(r)
        ppair[(q[0], q[2])].append(r)
        ppair[(q[3], q[5])].append(r)
out('ParallelPARC entity quadruples (distinct):', len(pq), '| distinct within-side entity pairs:', len(ppair))


def bench_questions():
    base = os.path.join(RAW, 'relbert_analogy_questions/dataset')
    for ds in ('sat', 'u2', 'u4', 'google', 'bats', 'scan'):
        for sp in ('test', 'valid'):
            p = os.path.join(base, ds, sp + '.jsonl')
            with open(p, encoding='utf-8') as f:
                for i, l in enumerate(f):
                    if l.strip():
                        o = json.loads(l)
                        yield f'relbert/{ds}', f'{sp}#{i}', o['stem'], o['choice'][o['answer']], o['choice']
    for sp in ('train', 'validation', 'test'):
        p = os.path.join(RAW, 'ekar_english', sp + '.json')
        with open(p, encoding='utf-8') as f:
            txt = f.read().strip()
        try:
            objs = json.loads(txt)
            if isinstance(objs, dict):
                objs = [objs]
        except Exception:
            objs = [json.loads(l) for l in txt.splitlines() if l.strip()]
        for o in objs:
            stem = [x.strip() for x in o['question'].split(':')]
            ch = [[x.strip() for x in c.split(':')] for c in o['choices']['text']]
            ans = ch[o['choices']['label'].index(o['answerKey'])] if o.get('answerKey') in o['choices']['label'] else None
            yield 'ekar_english', f'{sp}:{o["id"]}', stem, ans, ch


res = defaultdict(lambda: Counter())
ex = defaultdict(list)
nq = Counter()
for ds, where, stem, ans, choices in bench_questions():
    nq[ds] += 1
    st = tuple(x.lower() for x in stem)
    if ans is not None and len(st) == 2 and len(ans) == 2:
        an = tuple(x.lower() for x in ans)
        for q in ((st[0], st[1], an[0], an[1]), (an[0], an[1], st[0], st[1]), (st[1], st[0], an[1], an[0]), (an[1], an[0], st[1], st[0])):
            if q in pq:
                res[ds]['full analogy (stem + correct answer) == ParallelPARC quadruple'] += 1
                ex[ds].append((where, stem, ans, pq[q][0]['_set'], pq[q][0]['sample_id']))
                break
    if len(st) == 2 and (st in ppair or st[::-1] in ppair):
        res[ds]['stem word pair occurs as an entity pair on one side of a ParallelPARC relation'] += 1
        if len(ex[ds]) < 4:
            rr = (ppair.get(st) or ppair.get(st[::-1]))[0]
            ex[ds].append((where, 'stem-pair only', stem, rr['_set'], rr['sample_id']))
for ds in nq:
    out(f'{ds}: questions {nq[ds]}', dict(res[ds]))
    for e in ex[ds][:4]:
        out('     ', e)

# ---------------- extra: SCAN word list inside relations, and task-statement example ----------------
out('\n=== (3b) other notable ===')
for term_a, term_b in (('circuit', 'pump'), ('heart', 'pump'), ('solar system', 'atom'), ('eye', 'camera')):
    ra, rb = re.compile(r'\b' + term_a, re.I), re.compile(r'\b' + term_b, re.I)
    h = [r for r in cand if (ra.search(r['source_subject']) and rb.search(r['target_subject'])) or (rb.search(r['source_subject']) and ra.search(r['target_subject']))]
    out(f'titles pairing "{term_a}" with "{term_b}":', len(h), dict(Counter(r['_set'] for r in h)))
    for r in h[:6]:
        out(f'     [{r["_set"]}] base: {r["source_subject"]} | target: {r["target_subject"]} | votes={r["sum_vote_analogy"] or "n/a"}')
log.close()
