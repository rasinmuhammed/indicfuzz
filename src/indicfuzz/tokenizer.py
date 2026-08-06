"""
Turning names into sounds.

Romanized input and native-script input come out of here as the same thing: a
flat list of :class:`Token`. That is the entire trick behind cross-script
matching. "കുഞ്ഞബ്ദുള്ള" and "Kunhabdulla" reduce to an identical phoneme
sequence, so they score 1.0 without any transliteration step in between.

Worth recording how badly the previous version handled this, because the
failure was invisible. It read Latin only. Malayalam characters fell through to
an UNKNOWN token, the scorer charged 0.9 for every UNKNOWN pair, and the result
was that two byte-identical Malayalam strings scored 0.0 against each other.
An Indic-first library that rated a name as completely unlike itself.
"""

from __future__ import annotations

from enum import Enum, auto
from typing import NamedTuple

from indicfuzz.romanization_maps import (
    CONSONANT_MAP,
    VOWEL_MAP,
    C_PALATAL_FOLLOWERS,
)
from indicfuzz.unicode_data import (
    ANUSVARA_OFFSET,
    CANDRABINDU_OFFSET,
    MALAYALAM_CHILLU,
    NUKTA_OFFSET,
    NUKTA_SHIFTS,
    SCRIPT_BLOCKS,
    VIRAMA_OFFSET,
    VISARGA_OFFSET,
    ZERO_WIDTH,
    detect_script,
    script_for_codepoint,
    tables_for_script,
)


class TokenType(Enum):
    CONSONANT = auto()
    VOWEL = auto()


class Token(NamedTuple):
    """One phoneme extracted from a name.

    Attributes:
        label: Phoneme or vowel label, e.g. ``"NYA"`` or ``"AA"``.
        token_type: Whether this is a consonant or a vowel.
        source: The input substring it came from, for debugging.
    """

    label: str
    token_type: TokenType
    source: str

    @property
    def is_vowel(self) -> bool:
        return self.token_type is TokenType.VOWEL


# ---------------------------------------------------------------------------
# Romanized input
# ---------------------------------------------------------------------------
# Patterns are tried longest-first so "ksh" is consumed before "ks" before
# "k". Ties are broken by putting consonants ahead of vowels, which matters
# only for patterns appearing in both tables.

def _build_patterns() -> list[tuple[str, tuple[str, ...], TokenType]]:
    patterns: list[tuple[str, tuple[str, ...], TokenType]] = []
    for pattern, labels in CONSONANT_MAP.items():
        patterns.append((pattern, labels, TokenType.CONSONANT))
    for pattern, labels in VOWEL_MAP.items():
        patterns.append((pattern, labels, TokenType.VOWEL))
    patterns.sort(key=lambda item: (-len(item[0]), item[0]))
    return patterns


_PATTERNS = _build_patterns()

# Bucketing by first character turns the scan from "try all ~100 patterns"
# into "try the handful starting with this letter".
_PATTERNS_BY_HEAD: dict[str, list[tuple[str, tuple[str, ...], TokenType]]] = {}
for _pattern, _labels, _type in _PATTERNS:
    _PATTERNS_BY_HEAD.setdefault(_pattern[0], []).append((_pattern, _labels, _type))

# A label is a vowel if it came from the vowel table; clusters like "qu" mix
# both, so classification is per-label rather than per-pattern.
_VOWEL_LABELS = frozenset(
    label for labels in VOWEL_MAP.values() for label in labels
)


def _classify(label: str, pattern_type: TokenType) -> TokenType:
    if label in _VOWEL_LABELS:
        return TokenType.VOWEL
    return pattern_type


def tokenize_latin(text: str) -> list[Token]:
    """Tokenize a romanized string into phonemes."""
    tokens: list[Token] = []
    lowered = text.lower()
    length = len(lowered)
    i = 0

    while i < length:
        char = lowered[i]
        if not char.isalpha():
            i += 1
            continue

        candidates = _PATTERNS_BY_HEAD.get(char)
        if candidates is None:
            i += 1
            continue

        for pattern, labels, pattern_type in candidates:
            end = i + len(pattern)
            if end > length or lowered[i:end] != pattern:
                continue

            # 'c' is velar by default but palatal before a front vowel, the
            # same rule English orthography uses: Calicut vs Cetan.
            if pattern == "c":
                nxt = lowered[end] if end < length else ""
                labels = ("CA",) if nxt in C_PALATAL_FOLLOWERS else ("KA",)

            for label in labels:
                tokens.append(Token(label, _classify(label, pattern_type), pattern))
            i = end
            break
        else:
            # Unrecognized letter. Skipping rather than emitting a wildcard
            # keeps an unmappable character from dominating the alignment.
            i += 1

    return tokens


# ---------------------------------------------------------------------------
# Native script input
# ---------------------------------------------------------------------------

