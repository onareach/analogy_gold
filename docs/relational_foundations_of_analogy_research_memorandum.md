# The Relational Foundations of Analogy

## Prepositions as a window into elementary relational concepts

### Research memorandum: Elementary relational concepts, semantic structure, and computational representation

**Date:** November 26, 2026  
**Status:** Exploratory research memorandum; hypotheses for future investigation  
**Project context:** Analogy research and the `analogy_gold` research workbench

## 1. Purpose and research context

The immediate experimental need is to construct an analogy training corpus, fine-tune a language model, and evaluate its performance on existing analogy benchmarks. In parallel, discussions about the design of a normalized relational database for analogies have raised a deeper question: **What are the essential constituents of an analogy, and how can they be represented independently of their linguistic expression?**

This memorandum preserves that investigation so that the urgency of the immediate experimental work does not prematurely settle questions of semantic representation. Its purpose is not to propose a finished ontology or database schema, but to articulate a set of connected hypotheses that could inform a more substantial graduate research project.

The motivating idea is that analogies may be composed of comparatively elementary relational concepts, many of which are expressed explicitly or implicitly by English prepositions. More elaborate analogies may arise from the organization of these concepts into interconnected relational structures. The distinction between entities, motions, states, and qualities may itself depend partly on the perspective and time scale of observation.

## 2. Foundation: Gentner's structure-mapping theory

Dedre Gentner's structure-mapping theory provides a natural intellectual foundation for this investigation. Gentner (1983) distinguishes analogy from comparisons based primarily on the shared attributes of individual objects. An analogy maps relationships between objects in a base domain onto corresponding relationships in a target domain, even when the objects themselves have very different attributes.

Her **systematicity principle** further proposes that analogy preferentially maps interconnected systems of relations, especially those organized by higher-order relationships, rather than isolated relational similarities. For example, an analogy between two systems may preserve not only which components interact, but also how those interactions cause or constrain other interactions.

This is not a claim that attributes are irrelevant in every analogy. Attributes may help identify participants, establish relevant scales, or support a mapping. The central distinction is that shared object attributes need not be the basis of the analogy.

The present investigation begins with a complementary question. If relational structures are what get mapped, what are those relational structures themselves made of? Is there a vocabulary of elementary relational concepts from which many of the predicates and systems of predicates used in structure mapping can be constructed?

Gentner's subsequent work with Jeffrey Loewenstein (2005) on relational language and children's spatial mapping provides additional motivation for treating linguistic expressions as possible tools for discovering and representing relations. It does not establish the particular decomposition hypothesis proposed here.

## 3. Prepositions as a window into elementary relational concepts

The originating observation is that English prepositions provide a remarkably productive vocabulary for expressing relationships. A traditional classroom illustration describes prepositions in terms of the relationships a rabbit can have to a hill: on, under, above, beside, around, through, toward, away from, and so forth. This is a heuristic rather than a grammatical definition, but it suggests an approach to discovering relational structure.

Consider the compound preposition *out of*:

| Phenomenon | Relational expression | Reference phenomenon |
|---|---|---|
| An idea | comes out of | a mind |
| A baby | comes out of | its mother |
| A plant | grows out of | a seed |
| A river | flows out of | a lake |
| A conclusion | arises from | premises |
| Light | emanates from | a star |

These examples involve different physical or abstract phenomena and different lexical predicates. Nevertheless, they exhibit a candidate shared relational concept: emergence or origin. The particular senses of origin, production, derivation, and physical departure are not necessarily identical; their common structure is a matter to investigate.

The observation suggests two complementary directions of analogy discovery:

1. Given two pairs or structures, discover the relationship they share.
2. Given a relational concept, discover different phenomena that instantiate it and thereby construct possible analogies.

The second approach could eventually support systematic corpus construction and cross-domain analogical discovery rather than relying exclusively on collecting pre-existing analogies.

### 3.1 Spatial and abstract relationships

| Prepositional expression | Physical example | Abstract or cross-domain example |
|---|---|---|
| Within | A seed within a fruit | A proposition within a theory |
| Through | Water flowing through a pipe | Information transmitted through a network |
| Between | A bridge between islands | An intermediary between parties |
| From | A branch growing from a trunk | A conclusion derived from premises |
| Into | Water changing into steam | Data transformed into a representation |
| Above | One point above another | One value above a threshold |
| Under | A body under a load | An organization under an authority |
| Against | A barrier against a force | An argument against a proposition |

