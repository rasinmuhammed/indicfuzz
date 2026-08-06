"""
Phonetic-aware tokenizer for romanized Indic names.

This module splits a romanized string into a sequence of phonetic tokens
(consonant clusters and vowels), rather than individual characters.

WHY THIS MATTERS:
    The string "Kunhabdulla" should NOT be split as:
        ['K', 'u', 'n', 'h', 'a', 'b', 'd', 'u', 'l', 'l', 'a']

    It should be split as:
        [('k', C), ('u', V), ('nh', C), ('a', V), ('b', C),
         ('d', C), ('u', V), ('ll', C), ('a', V)]

    Where C = consonant token, V = vowel token.

    This way, 'nh' is ONE token that maps to the palatal nasal ഞ,
    and 'll' is ONE token that maps to the retroflex lateral ള.

ALGORITHM:
    Greedy longest-match from a sorted pattern list.
    We try the longest patterns first: 'ksh' before 'ks' before 'k'.
    This prevents mis-splits like 'sh' being consumed before 'ksh'.
"""

from __future__ import annotations

from enum import Enum, auto
from typing import NamedTuple

from indicfuzz.romanization_maps import CONSONANT_MAP, VOWEL_MAP


class TokenType(Enum):
    """Classification of a phonetic token."""
    CONSONANT = auto()
    VOWEL = auto()
    UNKNOWN = auto()


class PhoneticToken(NamedTuple):
    """A single phonetic token extracted from a romanized string.

    Attributes:
        text: The original romanized text (e.g., 'nh', 'ee', 'k').
        token_type: Whether this is a consonant, vowel, or unknown.
        label: Canonical phoneme label (e.g., 'NYA', 'II', 'KA') or None.
        position: Character offset in the original string.
    """
    text: str
    token_type: TokenType
    label: str | None
    position: int


# ---------------------------------------------------------------------------
# Build sorted pattern lists for greedy matching
# ---------------------------------------------------------------------------
# We need longest-first ordering so 'ksh' is tried before 'ks' before 'k',
# and 'sh' is tried before 's', and 'nh' before 'n'.

def _build_sorted_patterns(
    mapping: dict[str, str],
) -> list[tuple[str, str]]:
    """Build a list of (pattern, label) sorted by pattern length descending.

    This ensures greedy longest-match: 'ksh' before 'k', 'sh' before 's'.
    """
    items = list(mapping.items())
    items.sort(key=lambda x: len(x[0]), reverse=True)
    return items


_CONSONANT_PATTERNS = _build_sorted_patterns(CONSONANT_MAP)
_VOWEL_PATTERNS = _build_sorted_patterns(VOWEL_MAP)

# Combine all patterns for the main tokenizer, consonants first
_ALL_PATTERNS: list[tuple[str, str, TokenType]] = []
for pattern, label in _CONSONANT_PATTERNS:
    _ALL_PATTERNS.append((pattern, label, TokenType.CONSONANT))
for pattern, label in _VOWEL_PATTERNS:
    _ALL_PATTERNS.append((pattern, label, TokenType.VOWEL))

# Sort by length descending for greedy matching
_ALL_PATTERNS.sort(key=lambda x: len(x[0]), reverse=True)


# ---------------------------------------------------------------------------
# Main Tokenizer
# ---------------------------------------------------------------------------

def tokenize(text: str) -> list[PhoneticToken]:
    """Split a romanized string into phonetic tokens.

    Uses greedy longest-match to identify multi-character phonetic units
    like 'ksh', 'nh', 'ch', 'sh', 'ee', 'oo' before falling back to
    single characters.

    Args:
        text: A romanized string (e.g., 'Kunhabdulla', 'Lakshmi').

    Returns:
        List of PhoneticToken objects, each representing one sound.

    Examples:
        >>> tokens = tokenize('Kunhabdulla')
        >>> [(t.text, t.token_type.name) for t in tokens]
        [('k', 'CONSONANT'), ('u', 'VOWEL'), ('nh', 'CONSONANT'),
         ('a', 'VOWEL'), ('b', 'CONSONANT'), ('d', 'CONSONANT'),
         ('u', 'VOWEL'), ('ll', 'CONSONANT'), ('a', 'VOWEL')]
    """
    tokens: list[PhoneticToken] = []
    lowered = text.lower()
    i = 0
    length = len(lowered)

    while i < length:
        char = lowered[i]

        # Skip non-alphabetic characters (spaces, dots, hyphens)
        if not char.isalpha():
            i += 1
            continue

        # Try greedy longest-match against all patterns
        matched = False
        for pattern, label, token_type in _ALL_PATTERNS:
            plen = len(pattern)
            if i + plen <= length and lowered[i:i + plen] == pattern:
                tokens.append(PhoneticToken(
                    text=pattern,
                    token_type=token_type,
                    label=label,
                    position=i,
                ))
                i += plen
                matched = True
                break

        if not matched:
            # Unknown character — include it but mark as unknown
            tokens.append(PhoneticToken(
                text=char,
                token_type=TokenType.UNKNOWN,
                label=None,
                position=i,
            ))
            i += 1

    return tokens


def tokenize_to_labels(text: str) -> list[str]:
    """Convenience: tokenize and return just the phoneme labels.

    Filters out unknown tokens. Useful for quick comparison.

    Args:
        text: Romanized string.

    Returns:
        List of phoneme labels (e.g., ['KA', 'U', 'NYA', 'A', ...]).
    """
    return [t.label for t in tokenize(text) if t.label is not None]


def tokenize_consonants_only(text: str) -> list[str]:
    """Tokenize and return only consonant labels.

    Vowels are more variable in spelling than consonants, so for
    rough matching, comparing consonant skeletons is very effective.

    Args:
        text: Romanized string.

    Returns:
        List of consonant phoneme labels.

    Examples:
        >>> tokenize_consonants_only('Kunhabdulla')
        ['KA', 'NYA', 'BA', 'DDA', 'LLA']
        >>> tokenize_consonants_only('Kunjabdulla')
        ['KA', 'NYA', 'BA', 'DDA', 'LLA']
        # Identical! The 'nh'/'nj' difference is resolved.
    """
    return [
        t.label for t in tokenize(text)
        if t.token_type == TokenType.CONSONANT and t.label is not None
    ]
