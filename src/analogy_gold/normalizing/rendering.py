"""How an expression is written as one text.

An expression supplied as separate terms is stored as one text, with the
terms joined by " : ". Inside that text only, a term that could be mistaken
for the joining is marked:

- a backslash in a term is written as two backslashes;
- a colon with a space, or the beginning or end of the term, on each side is
  written with a backslash before it.

With these two marks, two sequences of terms give the same text only if they
are the same sequence. The terms themselves are kept unmarked, exactly as
supplied.

A sentence, a narrative or a single term is its own text, exactly as supplied.
It is never marked and has no separate terms.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence

SEPARATOR = " : "

# A colon that does not touch a visible character on either side.
_LONE_COLON = re.compile(r"(?<!\S):(?!\S)")


@dataclass(frozen=True)
class Expression:
    """One text that stands on one side of an analogy.

    `terms` is the sequence the source supplied, or None where the source
    supplied the text whole.
    """

    content: str
    terms: tuple[str, ...] | None = None


def _marked(term: str) -> str:
    return _LONE_COLON.sub(r"\\:", term.replace("\\", "\\\\"))


def render_terms(terms: Sequence[str]) -> str:
    """The one text that stands for a sequence of two or more terms."""
    return SEPARATOR.join(_marked(term) for term in terms)


def expression_from_terms(terms: Sequence[str]) -> Expression:
    """The expression a source supplies as separate terms.

    A single term is stored like any other whole text, without term rows.
    """
    if not terms:
        raise ValueError("an expression needs at least one term")
    if len(terms) == 1:
        return Expression(terms[0], None)
    return Expression(render_terms(terms), tuple(terms))


def expression_from_text(text: str) -> Expression:
    """The expression a source supplies as one text: exactly that text."""
    return Expression(text, None)
