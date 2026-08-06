"""
Matching names as structures rather than strings.

No amount of phonetic cleverness gets you from "S. Ravi" to "Sundar Ravi", or
from "Kumar S." to "S. Kumar". Both spellings are already perfect. The problem
is shape, and shape is where Indian identity records fall apart:

    Token permutation     Kumar S.              vs  S. Kumar
    Initial expansion     S. Ravi               vs  Sundar Ravi
    Honorific noise       Dr. Priya Menon       vs  Priya Menon
    Relational particles  Mohammed bin Rashid   vs  Mohammed Rashid
    Token count mismatch  Suresh                vs  Suresh Kumar

The first two are the expensive ones in practice. A citizen registered as
"S. Ravi" with Aadhaar and "Sundar Ravi" with the tax office gets to resolve
that by affidavit, in person, because two databases could not agree that an
initial expands.

So: parse into tokens, throw out the noise, then pair the two token sets by
optimal assignment instead of by position. Word order ends up carrying no
weight at all, which is the correct answer for a naming system where the same
person's tokens land in whatever order each form asked for them.
"""

from __future__ import annotations

import re
from functools import lru_cache
from itertools import permutations
from typing import NamedTuple

from indicfuzz.distance import word_similarity
from indicfuzz.romanization_maps import (
    ABBREVIATIONS,
    HONORIFICS,
    RELATIONAL_PARTICLES,
)
from indicfuzz.tokenizer import tokenize

# Splits on whitespace and the punctuation that separates name tokens, while
# keeping "s/o" intact so it can be recognized as a relational particle.
_SPLIT_RE = re.compile(r"[\s.,;:_]+|(?<![a-z])/(?![a-z])", re.IGNORECASE)
_SLASH_FORM_RE = re.compile(r"^[sdw]/o$", re.IGNORECASE)

# Weight of an initial relative to a full word. An initial carries real but
# much weaker evidence: many names share a first letter.
_INITIAL_WEIGHT = 0.35
_WORD_WEIGHT = 1.0

# Score awarded when an initial is consistent with a full word. Below 1.0
# because consistency is not identity. "S." matches Sundar, Suresh and
# Sreekumar equally well.
_INITIAL_MATCH_SCORE = 0.90

# Unmatched tokens are penalized at half weight. Indian records routinely
# carry a surname, a house name or a father's name in one database and not in
# another, so a missing token is weak evidence of a different person.
_UNMATCHED_PENALTY = 0.50

# Brute-force assignment is exact and fast for realistic token counts; beyond
# this we fall back to greedy.
_EXACT_ASSIGNMENT_LIMIT = 7


class NameToken(NamedTuple):
    """One token of a parsed name."""

    text: str
    is_initial: bool

    @property
    def weight(self) -> float:
        return _INITIAL_WEIGHT if self.is_initial else _WORD_WEIGHT


@lru_cache(maxsize=16384)
def _parse_name_cached(name: str) -> tuple[NameToken, ...]:
    """Parse and memoize. Indexed names are re-parsed on every query, so this
    is the difference between parsing a corpus once and parsing it per lookup.
    """
    return tuple(_parse_name(name))


def parse_name(name: str) -> list[NameToken]:
    """Split a name into tokens, dropping noise and expanding abbreviations.

    Examples:
        >>> [t.text for t in parse_name("Dr. Mohd. Rasheed K.P.")]
        ['mohammed', 'rasheed', 'k', 'p']
        >>> [t.text for t in parse_name("Mohammed bin Rashid")]
        ['mohammed', 'rashid']
    """
    return list(_parse_name_cached(name))


def _parse_name(name: str) -> list[NameToken]:
    tokens: list[NameToken] = []

    for raw in _SPLIT_RE.split(name.strip()):
        word = raw.strip().lower()
        if not word:
            continue
        if _SLASH_FORM_RE.match(word):
            continue
        if word in HONORIFICS or word in RELATIONAL_PARTICLES:
            continue

        word = ABBREVIATIONS.get(word, word)

        # A lone letter is an initial. Latin only: a single Indic character is
        # a full syllable, not an abbreviation.
        is_initial = len(word) == 1 and word.isascii() and word.isalpha()
        if len(word) == 1 and not is_initial:
            tokens.append(NameToken(word, False))
            continue
        if not any(ch.isalpha() for ch in word):
            continue

        tokens.append(NameToken(word, is_initial))

    return tokens


def _first_phoneme(word: str) -> str | None:
    """The opening sound of a word, vowel or consonant."""
    tokens = tokenize(word)
    return tokens[0].label if tokens else None