def tokenize_indic(text: str, script: str) -> list[Token]:
    """Tokenize a native-script string into phonemes.

    Implements the abugida reading rules: a consonant carries an inherent
    'a' unless a virama or a dependent vowel sign follows it, matras replace
    that inherent vowel, and chillu letters carry no vowel at all.
    """
    base = SCRIPT_BLOCKS[script].base
    tables = tables_for_script(script)
    tokens: list[Token] = []

    pending_consonant: str | None = None   # awaiting its vowel
    chars = list(text)
    i = 0

    def flush(vowel: str | None) -> None:
        nonlocal pending_consonant
        if pending_consonant is not None:
            tokens.append(Token(pending_consonant, TokenType.CONSONANT, ""))
            pending_consonant = None
        if vowel is not None:
            tokens.append(Token(vowel, TokenType.VOWEL, ""))

    while i < len(chars):
        code = ord(chars[i])

        if code in ZERO_WIDTH:
            i += 1
            continue

        if script_for_codepoint(code) != script:
            # Mixed-script input: flush and skip. The caller handles routing.
            flush("A" if pending_consonant is not None else None)
            i += 1
            continue

        offset = code - base

        # Nukta retargets the consonant we are already holding.
        if offset == NUKTA_OFFSET:
            if pending_consonant is not None:
                pending_consonant = NUKTA_SHIFTS.get(
                    pending_consonant, pending_consonant
                )
            i += 1
            continue

        # Virama: the held consonant takes no vowel.
        if offset == VIRAMA_OFFSET:
            flush(None)
            i += 1
            continue

        if offset in (ANUSVARA_OFFSET, CANDRABINDU_OFFSET):
            flush("A")
            tokens.append(Token("NA", TokenType.CONSONANT, ""))
            i += 1
            continue

        if offset == VISARGA_OFFSET:
            flush("A")
            tokens.append(Token("HA", TokenType.CONSONANT, ""))
            i += 1
            continue

        if script == "malayalam" and offset in MALAYALAM_CHILLU:
            flush(None)
            tokens.append(Token(MALAYALAM_CHILLU[offset], TokenType.CONSONANT, ""))
            i += 1
            continue

        if offset in tables.matras:
            flush(tables.matras[offset])
            i += 1
            continue

        if offset in tables.consonants:
            # A new consonant means the previous one kept its inherent 'a'.
            flush("A" if pending_consonant is not None else None)
            pending_consonant = tables.consonants[offset]
            i += 1
            continue

        if offset in tables.vowels:
            flush("A" if pending_consonant is not None else None)
            tokens.append(Token(tables.vowels[offset], TokenType.VOWEL, ""))
            i += 1
            continue

        i += 1

    flush("A" if pending_consonant is not None else None)

    # Word-final inherent 'a' is not pronounced in Hindi, Bengali, Gujarati or
    # Punjabi (the schwa-deletion rule), and romanizations reflect that:
    # राम is "Ram", not "Rama". Dropping it aligns native and romanized forms.
    #
    # The rule is blocked for monosyllables, since क is read "ka" and not "k".
    # That is why the guard needs three tokens rather than two: [KA, A] is one
    # syllable and keeps its vowel, while [RA, AA, MA, A] is two and drops it.
    if script in _SCHWA_DELETING and len(tokens) >= 3:
        if tokens[-1].label == "A" and tokens[-1].is_vowel:
            tokens.pop()

    return tokens


_SCHWA_DELETING = frozenset({"devanagari", "bengali", "gujarati", "gurmukhi", "oriya"})


def collapse_geminates(tokens: list[Token]) -> list[Token]:
    """Collapse doubled consonants to a single phoneme.

    Gemination is phonemic in most Indic languages but almost never survives
    romanization intact. ഉള്ള is written "ulla", "ula" and "oolla" freely,
    and Kozhikode/Kozhikkode are the same place. Native script records the
    doubling faithfully, romanization does not, so collapsing on both sides is
    what lets the two align. Without it, ഞ്ഞ decodes to two NYA against the
    single NYA of "nh" and an otherwise perfect cross-script match is lost.
    """
    collapsed: list[Token] = []
    for token in tokens:
        if (
            collapsed
            and not token.is_vowel
            and collapsed[-1].label == token.label
        ):
            continue
        collapsed.append(token)
    return collapsed


def tokenize(text: str, script: str | None = None) -> list[Token]:
    """Tokenize a name in any supported script into phonemes.

    Args:
        text: A name, romanized or in native script.
        script: Optional script hint; detected when omitted.

    Returns:
        A flat list of tokens. Scripts are detected per word, so mixed input
        such as "Rajesh കുമാർ" tokenizes correctly.

    Examples:
        >>> [t.label for t in tokenize("Kunhabdulla")]
        ['KA', 'U', 'NYA', 'A', 'BA', 'DA', 'U', 'LLA', 'A']
        >>> [t.label for t in tokenize("Laxmi")] == [t.label for t in tokenize("Lakshmi")]
        True
    """
    if not text:
        return []

    if script is None:
        script = detect_script(text)

    if script is None or script == "latin":
        # Detection can fail on mixed strings; fall back to per-word routing.
        tokens: list[Token] = []
        for word in text.split():
            word_script = detect_script(word)
            if word_script and word_script != "latin":
                tokens.extend(tokenize_indic(word, word_script))
            else:
                tokens.extend(tokenize_latin(word))
        return collapse_geminates(tokens)

    return collapse_geminates(tokenize_indic(text, script))


def consonant_skeleton(text: str, script: str | None = None) -> list[str]:
    """Return only the consonant labels of a name.

    Vowels vary far more than consonants across romanizations, so the
    consonant skeleton is the more stable signal and is what the blocking
    key is built from.
    """
    return [t.label for t in tokenize(text, script) if not t.is_vowel]