These are candidates for analysis, not a vetted corpus. Shared prepositions alone do not establish sound analogies. Their meanings may vary, and an apparent correspondence may be too general to be informative.

### 3.2 Words versus relational concepts

The hypothesis concerns underlying semantic relationships, not English word forms as such. A single preposition can express multiple senses, and a single relational concept can be realized through different prepositions, verbs, nouns, adjectives, morphology, or implicit relations.

For example, *above* may concern physical elevation, numerical magnitude, hierarchical authority, or relative quality. Conversely, an origin relationship may be expressed by *from*, *out of*, *arises*, *originates*, or a construction in which the relation is implicit.

English is the initial language of investigation. No assumption is made that all languages encode these concepts using prepositions. Cross-linguistic investigation, including languages that employ postpositions, case morphology, or other constructions, is a valuable but deferred research direction.

## 4. Lexical predicates and compound relational expressions

Prepositions frequently occur with words whose lexical meanings characterize or constrain the relationship being expressed. Consider *opposition to*, *flows from*, *depends upon*, *similar to*, *transformed into*, and *proportional to*.

There is no single established grammatical category that encompasses all the accompanying words. Depending on the construction, they may be verbs, relational nouns, or adjectives. Relevant established terms include **head**, **prepositional complement**, **adjunct**, **lexical selection**, and **semantic valency**. In *opposition to the hill*, *opposition* is a nominal head and the prepositional phrase expresses its complement. In *water flows from the pipe*, *flows* is a verbal head and the phrase identifies the source of motion; the precise complement/adjunct analysis may depend on the grammatical framework.

For this research, two provisional working terms are useful:

- **Elementary relational concept:** a candidate relatively general semantic relation, such as origin, containment, direction, ordering, or passage.
- **Compound relational expression:** a linguistic expression that combines a general relational concept with more specific lexical meaning, such as *flows through*, *occurs through*, or *is transmitted through*.

These terms are proposed for investigation, not presented as established linguistic classifications.

| Lexical predicate | Preposition | Compound relational expression |
|---|---|---|
| flows | through | flows through |
| extends | through | extends through |
| occurs | through | occurs through |
| travels | through | travels through |
| emerges | from | emerges from |
| depends | upon | depends upon |
| is proportional | to | is proportional to |

One possibility is that the prepositional component supplies a more general relational structure while the accompanying lexical predicate contributes semantic specificity. This division is not universal: predicates can themselves encode path, direction, causation, or other relations, and some prepositions contribute little independent meaning in particular constructions. The task is to discover when decomposition is justified, not to mechanically divide every expression into two parts.

The analogy *author : book :: composer : symphony* illustrates how relations survive grammatical variation. A book is by an author; an author writes a book; a composer creates a symphony. The shared creator–work relationship does not require the same verb or an overt preposition. Recovering that relationship independently of grammatical form connects this investigation to the project's earlier work on semantic normalization.

## 5. Talmy and semantic decomposition

Leonard Talmy's work on lexicalization patterns and motion semantics supplies a complementary linguistic framework. Talmy distinguishes components of motion or location events including Figure, Ground, Motion, and Path, together with associated manner or cause information. Languages can distribute these components differently across lexical and grammatical expressions.

Consider *water flows from the pipe*:

| Semantic component | Expression or interpretation |
|---|---|
| Figure | water |
| Motion and manner | flows |
| Path/source | from |
| Ground | the pipe |

The word *flows* is not merely a generic motion marker; it also contributes information about the character of the motion. The preposition *from* contributes the source-oriented path relation. Other expressions may package these components differently.

Talmy's analysis suggests that semantic structure need not correspond one-to-one with words or parts of speech. It offers a concrete starting point for investigating the internal semantic organization of relational predicates, particularly in the domain of motion. Extending such decomposition to abstract, causal, grammatical, or mathematical relations is a proposed research direction, not a result established by Talmy's motion framework alone.

## 6. Entities, motions, states, and qualities

A further observation is that what we identify as an entity, motion, or state depends partly on the qualities we focus on and the time frame over which we observe them. A river can be understood as a geographically identifiable entity, as moving water, as a state of water level or pressure, or as a system of relationships involving a channel and its surroundings.

A mountain may appear stationary at a human time scale but can be regarded as participating in geological processes over longer periods. Conversely, a hurricane is principally characterized by dynamic motion but can also be identified as an entity with a location, extent, trajectory, and lifespan.

The following linguistic expressions illustrate a related change of perspective:

| Expression | Grammatical presentation |
|---|---|
| Water flows. | Action |
| The flow of water | Nominalized process |
| Water is flowing. | Ongoing process |
| Flowing water | Entity characterized by motion |
| The water is in motion. | State |

These expressions overlap semantically without being interchangeable in every context. They illustrate why grammatical form should not dictate the fundamental categories of the representation.

The provisional umbrella term **phenomenon** may encompass entities, motions, events, processes, and states without requiring that they be mutually exclusive foundational categories. Qualities are selected characteristics of phenomena; relationships can concern the phenomena themselves, their qualities, or other relationships.

This is a representational hypothesis rather than a settled metaphysical claim. The practical question is whether a unified representation can preserve useful distinctions without rigidly partitioning phenomena into classes that depend on observational perspective.

### 6.1 Observational context

The relevant relationship may depend on time scale, spatial scale, a reference frame, a selected quality, or the conditions of observation. For example, a quantity may be higher than another only relative to a specified scale; a process may be before another only relative to a temporal reference point.

A candidate analogy may therefore require more than two explicitly named participants. It may involve implicit reference points, conditions, and aspects of phenomena. The representation should be able to retain such information when supplied or justified, without inventing it for every source record.

## 7. Testing the hypothesis against grammatical analogies

The analogy *walk : walked :: sing : sang* was proposed as an important test case. The initial suggestion was that its hidden prepositional relationship might be temporal: *after* or *before*. A refinement is necessary: the uninflected forms *walk* and *sing* do not themselves denote events that necessarily precede the events denoted by their past-tense counterparts.

Rather, in ordinary finite past-tense use, an event is situated before a relevant temporal reference point. The two word pairs share a morphological relationship whose semantic contribution often concerns temporal location. A representation of the analogy might therefore distinguish the morphological transformation from its temporal interpretation.

(Notice that in the sentence *he walked past the barn*, there are two relationships—one spatial, expressed by the preposition *past*, and one temporal, relative to the present, expressed by the verb ending *-ed*.)

Other candidate cases include:

| Analogy | Candidate relational concept or interpretation |
|---|---|
| walk : walked :: sing : sang | Temporal precedence relative to a reference point; past-tense morphology |
| long : longer :: dark : darker | Ordering or increase along a quality scale |
| long : longest :: dark : darkest | Maximal degree relative to a comparison class |
| dog : dogs :: book : books | Grammatical number; multiplicity |
| do : undo :: tie : untie | Reversal or removal of a prior condition |
| hot : cold :: light : dark | Opposition on a relevant dimension |

These examples reveal both the promise and the limits of a preposition-centered investigation. The expression *opposite of* uses a preposition, but *opposite* contributes the decisive semantic content. It would be circular to count a relation as successfully decomposed merely because an English paraphrase includes *of* or *to*.

The hypothesis must explain what the candidate elementary concept contributes and what remains unexplained. Morphological, taxonomic, synonymic, antonymic, causal, and arbitrary conventional relationships should be included as challenging cases rather than excluded to protect the hypothesis.

## 8. Complex relational systems: hydraulic and electrical dynamics

The hydraulic–electrical analogy is especially valuable because it involves a coordinated system of correspondences rather than merely a four-term proportional expression.

| Hydraulic system | Electrical system | Candidate shared relational concept |
|---|---|---|
| Higher hydraulic head at one point | Higher electric potential at one point | Above; relative magnitude |
| Difference between two hydraulic heads | Voltage between two points | Between; differential |
| Water flowing from higher to lower head | Conventional current through a passive resistor from higher to lower potential | From … to; direction |
| Water flowing through a pipe | Current through a conductor | Through; passage |
| Pressure difference across a restriction | Potential difference across a resistor | Across; differential |
| Water driven by a pump | Current driven by a voltage source | By; causation |
| Resistance to water flow | Resistance to electric current | To/against; opposition |

These are structural correspondences under appropriate physical conditions, not literal equivalences. Elevation is one contributor to hydraulic head; voltage is a difference in electric potential. For a linear hydraulic resistance and an ohmic electrical resistance, respectively, the idealized equations are:

```text
Q = ΔP / R_h
I = ΔV / R_e
```

Here Q denotes volumetric flow rate, ΔP the pressure drop, R_h hydraulic resistance, I current, ΔV potential difference, and R_e electrical resistance. A pressure-based hydraulic formulation assumes conditions in which the selected pressure difference is the appropriate driving quantity. Not all fluid systems exhibit a linear resistance law.

