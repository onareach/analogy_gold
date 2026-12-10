-- HISTORICAL. The SQL with which the proposal of 2026-12-03 was tried in a
-- temporary database outside the project. It was never run on the working
-- or test database and must not be. The tables are now filled by
-- "analogy-gold normalize" (../normalizing.md, section 10), and several of
-- the columns this file writes to are no longer as it expects. See README.md
-- in this folder.
--
-- analogy_gold: filling of the PROPOSED tables, as used for the trial
--
-- A proposal for examination, 2026-12-03. It has not been run against either
-- database. It was run once, in a copy of the working database held in a
-- temporary PostgreSQL server outside the project, to check the proposed
-- tables and views and to produce the worked examples in
-- proposed_source_information_refinement.md. The copy was then deleted.
--
-- It states, in SQL, the rules by which the tables would be filled. If the
-- proposal is approved, the filling belongs in the normalization procedure
-- (analogy-gold normalize) and its checking in verify-normalization, not in
-- a script like this one.
--
-- It reads the imported records and the analogy tables. It changes nothing
-- in them.


-- ---------------------------------------------------------------------
-- 1. The classification schemes: one for each field of each dataset that
--    classifies its questions. The names and descriptions are ours.
-- ---------------------------------------------------------------------
INSERT INTO tbl_classification_scheme (scheme_name, import_dataset_id, source_field_name, description)
SELECT v.scheme_name, d.import_dataset_id, v.source_field_name, v.description
FROM (VALUES
    ('SAT', 'SAT question note', 'prefix',
     'A note on where the question was taken from, in some records with an editorial remark. Free text, 185 different values. The abbreviations ML, KS and PDT are not explained in the retained material. Provisional: kept as supplied until it is understood.'),
    ('U2', 'U2 grade', 'prefix',
     'grade4 to grade12. The source''s README counts 9 relation groups for U2 and does not describe them. Read as a school grade from the wording.'),
    ('U4', 'U4 level', 'prefix',
     'low-intermediate to high-advanced. The source''s README counts 5 relation groups for U4 and does not describe them. Read as a level of difficulty from the wording.'),
    ('Google', 'Google relation category', 'prefix',
     'One of 14 categories of relation, such as capital-world and gram3-comparative. Not described in the source''s README, which counts 2 relation groups for Google.'),
    ('BATS', 'BATS relation file', 'prefix',
     'The path of the BATS file the question was built from. It names one of 4 categories and one of 40 relations. Not described in the source''s README, which counts 3 relation groups for BATS.'),
    ('SCAN', 'SCAN question analogy type', 'prefix',
     'science or metaphor, as relbert/analogy_questions labels each question. It is a label of the question. The type a SCAN mapping carries is a different thing, kept in tbl_system_analogy.source_analogy_type under the mapping''s own origin.'),
    ('ARN', 'ARN analogy level', 'analogy_level',
     'far or near. In the ARN paper (Sourati et al., arXiv:2310.00996) a far analogy shares a system of relations with the query narrative without surface similarity, and a near analogy shares both. The retained file does not define the values.'),
    ('ARN', 'ARN distractor similarity', 'distractor_similarity',
     'high or low. The ARN paper speaks of near and far distractors, by the number of surface similarities to the query narrative. The retained file does not define the values, and reading high as near is ours.')
) AS v(dataset_name, scheme_name, source_field_name, description)
JOIN tbl_import_dataset d ON d.name = v.dataset_name;


-- ---------------------------------------------------------------------
-- 2. The labels the sources supply with their questions.
--    For each question and each scheme of its dataset: the value of the
--    scheme's field in the question's own imported record, exactly as it
--    stands, under the origin of that record.
-- ---------------------------------------------------------------------
INSERT INTO tbl_question_classification (analogy_question_id, classification_scheme_id, provenance_id, label)
SELECT q.analogy_question_id,
       s.classification_scheme_id,
       q.provenance_id,
       r.content ->> s.source_field_name
FROM tbl_analogy_question q
JOIN tbl_provenance p            ON p.provenance_id = q.provenance_id
JOIN tbl_import_record r         ON r.import_record_id = p.import_record_id
JOIN tbl_import_file f           ON f.import_file_id = r.import_file_id
JOIN tbl_classification_scheme s ON s.import_dataset_id = f.import_dataset_id
WHERE jsonb_typeof(r.content -> s.source_field_name) = 'string'
  AND r.content ->> s.source_field_name <> '';


-- ---------------------------------------------------------------------
-- 3. E-KAR's relation annotations.
--
--    The field 'relation' is a list with one entry for the question and one
--    for each choice, in order. Each entry is a list of annotations. Each
--    annotation is a list of texts: one or more terms, then a code.
--    An entry with no annotations, and an annotation with nothing in it,
--    supply nothing and become no rows.
--
--    The expression annotated is the question's base for the first entry
--    and the target of the choice at that position for the others.
-- ---------------------------------------------------------------------
CREATE TEMPORARY TABLE trial_ekar_annotation AS
SELECT q.provenance_id,
       CASE WHEN g.entry_no = 1 THEN q.base_expression_id ELSE bt.target_expression_id END AS expression_id,
       a.relation_no::integer AS relation_no,
       a.annotation,
       a.annotation ->> (jsonb_array_length(a.annotation) - 1) AS source_label
FROM tbl_analogy_question q
JOIN tbl_provenance p    ON p.provenance_id = q.provenance_id
JOIN tbl_import_record r ON r.import_record_id = p.import_record_id
JOIN tbl_import_file f   ON f.import_file_id = r.import_file_id
CROSS JOIN LATERAL jsonb_array_elements(r.content -> 'relation') WITH ORDINALITY AS g(entry, entry_no)
LEFT JOIN tbl_question_choice c ON c.analogy_question_id = q.analogy_question_id
                               AND c.choice_no = g.entry_no - 1
