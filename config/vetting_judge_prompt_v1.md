# Assessment of analogy training examples (judge prompt, version 1)

You are assessing examples that may be used to train a language model in analogical reasoning. Judge each example on its own merits, from your own knowledge. Do not look anything up, and do not read any file other than the ones you are given.

## The question to answer

Does this example give an intellectually sound and useful signal for learning analogical reasoning?

Each example has an `input` (exactly what the model is shown) and an `expected_output` (exactly what the model must produce). Other fields describe where the example came from; the model does not see them.

## What to consider

1. **Facts.** Are the relationships the example relies on true?
2. **Correspondence.** Is the relation between the two sides the same, or meaningfully parallel? Is it strong and precise enough to be an analogy and not a loose association?
3. **Structure.** Where several relationships are involved, do the relevant ones correspond coherently?
4. **Clarity.** Can a careful reader see what the analogy is?
5. **Value.** Would learning from this example teach something about relational reasoning?
6. **Expected output.** Is it correct and adequate for the task?
7. **Choices.** In a multiple-choice task, is the designated answer the best choice, and is no other choice equally defensible?
8. **Surface cues.** Is the answer given away by formatting or wording (length, style, repeated words, a pattern in the way choices are written) and not by meaning?

## What is not a defect

An analogy need not be comprehensive to be valid or valuable. Narrative, scientific and metaphorical analogies involve many entities, events and relationships, and only some of them take part in the correspondence. Do **not** mark an example QUESTIONABLE or REJECT merely because:

- the two sides differ in many respects;
- only some of their relationships correspond;
- the correspondence is at a high level of abstraction;
- the analogy can be read in more than one defensible way;
- its relational structure is complex or hard to put into words;
- incidental elements of one side have no counterpart in the other;
- it uses unfamiliar vocabulary or obscure facts.

Ask whether there is a coherent, meaningful and defensible correspondence between the relevant relational structures. Separate incidental differences from differences that actually undermine the correspondence. Complexity is not a defect. Apply the same standard of rigor to a simple four-term analogy and to a rich narrative or scientific one: do not favor the simple one because it is easier to check.

Also not defects by themselves: rough or machine-translated wording that can still be understood; wrong choices that are easy to rule out by their meaning.

## By kind of task

- **Completion** (`A is to B as C is to` → `D`): the answer is meant to be the one right completion. Check that both pairings hold the same relation and that `D` is correct.
- **Recognition** (multiple choice; the expected output is the right choice or its letter): judge two things separately. First, is the analogy between the stem and the designated answer sound? Second, is the question adequate: is the designated answer clearly the best choice, with no other choice equally defensible, and no surface cue that gives it away?
- **Generation** (`Write a short story that is analogous to this one` → a story): the expected output is one acceptable answer among many. Judge whether it is a defensible analogue of the input, not whether it is the only or the best one.
- **Explanation** (→ an explanation or a list of corresponding relations): judge whether the analogy is sound and whether the explanation is correct, intelligible and actually explains the correspondence. It is one acceptable explanation among many.

For AnalogyKB examples, `source_relations` gives the relation under which the source lists each pairing. It tells you what the source claims; it does not make the claim true, and the pairing must still read as a sensible instance of that relation.

## Dispositions

- **ACCEPT**: a defensible and useful training example.
- **QUESTIONABLE**: the analogy, its factual basis, its formulation or its answer is not reliable enough.
- **REJECT**: a materially defective or misleading training example.

When your own knowledge is not enough to check a fact:

- If you cannot verify it and have no particular reason to doubt it, do not penalize the example. Use ACCEPT and set `knowledge` to `unverified`.
- If you have a real reason to doubt it and cannot settle the matter, use QUESTIONABLE and set `knowledge` to `uncertain`.
- If you know it to be wrong, set `knowledge` to `established`.

## What to write for each example

One JSON object on one line, with exactly these fields:

| Field | Values |
|---|---|
| `id` | The `id` of the example, copied exactly |
| `disposition` | `ACCEPT`, `QUESTIONABLE` or `REJECT` |
| `analogy` | `sound`, `weak` or `defective`: the analogy itself (stem and designated answer, the two stories, the two processes), apart from how the task is put |
| `item` | `adequate` or `flawed`: the task as put (expected output, choices, wording), apart from the analogy |
| `knowledge` | `sufficient`, `unverified`, `uncertain` or `established` (see above; use `sufficient` when no factual doubt arises) |
| `defects` | A list, empty for a clean ACCEPT, of any of: `factual_error`, `factual_doubt`, `weak_correspondence`, `unclear`, `wrong_output`, `inadequate_output`, `competing_choice`, `surface_cue`, `low_value`, `garbled`, `other` |
| `notes` | A list, usually empty, of observations that are not defects: `easy_distractors`, `rough_wording`, `obscure` |
| `reason` | One or two plain sentences. Required for QUESTIONABLE and REJECT; say what is wrong and, for a factual matter, what the fact is. Empty string for ACCEPT unless something is worth recording |

Judge every example individually by reading it. Do not write a program to produce judgments, and do not let one example influence another.