def token_score(token_a: NameToken, token_b: NameToken) -> float:
    """Similarity of two name tokens, in [0.0, 1.0]."""
    if token_a.is_initial and token_b.is_initial:
        return 1.0 if token_a.text == token_b.text else 0.0

    if token_a.is_initial or token_b.is_initial:
        initial, word = (
            (token_a, token_b) if token_a.is_initial else (token_b, token_a)
        )
        # An initial is consistent with a word when their opening phonemes
        # agree, so "K." matches "Kunhabdulla". "C." matches it too,
        # because both letters open on KA.
        first_initial = _first_phoneme(initial.text)
        first_word = _first_phoneme(word.text)
        if first_initial is not None and first_initial == first_word:
            return _INITIAL_MATCH_SCORE
        return 0.0

    if token_a.text == token_b.text:
        return 1.0
    return word_similarity(token_a.text, token_b.text)


def _score_matrix(
    tokens_a: list[NameToken], tokens_b: list[NameToken]
) -> list[list[float]]:
    return [[token_score(a, b) for b in tokens_b] for a in tokens_a]


def _best_assignment(matrix: list[list[float]]) -> list[tuple[int, int]]:
    """Pair up rows and columns to maximize total score.

    Exact by brute force for realistic name lengths, greedy beyond that.
    """
    rows, cols = len(matrix), len(matrix[0]) if matrix else 0
    if rows == 0 or cols == 0:
        return []

    if min(rows, cols) <= _EXACT_ASSIGNMENT_LIMIT and max(rows, cols) <= _EXACT_ASSIGNMENT_LIMIT:
        transposed = rows > cols
        grid = (
            [[matrix[r][c] for r in range(rows)] for c in range(cols)]
            if transposed else matrix
        )
        n_small, n_large = len(grid), len(grid[0])

        best_total = -1.0
        best_pairs: list[tuple[int, int]] = []
        for choice in permutations(range(n_large), n_small):
            total = sum(grid[i][choice[i]] for i in range(n_small))
            if total > best_total:
                best_total = total
                best_pairs = [(i, choice[i]) for i in range(n_small)]

        if transposed:
            return [(c, r) for r, c in best_pairs]
        return best_pairs

    # Greedy: repeatedly take the highest remaining cell.
    cells = sorted(
        ((matrix[r][c], r, c) for r in range(rows) for c in range(cols)),
        reverse=True,
    )
    used_rows: set[int] = set()
    used_cols: set[int] = set()
    pairs: list[tuple[int, int]] = []
    for _score, r, c in cells:
        if r in used_rows or c in used_cols:
            continue
        used_rows.add(r)
        used_cols.add(c)
        pairs.append((r, c))
    return pairs


def name_similarity(name_a: str, name_b: str) -> float:
    """Similarity of two full names, in [0.0, 1.0].

    Word order is irrelevant; initials match compatible words; honorifics and
    relational particles are ignored; a token present in only one name is
    penalized at half weight.

    Examples:
        >>> round(name_similarity("Kumar S.", "S. Kumar"), 2)
        1.0
        >>> round(name_similarity("Mohammed bin Rashid", "Mohd. Rasheed"), 2)
        1.0
    """
    tokens_a = parse_name(name_a)
    tokens_b = parse_name(name_b)

    if not tokens_a and not tokens_b:
        return 1.0
    if not tokens_a or not tokens_b:
        return 0.0

    matrix = _score_matrix(tokens_a, tokens_b)
    pairs = _best_assignment(matrix)

    matched_numerator = 0.0
    matched_weight = 0.0
    used_a: set[int] = set()
    used_b: set[int] = set()

    for row, col in pairs:
        score = matrix[row][col]
        # A pairing this poor is not evidence of anything; treat both tokens
        # as unmatched rather than letting a bad pair drag the mean up.
        if score < 0.30:
            continue
        weight = tokens_a[row].weight + tokens_b[col].weight
        matched_numerator += score * weight
        matched_weight += weight
        used_a.add(row)
        used_b.add(col)

    unmatched_weight = (
        sum(t.weight for i, t in enumerate(tokens_a) if i not in used_a)
        + sum(t.weight for j, t in enumerate(tokens_b) if j not in used_b)
    )

    denominator = matched_weight + _UNMATCHED_PENALTY * unmatched_weight
    if denominator <= 0.0:
        return 0.0

    return max(0.0, min(1.0, matched_numerator / denominator))
