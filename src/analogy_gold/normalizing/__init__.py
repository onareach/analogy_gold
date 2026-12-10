"""Stage 2: express imported material in the common form of the analogy repository.

    rendering.py    how an expression supplied as terms is written as one text
    layouts.py      what each imported record layout says: questions, mappings,
                    and the classifications and relation annotations a source supplies
    source_information.py   the configuration that names the classification schemes
                    and documents the relation labels
    normalizer.py   the normalization procedure
    linking.py      associating questions with the mappings they were computed from
    verify.py       an independent comparison of the analogy tables with the imported records
"""

from analogy_gold.normalizing.layouts import LayoutError
from analogy_gold.normalizing.linking import LinkReport
from analogy_gold.normalizing.normalizer import (
    INFORMATION_ADDED,
    NO_PROCEDURE,
    FileOutcome,
    NormalizationFailure,
    NormalizationReport,
    normalize,
)
from analogy_gold.normalizing.rendering import Expression, expression_from_terms, expression_from_text, render_terms
from analogy_gold.normalizing.source_information import (
    SourceInformation,
    SourceInformationError,
    load_source_information,
    parse_source_information,
)
from analogy_gold.normalizing.verify import Check, VerificationReport, verify_normalization

__all__ = [
    "INFORMATION_ADDED",
    "NO_PROCEDURE",
    "Check",
    "Expression",
    "FileOutcome",
    "LayoutError",
    "LinkReport",
    "NormalizationFailure",
    "NormalizationReport",
    "SourceInformation",
    "SourceInformationError",
    "VerificationReport",
    "expression_from_terms",
    "expression_from_text",
    "load_source_information",
    "normalize",
    "parse_source_information",
    "render_terms",
    "verify_normalization",
]
