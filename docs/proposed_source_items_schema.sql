-- =====================================================================
-- PROPOSED. NOT APPLIED. FOR REVIEW ONLY.
--
-- This file is not in migrations/ and no command runs it. If it is
-- approved it would become migrations/0013_source_items.sql.
--
-- Written 2026-12-04. Explained in docs/training_source_audit.md,
-- section 6.
--
-- What it is for
--
-- A record of AnalogyKB is one relation, or one pair of relations, with a
-- list of items inside it. An item is two or three terms and a number:
--
--     Same_Relation_ConceptNet   "Antonym"       [["daughter", "son"], 4.793]
--     Same_Relation_Wikidata     P1000           ["100 metres", "Usain Bolt", 5897812]
--     Analogous_Relation_*       "alumnus"       [["a", "b", "c"], 32091279]
--
-- The 943 records stay as they are in tbl_import_record. The existing
-- tables can say that an expression comes from a record
-- (tbl_expression_provenance), but only once for each record, and with no
-- position, no number, and no word on which of a record's two lists it is
-- in. Two tables add what is missing:
--
--     tbl_source_item                 one row for each item a record lists
--     tbl_relation_label_association  one row for each pair of relations a
--                                     record presents as analogous
--
-- Nothing existing is altered. No existing row changes.
--
-- What it does not do
--
-- It does not say that two items are analogous. AnalogyKB does not list
-- analogies; it lists items under relations, and its authors' claim is
-- that two items of one relation, or of two relations they pair, form an
-- analogy. Choosing two items and writing an analogy from them is done
-- when a training corpus is built, and is recorded there.
-- =====================================================================

BEGIN;

-- ---------------------------------------------------------------------
-- The items a source record lists under a relation.
-- One row for each item, at its position in its list.
--
-- provenance_id is the origin of the import record that holds the list.
-- list_field is the name of the record's field that holds it: 'tuple',
-- or 'tuple_r1' or 'tuple_r2' in a record that pairs two relations.
-- item_no is the item's position in that list, counting from 1.
-- (provenance_id, list_field, item_no) therefore names one item of one
-- record exactly, and an expression that a list has twice is two rows.
--
-- expression_id is the item's terms, in the order the source gives them,
-- stored as every other expression is.
--
-- relation_label_id is the relation the list is given under.
--
-- source_value is the number the source attaches to the item, and
-- source_value_kind says what kind of number it is. The kinds are not
-- comparable with one another:
--     'ConceptNet weight'        the weight ConceptNet gives the assertion
--     'Wikidata page views'      a count of page views; it says how well
--                                known the entities are, not how sound
--                                the item is
--     'AnalogyKB derived score'  the number AnalogyKB's authors computed
--                                for an item of a relation they derived
-- ---------------------------------------------------------------------
CREATE TABLE tbl_source_item (
    source_item_id    bigint  GENERATED ALWAYS AS IDENTITY,
    provenance_id     bigint  NOT NULL,   -- the origin of the record that lists the item
    list_field        text    NOT NULL,   -- the field of the record that holds the list
    item_no           integer NOT NULL,   -- position in the list, counting from 1
    expression_id     bigint  NOT NULL,   -- the item's terms
    relation_label_id bigint  NOT NULL,   -- the relation the list is given under
    source_value      numeric,            -- the number the source attaches to the item
    source_value_kind text,               -- what kind of number it is

    CONSTRAINT tbl_source_item_pkey PRIMARY KEY (source_item_id),
    CONSTRAINT tbl_source_item_provenance_id_fkey
        FOREIGN KEY (provenance_id) REFERENCES tbl_provenance (provenance_id),
    CONSTRAINT tbl_source_item_expression_id_fkey
        FOREIGN KEY (expression_id) REFERENCES tbl_expression (expression_id),
    CONSTRAINT tbl_source_item_relation_label_id_fkey
        FOREIGN KEY (relation_label_id) REFERENCES tbl_relation_label (relation_label_id),
    CONSTRAINT tbl_source_item_list_field_not_empty CHECK (list_field <> ''),
    CONSTRAINT tbl_source_item_item_no_check CHECK (item_no >= 1),
    -- One record has one item at each position of each of its lists.
    CONSTRAINT tbl_source_item_origin_list_no_key
        UNIQUE (provenance_id, list_field, item_no),
    -- A number always says what kind it is.
    CONSTRAINT tbl_source_item_value_has_kind
        CHECK ((source_value IS NULL) = (source_value_kind IS NULL)),
    CONSTRAINT tbl_source_item_value_kind_check
        CHECK (source_value_kind IN ('ConceptNet weight',
                                     'Wikidata page views',
                                     'AnalogyKB derived score'))
);