LEFT JOIN tbl_base_target bt    ON bt.base_target_id = c.base_target_id
CROSS JOIN LATERAL jsonb_array_elements(g.entry) WITH ORDINALITY AS a(annotation, relation_no)
WHERE f.record_layout = 'ekar_question'
  AND jsonb_array_length(a.annotation) > 0;

-- The labels that occur, as written.
INSERT INTO tbl_relation_label (relation_vocabulary, source_label)
SELECT DISTINCT 'E-KAR', source_label
FROM trial_ekar_annotation;

-- What E-KAR's authors say of each label. This is not in the retained
-- files: it is Table 5 of their paper. The files give codes only.
UPDATE tbl_relation_label l
SET relation_name  = v.relation_name,
    relation_group = v.relation_group,
    definition     = v.definition,
    documented_in  = 'Chen et al. (2022), E-KAR: A Benchmark for Rationalizing Natural Language Analogical Reasoning, Findings of ACL 2022, Appendix B, Table 5. The table numbers the groups R1 to R5 and the relations within each group. Reading the code R3.7 as the seventh relation of group R3 is ours.'
FROM (VALUES
    ('R1.1',  'synonym_of',              'R1: Semantic',    'The meanings of two terms are similar.'),
    ('R1.2',  'antonym_of',              'R1: Semantic',    'The meaning of two terms are opposite or used to express different concepts.'),
    ('R2.1',  'identical_to',            'R2: Extension',   'The meanings of two terms are identical.'),
    ('R2.2',  'is_a',                    'R2: Extension',   'One term is the hypernym of the other.'),
    ('R2.3',  'part_of',                 'R2: Extension',   'One term is a part of the other.'),
    ('R2.4',  'juxtaposition_to',        'R2: Extension',   'Two terms belong to the same hypernym or have the same properties or functions.'),
    ('R2.5',  'contradictory_to',        'R2: Extension',   'Two term are contradictory to each other.'),
    ('R2.6',  'contrary_to',             'R2: Extension',   'Two propositions cannot both be true, but can both be false.'),
    ('R2.7',  'intersection_to',         'R2: Extension',   'The extension of the two terms intersects.'),
    ('R2.8',  'utterly_different',       'R2: Extension',   'The extensions of terms do not overlap.'),
    ('R3.1',  'attribute_of',            'R3: Intension',   'One term is the attribute of the other.'),
    ('R3.2',  'probabilistic_attribute', 'R3: Intension',   'One term is probably the attribute of the other.'),
    ('R3.3',  'has_function',            'R3: Intension',   'One term has the function of the other.'),
    ('R3.4',  'metaphor',                'R3: Intension',   'A term is the metaphor of the other, reflecting something abstract indirectly.'),
    ('R3.5',  'takes_place_in',          'R3: Intension',   'A term takes place in the other.'),
    ('R3.6',  'located_in',              'R3: Intension',   'A term is located in the other.'),
    ('R3.7',  'made_of',                 'R3: Intension',   'One term is the raw material of the other.'),
    ('R3.8',  'tool_of',                 'R3: Intension',   'One term is the tool of the other.'),
    ('R3.9',  'target_of',               'R3: Intension',   'One term is the target of the other.'),
    ('R3.10', 'corresponds_to',          'R3: Intension',   'Terms generally correspond to each other.'),
    ('R4.1',  'subject-predicate',       'R4: Grammar',     'The originator of the action and the action itself.'),
    ('R4.2',  'verb-object',             'R4: Grammar',     'The action and the object on which the action acts.'),
    ('R4.3',  'head-modifier',           'R4: Grammar',     'The preceding term modifies the other.'),
    ('R4.4',  'subject-object',          'R4: Grammar',     'The originator and receiver of an action.'),
    ('R5.1',  'result_of',               'R5: Association', 'One term causes the other.'),
    ('R5.2',  'follow',                  'R5: Association', 'The terms have a chronological or other sequential relationship, but one term does not cause the other.'),
    ('R5.3',  'sufficient_to',           'R5: Association', 'One term is a sufficient condition for the other.'),
    ('R5.4',  'necessary_to',            'R5: Association', 'One term is a necessary condition for the other.')
) AS v(source_label, relation_name, relation_group, definition)
WHERE l.relation_vocabulary = 'E-KAR'
  AND l.source_label = v.source_label;

-- The annotations.
INSERT INTO tbl_expression_relation (expression_id, provenance_id, relation_no, relation_label_id)
SELECT a.expression_id, a.provenance_id, a.relation_no, l.relation_label_id
FROM trial_ekar_annotation a
JOIN tbl_relation_label l ON l.relation_vocabulary = 'E-KAR' AND l.source_label = a.source_label;

-- Their terms: every text of the annotation but the last, in order.
INSERT INTO tbl_expression_relation_term (expression_relation_id, term_no, term)
SELECT er.expression_relation_id, t.term_no::integer, t.term
FROM trial_ekar_annotation a
JOIN tbl_expression_relation er ON er.expression_id = a.expression_id
                               AND er.provenance_id = a.provenance_id
                               AND er.relation_no = a.relation_no
CROSS JOIN LATERAL jsonb_array_elements_text(a.annotation) WITH ORDINALITY AS t(term, term_no)
WHERE t.term_no < jsonb_array_length(a.annotation);

DROP TABLE trial_ekar_annotation;