Both equations express a common quantitative structure: flow increases in proportion to the driving difference and decreases as resistance increases, holding other relevant quantities fixed. The analogy depends not simply on isolated pairings but on how the associated relations fit together. This illustrates Gentner's systematicity principle and motivates investigating whether the individual relations can be further decomposed.

A provisional hierarchy of relational organization is:

1. Elementary relational concepts: origin, direction, passage, ordering, difference, containment.
2. Compound relational expressions: flows from, passes through, is proportional to, is inversely proportional to.
3. Relational assertions: flow through a restriction depends on the driving difference and resistance.
4. Relational systems: interconnected assertions involving corresponding participants and higher-order relations.
5. Analogical correspondences: mappings between selected elements and relations of two systems.

The hypothesis is that increasingly elaborate analogies can be constructed from combinations of a comparatively small vocabulary of relations. Whether that vocabulary can be finite, sufficiently expressive, and useful in practice remains open.

## 9. Implications for a relational database representation

The engineering objective is to represent analogy material independently of the formats in which existing benchmark questions happen to be expressed. A question about an analogy is not the analogy itself.

Two levels of representation must remain distinct:

- **What a source asserts:** a benchmark, author, or other source claims that two expressions, situations, or systems are analogous.
- **What makes the correspondence analogous:** an explicit account of the shared relationships, structural mappings, and relevant conditions.

The first must be representable even when the second is unavailable, uncertain, or disputed. Extracting a benchmark's supplied answer must not be mistaken for endorsing its correctness.

The following are conceptual information categories, not proposed physical tables:

| Category | Potential content |
|---|---|
| Phenomena | Entities, motions, states, events, processes, abstract concepts |
| Qualities | Selected measurable or descriptive aspects of phenomena |
| Relational concepts | Candidate elementary or more specific semantic relationships |
| Relational assertions | Instantiated predicates with ordered arguments or semantic roles |
| Context | Reference points, observation scales, conditions, temporal or spatial frames |
| Relational systems | Collections of interconnected assertions, including higher-order relations |
| Correspondences | Mappings between phenomena, assertions, or systems |
| Provenance and claims | Sources, supplied answers, interpretations, evidence, and competing judgments |
| Questions and tasks | Particular ways of presenting or testing an analogy |

(Note that if analogies capture instantiations of relationships, then a *relational* database ought to be able to play at least some role in cataloguing them.)

A simple illustrative representation might include the assertions `EMERGES_FROM(idea, mind)` and `EMERGES_FROM(baby, mother)`, together with a claim that they share a relevant structural correspondence. A richer representation could connect different but related predicates, such as `FLOWS_FROM` and `DERIVED_FROM`, without treating them as identical.

The design should investigate support for arbitrary predicate arity (allowing predicates to take any number of arguments), argument roles and direction, assertions that refer to other assertions, and mappings involving multiple interdependent relations. It should preserve original wording and alternative interpretations. A single canonical identifier for every purported analogy should not be assumed feasible before criteria of identity have been explored.

The existing `analogy_gold` import architecture already provides a neutral foundation through four tables: `import_source`, `import_dataset`, `import_file`, and `import_record`. These preserve source records independently of their future normalized representations. The initial benchmark import contains 9,723 question records and 496 SCAN supporting records, according to the implementation report. This material can eventually support empirical analysis of the proposed representation.

Benchmark reference material and development material may undergo different subsequent workflows. Their original records nevertheless require the same fidelity of preservation. The normalized representation should support comparison without silently correcting benchmarks or requiring all source claims to be vetted before they can be recorded.

## 10. Research hypotheses and open questions

The following hypotheses are provisional and should be tested rather than imposed on the data.

| Hypothesis | Possible investigation |
|---|---|
| H1. Many analogical relations admit decomposition into elementary relational concepts suggested by English prepositions. | Annotate diverse analogies and examine coverage, ambiguity, and counterexamples. |
| H2. Elementary concepts survive lexical and grammatical variation. | Compare active/passive, nominalized, prepositional, and other paraphrased constructions. |
| H3. Compound relational expressions can be characterized by combinations of general concepts and lexical specificity. | Compare decompositions of predicates such as emergence, transmission, penetration, and transformation. |
| H4. Complex analogies arise through interconnected systems of comparatively elementary relationships. | Analyze explicit domain mappings, including SCAN and hydraulic–electrical examples. |
| H5. Entity, motion, state, and process distinctions can often be represented as differing perspectives on phenomena. | Analyze nominalization, dynamic systems, temporal scales, and changing observation conditions. |
| H6. Relation-first generation can produce useful analogies across otherwise dissimilar domains. | Generate candidates from selected concepts and independently assess their validity and specificity. |
| H7. Explicit elementary-relational representations can support computational analogy discovery. | Compare retrieval or mapping methods against lexical and undecomposed predicate baselines. |

