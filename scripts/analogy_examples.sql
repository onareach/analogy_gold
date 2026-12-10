-- Fourteen examples of what the normalized benchmarks look like through the views.
--
-- Run them all, from the analogy_gold folder:
--     PSQLRC=config/psqlrc psql "$ANALOGY_GOLD_DATABASE_URL" -f scripts/analogy_examples.sql
-- or paste any one of them into psql.
--
-- They only read. Each picks its example by its content, not by a number,
-- so they give the same answer in any database normalized from the same
-- imported files. docs/normalizing.md, section 7, says what each one shows.

\echo
\echo 1. An ordinary proportional question (SAT)
SELECT dataset_name, split_label, base_expression, choices, designated_answer, designated_target
FROM vw_analogy_questions
WHERE dataset_name = 'SAT'
ORDER BY analogy_question_id
LIMIT 1;

\echo
\echo 2. A question that offers the same choice twice (BATS): two choices, one pairing
SELECT choice_no, base_expression, target_expression, is_designated_correct, base_target_id
FROM vw_analogy_question_choices
WHERE dataset_name = 'BATS' AND base_expression = 'duck : fowl'
ORDER BY analogy_question_id, choice_no;

\echo
\echo 3. One base in several questions, with different designated targets
SELECT dataset_name, split_label, base_expression, designated_target, choice_count, base_expression_id
FROM vw_analogy_questions
WHERE base_expression = 'legend : map'
ORDER BY analogy_question_id;

\echo
\echo 4. An E-KAR question of three terms, with the explanations its source gives
SELECT base_expression, designated_answer, source_explanation,
       (SELECT string_agg(term_no || ' = ' || term, ',  ' ORDER BY term_no)
        FROM tbl_expression_term t WHERE t.expression_id = q.base_expression_id) AS terms_as_stored
FROM vw_analogy_questions q
WHERE dataset_name = 'E-KAR' AND base_expression = 'doctor : patient : diagnosis';

SELECT choice_label, target_expression, is_designated_correct, source_explanation
FROM vw_analogy_question_choices
WHERE dataset_name = 'E-KAR' AND base_expression = 'doctor : patient : diagnosis'
ORDER BY choice_no;

\echo
\echo 5. An ARN question: a narrative, two narratives to choose from, and the proverb
SELECT base_expression AS query_narrative, choices, designated_answer, source_explanation AS proverb
FROM vw_analogy_questions
WHERE dataset_name = 'ARN' AND source_explanation = 'Look before you leap'
ORDER BY length(base_expression)
LIMIT 1;

\echo
\echo 6. One expression with several origins
SELECT expression, dataset_name, source_name, original_record_id, occurs_as_base, occurs_as_target
FROM vw_expression_provenance
WHERE expression = 'doctor : nurse'
ORDER BY provenance_id;

\echo
\echo 7. One pairing designated correct in one question and incorrect in another
SELECT base_expression, target_expression, times_offered_as_choice, times_designated_correct, times_designated_incorrect
FROM vw_base_targets
WHERE times_designated_correct > 0 AND times_designated_incorrect > 0;

SELECT dataset_name, split_label, original_record_id, choice_no, is_designated_correct
FROM vw_analogy_question_choices
WHERE base_target_id IN (SELECT base_target_id FROM vw_base_targets
                         WHERE times_designated_correct > 0 AND times_designated_incorrect > 0)
ORDER BY analogy_question_id;

\echo
\echo 8. A mapping as the authors of SCAN give it: one row of their file for each correspondence
SELECT base_system, target_system, source_analogy_type, correspondence_no, base_phenomenon, target_phenomenon,
       source_alternatives, record_no
FROM vw_system_correspondences
WHERE source_name = 'taczin/SCAN_analogies' AND base_system = 'solar system' AND target_system = 'atom'
ORDER BY correspondence_no;

\echo
\echo 9. A repackaged mapping (one record), and the mappings of the authors that hold each of its correspondences
SELECT r.correspondence_no, r.base_phenomenon, r.target_phenomenon,
       (SELECT string_agg(a.base_system || ' -> ' || a.target_system, ',  ' ORDER BY a.system_analogy_id)
        FROM vw_system_correspondences a
        WHERE a.source_name = 'taczin/SCAN_analogies'
          AND a.base_phenomenon = r.base_phenomenon AND a.target_phenomenon = r.target_phenomenon) AS in_the_authors_mappings
FROM vw_system_correspondences r
WHERE r.source_name = 'relbert/scientific_and_creative_analogy' AND r.base_system = 'mountain' AND r.target_system = 'career'
ORDER BY r.correspondence_no;

\echo
\echo 10. SCAN questions with the repackaged mapping each was matched to, and who says so
SELECT base_expression, designated_target, choice_count, base_system, target_system, link_provenance_kind, link_agent
FROM vw_system_analogy_questions
WHERE base_system = 'solar system' AND target_system = 'atom'
ORDER BY analogy_question_id
LIMIT 3;

SELECT provenance_kind, agent, description
FROM vw_provenance
WHERE provenance_id IN (SELECT link_provenance_id FROM vw_system_analogy_questions);

\echo
\echo 11. An E-KAR question with the relation annotations its source gives the base and each choice
SELECT original_record_id, base_expression, choices, designated_answer, source_base_relations, choice_source_relations
FROM vw_analogy_questions
WHERE dataset_name = 'E-KAR' AND original_record_id = '8e69db-en';

\echo
\echo 12. Relation annotations whose terms do not each stand at one position of the expression
SELECT original_record_id, choice_label, expression, annotated_terms, source_label, relation_name, term_positions,
       term_positions_ambiguous
FROM vw_expression_relations
WHERE term_positions_ambiguous OR term_positions LIKE '%?%'
ORDER BY original_record_id, choice_no, relation_no;

\echo
\echo 13. The labels a source classifies its questions by: one scheme counted, and two labels on one ARN question
SELECT scheme_name, label, count(*) AS questions
FROM vw_question_classifications
WHERE scheme_name = 'U4 level'
GROUP BY scheme_name, label
ORDER BY label;

SELECT dataset_name, original_record_id, left(base_expression, 60) AS base_begins, source_classifications
FROM vw_analogy_questions
WHERE dataset_name = 'ARN' AND original_record_id = '1';

\echo
\echo 14. The relation labels of E-KAR: the three most used, and the one its authors document that no record uses
(SELECT source_label, relation_name, relation_group, annotation_count, definition, interpretation_note
 FROM vw_relation_labels WHERE relation_vocabulary = 'E-KAR' ORDER BY annotation_count DESC LIMIT 3)
UNION ALL
(SELECT source_label, relation_name, relation_group, annotation_count, definition, interpretation_note
 FROM vw_relation_labels WHERE relation_vocabulary = 'E-KAR' AND annotation_count = 0);
