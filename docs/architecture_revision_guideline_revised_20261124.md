# analogy_gold: Architectural Requirements and Design Guidelines

## Purpose

`analogy_gold` is a research workbench for collecting, organizing, examining, representing, and exporting analogy material for use in language-model research. Its responsibilities should be independent of the particular models, prompting strategies, and experimental procedures that consume its data.

This document establishes the intended capabilities and architectural boundaries, not a prescribed database schema or implementation plan.

## 1. Existing Capabilities and Research Assets

The Analogy Evaluation Harness (AEH), described in Section 2.F, already supports:

- Multiple-choice questions with varying numbers of answer choices.
- Word-pair analogy questions.
- Story analogy questions.
- Separation of evaluation question content from prompt rendering and answer scoring.

The following existing assets and useful capabilities of `analogy_gold` should be preserved:

- The existing 1,224,360 AnalogyKB relational assertions. The organization of this material within the database, including any storage mechanisms specifically developed for AnalogyKB, should be examined and reconsidered in light of the generalized architecture.
- The existing LLM-assisted analogy construction and validation pipeline. (This pipeline may need improvement.)
- The existing review history and versioning mechanisms.

### Replacement of the Existing Export Mechanism

The existing export format (`atp/0.3.0`) was developed provisionally when `analogy_gold` was first constructed. It has never been used outside initial development and testing. No existing model training, evaluation, or research workflow depends on it.

Consequently, there is no need to maintain backward compatibility with this format.

**We will replace it with a single, generalized, versioned, model-independent data exchange format capable of accommodating multiple types of analogies and evaluation questions.**

The existing synthetic test release may be preserved as a historical development record without maintaining the software that produced it. Existing substantive research data should be preserved. Preliminary implementation choices should be reconsidered where they no longer serve a useful purpose.

## 2. The Proposed Architecture in Plain English

The following sections describe the principal responsibilities and information flows of the proposed architecture. These are conceptual divisions of responsibility, not necessarily separate software modules or database tables.

### A. Source Material

**Description:** Analogies, analogy questions, and related material that others have published or that we have independently collected or authored, prior to their importation into `analogy_gold`.

**Examples:** NTS examination questions, statements of analogy, AnalogyKB relational assertions, and story analogies. These may come to us in various file formats, including PDF, DOCX, Markdown, JSON, and CSV.

Analogies may come to us in the form of statements from which questions can subsequently be constructed. They may also come to us in the form of questions from which underlying statements of analogy can be derived using the supplied answers.

In reviewing several collections of multiple-choice analogy questions, we have been rejecting collections for which answers are not provided. However, the architecture should not preclude the importation of such material. Answers may be established subsequently. Source-supplied answers should remain distinguishable from answers established through subsequent review.

### B. Import and Staging

**Description:** Analogical statements, questions, relational assertions, and related material that have been imported into `analogy_gold` but whose validity we have not necessarily established or endorsed.

The import and staging layer preserves the original material while facilitating its examination, normalization, correction, duplicate detection, and eventual promotion into the canonical analogy repository.

**Examples:**

- Original wording and structure.
- Original question numbering.
- Answer choices and source-supplied answers, where applicable.
- Source attribution and licensing information.
- Provisional normalized representations.
- Review status, review history, and editorial notes.

The act of importing material does not constitute an endorsement of its validity. Imported material may subsequently be accepted, corrected, rejected, or left awaiting further review. Any corrections should be documented without overwriting the original source records. Importing the same unchanged source repeatedly should not inadvertently create additional copies of its records.

### C. Canonical Analogy Repository

**Description:** A repository of analogies and analogy claims represented in a standardized manner, independent of the formats in which they were originally acquired or in which they may subsequently be presented to language models.

The repository may contain proposed analogies awaiting review, accepted analogies, contested analogies, and rejected analogy claims, together with their supporting evidence, provenance, and review history.

Analogies take many forms and express varying degrees of relational complexity. The following list of analogy types and examples is not intended to be exhaustive but is provided as a guide to development.

**Examples:**

**a. Lexical or word-pair analogies**

> Binding : Book :: Frame : Picture

> Germany : Berlin :: Japan : Tokyo

These express analogous relationships between two pairs of words or terms.

**b. Grammatical or morphological analogies**

> Walk : Walked :: Talk : Talked

> Long : Longest :: Dark : Darkest

These express analogous grammatical or morphological relationships between words.

**c. Sentence-level or predicate–argument analogies**

> A heart pumps blood through the body as a mechanical pump moves water through a hydraulic system.

These express analogous relationships among entities, actions, and their associated arguments.