-- For finding every place an expression is listed.
CREATE INDEX tbl_source_item_expression_id_idx
    ON tbl_source_item (expression_id);

-- For finding the items of a relation.
CREATE INDEX tbl_source_item_relation_label_id_idx
    ON tbl_source_item (relation_label_id);


-- ---------------------------------------------------------------------
-- Pairs of relations that a source presents as analogous.
-- One row for each pair a record presents: "language regulatory body"
-- with "field of work".
--
-- The order is the source's: relation_label_id is the record's first
-- relation and analogous_relation_label_id its second.
--
-- This records what the source says about two relations. It is not our
-- judgement, and it says nothing about any two particular items.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_relation_label_association (
    relation_label_association_id bigint GENERATED ALWAYS AS IDENTITY,
    relation_label_id             bigint NOT NULL,   -- the first relation the record names
    analogous_relation_label_id   bigint NOT NULL,   -- the second
    provenance_id                 bigint NOT NULL,   -- the origin of the record that pairs them

    CONSTRAINT tbl_relation_label_association_pkey PRIMARY KEY (relation_label_association_id),
    CONSTRAINT tbl_relation_label_association_relation_label_id_fkey
        FOREIGN KEY (relation_label_id) REFERENCES tbl_relation_label (relation_label_id),
    CONSTRAINT tbl_relation_label_association_analogous_relation_label_id_fkey
        FOREIGN KEY (analogous_relation_label_id) REFERENCES tbl_relation_label (relation_label_id),
    CONSTRAINT tbl_relation_label_association_provenance_id_fkey
        FOREIGN KEY (provenance_id) REFERENCES tbl_provenance (provenance_id),
    -- One record presents one pair.
    CONSTRAINT tbl_relation_label_association_provenance_id_key UNIQUE (provenance_id)
);

CREATE INDEX tbl_relation_label_association_relation_label_id_idx
    ON tbl_relation_label_association (relation_label_id);

CREATE INDEX tbl_relation_label_association_analogous_relation_label_id_idx
    ON tbl_relation_label_association (analogous_relation_label_id);


INSERT INTO tbl_schema_migrations (version, description)
VALUES ('0013_source_items', 'Items listed in a source record under a relation, and pairs of relations a source presents as analogous: two tables')
ON CONFLICT (version) DO NOTHING;

COMMIT;

-- =====================================================================
-- What the normalization of AnalogyKB would then write. Not written yet.
--
-- tbl_relation_label, three vocabularies kept apart:
--     'AnalogyKB ConceptNet'   27 labels    source_label 'Antonym'
--     'AnalogyKB Wikidata'    813 labels    source_label 'P1000',
--                                           relation_name 'record held'
--     'AnalogyKB derived'      25 labels    source_label 'alumnus',
--                                           'same capability'
-- tbl_provenance                943 rows    one origin for each record
-- tbl_relation_label_association 78 rows
-- tbl_source_item         1,224,360 rows    one for each listed item
-- tbl_expression, tbl_expression_term, tbl_expression_provenance
--                                           the items' expressions, about
--                                           one million of them new
--
-- No row of tbl_expression_relation, tbl_base_target or
-- tbl_analogy_assertion would be written for AnalogyKB.
-- =====================================================================