Important open questions include:

- Is there a relatively small vocabulary of elementary concepts, and what criteria establish that a concept is elementary rather than merely general?
- Can the same concept be recognized independently of English lexical forms? How should polysemy and multiple plausible decompositions be handled?
- What information is lost when a specific predicate is reduced to a broader relation? When are two distinct predicates analogous rather than synonymous?
- Which relations resist decomposition into preposition-like concepts? Are additional primitives needed for causation, negation, modality, quantification, identity, or conventional relations?
- How should implicit participants, reference points, time scales, and conditions be represented?
- What distinguishes a meaningful analogy from a superficial match of broadly applicable relations?
- How can systematicity, argument alignment, and higher-order dependencies be represented and measured?
- Can independently working annotators agree on proposed decompositions and mappings?
- What is the relationship between a source-supplied claim, a normalized assertion, and an independently validated analogy?
- Does a decomposition improve model behavior, or merely make a human-readable description more elaborate?

## 11. Proposed future investigation

A reasonable sequence would be to study relevant linguistic and analogy literature, sample actual imported records across materially different analogy forms, and develop a provisional annotation vocabulary. Annotators could then attempt decompositions while recording unresolved cases and alternative interpretations. A useful analysis should include hard cases and negative examples, not merely illustrations that fit the emerging theory.

Subsequent experiments could compare relational coverage, annotation agreement, cross-domain retrieval, and analogy recognition using explicit decompositions versus simpler baselines. Candidate relations should be evaluated by whether they retain meaningful distinctions, generalize across linguistic forms, and support useful correspondences. Database design should follow this empirical work rather than prematurely encode a theoretical conclusion.

An expanded literature review should investigate spatial semantics, lexicalization patterns, semantic primitives, conceptual metaphor, event semantics, and computational structure mapping. The originality and scope of the present hypothesis cannot be established from the limited references considered so far.

## 12. Relationship to the immediate training corpus

The theoretical and engineering questions above need not be resolved before constructing the initial analogy training corpus. The immediate project can employ a simple, explicitly provisional representation of candidate analogies and training examples, with traceable provenance, quality assessment, benchmark overlap checks, and reproducible dataset releases.

The existing import infrastructure and earlier candidate-generation and vetting procedures may provide useful technical foundations. There is no need to resurrect the obsolete database architecture or commit to a permanent semantic ontology to complete the immediate experiment.

The resulting corpus and experimental observations may themselves become evidence for the longer-term investigation. The two lines of work should be kept intellectually connected but operationally separable.

## 13. Summary

Gentner's structure-mapping theory provides a foundation for understanding analogy as correspondence between relational structures. The present hypothesis asks whether those structures can themselves be analyzed into comparatively elementary relational concepts, for which English prepositions offer a productive starting point. Lexical predicates may combine or specify these concepts; phenomena may be characterized as entities, motions, states, or processes depending partly on observational focus and temporal scale.

The long-term objective is to investigate whether these ideas support a generalized computational representation of analogy and, ultimately, the systematic discovery of correspondences across domains. The proposal remains exploratory. Its value will depend on its ability to account for difficult cases, preserve semantic distinctions, and support empirical computational work.

## References and starting points

- Gentner, D. (1983). Structure-mapping: A theoretical framework for analogy. *Cognitive Science, 7*(2), 155–170. https://doi.org/10.1207/s15516709cog0702_3
- Loewenstein, J., & Gentner, D. (2005). Relational language and the development of relational mapping. *Cognitive Psychology, 50*(4), 315–353. https://doi.org/10.1016/j.cogpsych.2004.09.004
- Talmy, L. (2000). *Toward a Cognitive Semantics, Volume II: Typology and Process in Concept Structuring*. MIT Press. See the author's overview of motion typology: https://www.acsu.buffalo.edu/~talmy/talmyweb/Recent/overview.html

**Source note:** This memorandum synthesizes the project discussion of November 25–26, 2026. The examples and proposed hypotheses are working research material, not a report of completed empirical findings. The references above provide selected theoretical grounding; this is not a comprehensive literature review or a claim of novelty.