**d. Structural or system-level analogies**

> A pressure difference drives fluid flow through a hydraulic system as a voltage difference drives electric current through an electrical circuit.

These express correspondences between multiple entities, quantities, processes, or relationships within different systems.

**e. Mathematical analogies**

> Electrical resistance opposes the flow of electric current as hydraulic resistance opposes the flow of fluid.

Such analogies may involve corresponding mathematical relationships, as illustrated by the following equations under conditions in which the relationships are linear:

- Electrical flow: I = ΔV / R
- Hydraulic flow: Q = ΔP / Rₕ

**f. Narrative or story analogies**

> A gardener neglects a small infestation until it spreads throughout the garden and destroys the crop.
>
> A software administrator ignores a minor security vulnerability until it is exploited and compromises the entire system.

These express analogous patterns of events, actions, causal relationships, or consequences, even though the entities and circumstances involved may be substantially different.

These categories are not necessarily mutually exclusive. A single analogy may exhibit several kinds of correspondence. The examples illustrate the intended breadth of the repository; they do not prescribe a formal taxonomy, mandatory classifications, or separate database tables.

The application should support individual or collective review and the recording of human or automated judgments. It should not impose a mandatory approval procedure or require individual human verification as a prerequisite to using material. The researcher determines what evidence and review are appropriate for a particular use. An incorrect choice in a multiple-choice question should not automatically be treated as an invalid analogy in every context.

We need not develop a complete system for representing every conceivable kind of analogy at this stage. However, the architecture should accommodate progressively richer representations as our understanding and research requirements develop.

### D. Training and Evaluation Tasks

**Description:** For the purposes of training and evaluating language models, it will be helpful to formulate questions or other tasks based on analogies if they have not already been acquired in a suitable format.

An individual analogy may give rise to multiple questions that test different aspects of a model's ability to recognize, understand, articulate, or apply analogous relationships.

Questions acquired from external sources should be preservable in their original formats. Questions subsequently derived from those analogies should be separately identifiable. Where an underlying analogy has been identified, its association with the question should be recorded. A usable imported question need not await a complete canonical representation of its underlying analogy, and an analogy statement need not be converted into a question before it can be used as training material.

**Examples:**

Given the underlying analogy:

> Binding : Book :: Frame : Picture

We might formulate the following kinds of questions or tasks:

- **Word-pair selection:** Which of the following word pairs expresses a relationship analogous to Binding : Book?
- **Multiple-choice term completion:** Binding is to book as frame is to which of the following words?
- **Open-ended completion:** Binding is to book as frame is to `_____`.
- **Analogy recognition:** Do Binding : Book and Frame : Picture express analogous relationships?
- **Relationship explanation:** What relationship do Binding : Book and Frame : Picture have in common?
- **Analogy generation:** Provide another pair of entities that exhibits a relationship analogous to Binding : Book.

Different question formats may impose different intellectual demands on a model. They should not necessarily be regarded as equivalent measures of analogical ability simply because they are based on the same underlying analogy.

### E. Dataset Releases

**Description:** Fixed, versioned, reproducible collections of analogy material prepared for particular research purposes.

A dataset release establishes precisely which analogies, questions, answers, and other relevant information are being made available for a particular training or evaluation procedure.

Once a dataset has been released, subsequent corrections or additions to the canonical repository should not silently alter the contents of that release. Revised material can instead be included in a subsequent release.

**Examples:**

- A dataset of analogies for model training.
- A validation dataset for selecting model configurations or prompting strategies.
- A test dataset for evaluating analogical ability.
- A dataset limited to independently reviewed analogies.
- A dataset designed to evaluate particular kinds of relational or structural generalization.
- A dataset containing questions of a particular type or level of relational complexity.

The export format should be independent of both the formats in which the analogies were originally acquired and the particular language models that will subsequently consume them.

**File Exchange Boundary**

The management of acquired source material, import and staging, canonical analogy representation, formulation of training and evaluation tasks, and preparation of dataset releases fall within the scope of `analogy_gold`. Source acquisition may take place outside the application; direct parsing of every original document format is not an initial requirement.

Information passes from `analogy_gold` to AEH or model-training procedures through a documented, versioned, model-independent data exchange format.

These applications and procedures should remain independently maintainable. They should not need to access one another's internal database structures or Python modules.

### F. Analogy Evaluation Harness (AEH)

**Description:** The experimental environment in which analogy material is presented to language models and their responses are evaluated.

AEH receives structured analogy material from `analogy_gold` or other sources and prepares it for presentation to particular language models. It separates the intellectual content of an analogy or question from the particular wording and formatting used to communicate it to a model.

**Examples:**

- Loading and validating analogy datasets.
- Constructing prompts from structured questions.
- Selecting and presenting demonstrations.
- Presenting questions to FLAN-T5 or other language models.
- Collecting model responses.
- Scoring responses against established answers or evaluation criteria.
- Computing and reporting experimental results.
- Preserving the information necessary to reproduce experiments.

The analogy material exported from `analogy_gold` may also be used by model-training procedures. The construction of model-specific training inputs and expected outputs should remain the responsibility of those procedures rather than being imposed upon the canonical analogy repository.

### Summary

This section provides a conceptual architecture that can be translated into a concrete technical design while preserving the useful components of the existing system.

The architecture rests on several fundamental distinctions:

- Acquiring an analogy is not the same as establishing its validity.
- An analogy is not intrinsically a question.
- A question is not intrinsically a particular prompt.
- Different questions based on the same analogy may test different capabilities.
- The representation of an analogy should not be dictated by the requirements of a particular language model.

By maintaining these distinctions, we should be able to progressively expand the kinds of analogies we collect, the ways we represent them, and the ways we use them in model training and evaluation.

## 3. Architectural Decisions

### Decision 1. Benchmark Overlap Checking

**Recommendation:** `analogy_gold`, with a final safeguard in AEH.

Suppose we discover that an analogy appears in both the NTS questions and the SAT benchmark that we have already been using.

We would want to know this for several reasons:

- To avoid inadvertently counting essentially the same analogy twice.
- To preserve knowledge about the analogy's multiple sources.
- To identify and manage overlap between training and evaluation datasets.
- To identify different kinds of questions that test the same underlying analogy.

Overlap between training and evaluation data is not necessarily undesirable in all circumstances. Many analogies require a model to possess factual, lexical, or relational knowledge before it can recognize the correspondence between two relationships. Depriving a model of the knowledge necessary to recognize an analogy is not necessarily the objective of an analogy evaluation.

This distinguishes certain kinds of analogy evaluation from tests of grammatical generalization, in which withholding particular constructions or combinations may be central to the experimental design.

The breadth of AnalogyKB's approximately 1.2 million relational assertions, many of which involve relatively obscure knowledge, may be particularly valuable in this respect.

We should distinguish between training a model on the factual or relational knowledge necessary to recognize an analogy and training it on the explicit analogy that will subsequently be used to evaluate it. Both may be legitimate experimental procedures, but they measure different capabilities.

Consequently, we should aim to identify several kinds of overlap:

- Identical or nearly identical evaluation questions.
- Different questions based on the same underlying analogy.
- Analogies that share one or more component relationships.
- Analogies that exhibit similar relational or structural patterns.
- Shared factual or lexical knowledge.

Initially, support straightforward comparisons of identical questions, underlying word-pair analogies, and component word pairs. More sophisticated detection of paraphrases, structural correspondences, and shared knowledge can be developed as research needs warrant.

The objective is to make these kinds of overlap detectable and measurable so that they can be managed according to the objectives of a particular experiment, rather than imposing a universal prohibition against overlap.

These concerns extend beyond any particular experiment. They are also concerns about the contents and organization of our analogy repository.

However, `analogy_gold` should not directly reference AEH's internal directory structure, as that would create an unnecessary dependency between the two applications.

Instead, `analogy_gold` should be capable of importing an external benchmark or an inventory of its contents and checking its own contents against that benchmark.

AEH should retain responsibility for checking the specific training and evaluation datasets brought together in an experiment and for documenting or enforcing the overlap restrictions established by the experimental design.

For experiments in which overlap is relevant, whether intended or prohibited, the overlap reported by `analogy_gold` should be cross-checked against the actual datasets used by AEH, using comparable matching criteria. The experimental design determines which kinds of overlap are permissible.

### Decision 2. Provenance and Licensing

**Recommendation:** Preserve provenance without attempting to enforce licensing policies.

`analogy_gold` should serve principally as a technical tool for acquiring, organizing, representing, reviewing, and exporting analogy material. Decisions concerning the acquisition, use, and distribution of that material should remain the responsibility of the researcher.

Establishing the ownership or licensing status of analogy material may be complicated. The author of an analogy, the compiler of a collection, the person who uploads that collection to a website, and the website from which we acquire it may all be different parties. Furthermore, the factual relationships expressed by an analogy may be independently established and not subject to copyright protection.

Nevertheless, provenance information is valuable for a variety of purposes, including:

- Source attribution and academic citation.
- Assessing the reliability of source material.
- Identifying duplicate or overlapping collections.
- Tracing the origins of particular analogies.
- Understanding differences in wording, structure, and supplied answers across sources.
- Investigating licensing or other intellectual property questions when necessary.

The application should therefore provide a means of recording available provenance information, including source URLs, publication titles, authors, compilers, acquisition dates, and any known licensing information.

Such information should be optional, extensible, and capable of being supplemented or corrected as additional information becomes available.

Missing or unresolved provenance or licensing information should not trigger mandatory warnings, require overrides, or prevent the importation, processing, or exportation of material.

No automated licensing enforcement is required.

### Decision 3. Capitalization, Search, and Record Identity

**Recommendation: Preserve meaningful capitalization.**

This is more important than it might initially appear.

Consider the following:

| Word   | Possible meaning               |
| ------ | ------------------------------ |
| China  | A country                      |
| china  | Porcelain                      |
| Polish | Relating to Poland             |
| polish | To make smooth or shiny        |
| March  | A month                        |
| march  | To walk in a particular manner |
| US     | United States                  |
| us     | A pronoun                      |

Capitalization can carry semantic information. Automatically converting everything to lowercase could introduce errors into precisely the kind of linguistic research we are conducting.

We distinguish three representations:

| Representation              | Example            |
| --------------------------- | ------------------ |
| Original source             | `GERMANY : BERLIN` |
| Reviewed canonical form     | `Germany : Berlin` |
| Case-insensitive search key | `germany : berlin` |

The third representation is useful for discovering **possible duplicates**, but should not always be sufficient to establish that two analogies are identical.

Each analogy should have a unique, persistent identifier that distinguishes it from all other analogies in the repository. This identifier should be independent of the search keys used to locate potentially identical or related analogies.

Search keys need not be unique, since analogies that share the same normalized representation may nevertheless express different relationships. Persistent identifiers should preferably be independent of content, so corrections do not change record identity. Content-derived fingerprints, if useful for matching, should be separate from persistent identifiers. Any distinguishing suffix used in an identifier has no semantic significance and should not affect search results.

### Decision 4. Initial Implementation Scope

**Recommendation:** Implement the smallest complete workflow, in incremental steps.

The initial implementation should demonstrate the following capabilities using the 16 reviewed NTS questions in `data/raw/0001-nts_analogies.json`, alongside the existing single-term completion questions. These steps describe required results, not prescribed software components.

1. **Ingestion:** Import the reviewed NTS material, preserving its original question numbers, five word-pair options per question, supplied answers, and available provenance. Verify fidelity and repeatability.
2. **Canonical analogies and review:** Represent the underlying proportional analogies independently of their questions. Allow the researcher to review, correct, and select material without losing its source history.
3. **Training and evaluation tasks:** Preserve the original NTS question format and support existing single-term completion questions. Do not require a fixed number of choices merely because the existing implementation uses four. Preserve existing substantive question data without automatically endorsing it.
4. **Export:** Select material and produce a reproducible dataset in the single new model-independent exchange format. Verify that it preserves the selected content and expected answers. No live compatibility with `atp/0.3.0` is required.
5. **AEH integration:** Load the exported questions and conduct a small end-to-end evaluation test, confirming that prompts are rendered and responses scored appropriately.

The initial implementation should concentrate on proportional word-pair analogies and the question formats actually required. Structural, predicate–argument, narrative, and other richer representations should be developed as concrete examples and research requirements warrant. The architecture should not foreclose their later introduction.

## 4. Governing Architectural Principles

- **Simplicity:** Introduce only the mechanisms necessary to satisfy established requirements. Prefer a simpler design when it adequately serves the same purpose.
- **Separation of responsibilities:** Keep analogy content, training and evaluation tasks, and model-specific presentation distinct without requiring unnecessary software components.
- **Technical integrity:** Enforce the consistency of stored data, references, and answer mappings. Preserve source material and released datasets against unintended alteration.
- **Researcher discretion:** Provide mechanisms for examining, reviewing, filtering, selecting, and exporting material. Do not impose universal research, administrative, or licensing policies.
- **Preservation of information:** Preserve original material, available provenance, and meaningful research history. Retain useful existing capabilities, not preliminary implementation choices for their own sake.
- **Extensibility:** Make provision for additional kinds of analogies and uses of data without implementing speculative functionality in advance.
- **Clarity:** Explain significant architectural recommendations in plain English, identifying the established requirement each satisfies and whether a simpler alternative would suffice.
- **Source independence:** The organization of the canonical repository should reflect the nature of the information it contains rather than the particular sources from which that information was acquired. Source-specific processing and storage should be retained only where they serve an established technical purpose.
