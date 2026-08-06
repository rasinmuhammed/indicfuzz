"""
Lining up two sequences of sounds and scoring the result.

Levenshtein with the flat substitution cost torn out and replaced by the
confusability numbers from :mod:`indicfuzz.phonology`. Three further changes
were needed before it behaved on real names.

Graduated substitution is the obvious one. "nh" and "nj" both decode to NYA,
so swapping them costs nothing, while "k" for "p" costs nearly everything.

Vowels weigh less. A vowel counts 0.45 against a consonant's 1.0, in both the
cost and the divisor. Indic vowel romanization is close to lawless (Deepak,
Dipak, Deepack) and letting vowels vote equally drowns out the consonants,
which is where the actual identity of the name lives. Get this wrong in the
other direction and Deepak/Dipak scores well, but so does Anil/Sunil.

Cost decays toward the end of the word. Dravidian names take productive
nominative suffixes that no two databases agree on: Ganesh and Ganesan,
Krishna and Krishnan, Sudhakar and Sudhakaran. Same name every time, and the
difference is always at the tail. Meanwhile Anil/Sunil and Naveen/Praveen
differ at the front and are different people. Weighting by position turns that
observation into arithmetic.

A NOTE ON THE DIVISOR, WHICH USED TO BE WRONG

The previous version normalized by ``max_len * 0.6``. That constant has no
relationship to any cost the aligner can actually produce, and the effect was
to squash every score into the 0.6 to 1.0 band, where genuine matches and
total strangers sat on top of each other.

The divisor here is the position-weighted mass of the heavier sequence, which
is precisely what it costs to align that sequence against nothing at all. That
makes 0.0 mean "shares nothing" and 1.0 mean "identical", with the range in
between actually used. Unrelated names now land around 0.1 and the bands come
apart.
"""

from __future__ import annotations

from functools import lru_cache

from indicfuzz.phonology import phoneme_distance, vowel_distance
from indicfuzz.tokenizer import Token, tokenize

# Relative weight of a vowel against a consonant.
_VOWEL_MASS = 0.45
_CONSONANT_MASS = 1.0

# Glides and /h/ are weakly articulated and appear or vanish without changing
# the name: Riaz/Riyaz, Diya/Diyya, Neha/Neaha, Mohammed/Moammed. Charging
# them full consonant weight makes an epenthetic glide look like a different
# name, so they carry roughly half.
_WEAK_CONSONANT_MASS = 0.55
_WEAK_CONSONANTS = frozenset({"YA", "VA", "HA"})

# Deleting or inserting a phoneme costs slightly less than the worst possible
# substitution: names genuinely gain and lose sounds (Krishna/Krishnan), while
# a maximal substitution means a different sound is actually present.
_GAP_FACTOR = 0.90

# A consonant-vowel substitution is structurally wrong, but capping it below
# 1.0 keeps a single spurious insertion from destroying an otherwise good
# alignment.
_TYPE_MISMATCH_COST = 0.95

# Position weighting: full weight at the onset, decaying to a floor. The floor
# is low because Dravidian names take productive nominative suffixes that
# databases record inconsistently. Ganesh/Ganesan, Krishna/Krishnan and
# Sudhakar/Sudhakaran are one name each, and the difference is always final.
_POSITION_DECAY = 0.055
_POSITION_FLOOR = 0.55


def _mass(token: Token) -> float:
    if token.is_vowel:
        return _VOWEL_MASS
    if token.label in _WEAK_CONSONANTS:
        return _WEAK_CONSONANT_MASS
    return _CONSONANT_MASS


def _position_weight(index: int) -> float:
    return max(_POSITION_FLOOR, 1.0 - _POSITION_DECAY * index)


def token_distance(token_a: Token, token_b: Token) -> float:
    """Confusability of two phonemes, in [0.0, 1.0]."""
    if token_a.label == token_b.label:
        return 0.0
    if token_a.is_vowel != token_b.is_vowel:
        return _TYPE_MISMATCH_COST
    if token_a.is_vowel:
        return vowel_distance(token_a.label, token_b.label)
    return phoneme_distance(token_a.label, token_b.label)


def align(tokens_a: list[Token], tokens_b: list[Token]) -> float:
    """Position-weighted edit distance between two phoneme sequences.

    Returns the raw cost. :func:`sequence_similarity` normalizes it.
    """
    m, n = len(tokens_a), len(tokens_b)
    if m == 0:
        return sum(_mass(t) * _GAP_FACTOR * _position_weight(j)
                   for j, t in enumerate(tokens_b))
    if n == 0:
        return sum(_mass(t) * _GAP_FACTOR * _position_weight(i)
                   for i, t in enumerate(tokens_a))

    # Row-wise DP; only the previous row is ever needed.
    previous = [0.0] * (n + 1)
    for j in range(1, n + 1):
        previous[j] = previous[j - 1] + (
            _mass(tokens_b[j - 1]) * _GAP_FACTOR * _position_weight(j - 1)
        )

    current = [0.0] * (n + 1)
    for i in range(1, m + 1):
        token_a = tokens_a[i - 1]
        mass_a = _mass(token_a)
        current[0] = previous[0] + mass_a * _GAP_FACTOR * _position_weight(i - 1)

        for j in range(1, n + 1):
            token_b = tokens_b[j - 1]
            # Position is taken from the further of the two indices, so a
            # difference is weighted by how deep into the name it occurs.
            weight = _position_weight(max(i, j) - 1)
            mass_b = _mass(token_b)

            substitute = previous[j - 1] + (
                token_distance(token_a, token_b)
                * ((mass_a + mass_b) / 2.0)
                * weight
            )
            delete = previous[j] + mass_a * _GAP_FACTOR * weight
            insert = current[j - 1] + mass_b * _GAP_FACTOR * weight

            current[j] = substitute
            if delete < current[j]:
                current[j] = delete
            if insert < current[j]:
                current[j] = insert

        previous, current = current, previous

    return previous[n]


def _weighted_mass(tokens: list[Token]) -> float:
    return sum(_mass(t) * _position_weight(i) for i, t in enumerate(tokens))


def sequence_similarity(tokens_a: list[Token], tokens_b: list[Token]) -> float:
    """Similarity of two phoneme sequences, in [0.0, 1.0]."""
    if not tokens_a and not tokens_b:
        return 1.0
    if not tokens_a or not tokens_b:
        return 0.0

    cost = align(tokens_a, tokens_b)
    normalizer = max(_weighted_mass(tokens_a), _weighted_mass(tokens_b))
    if normalizer <= 0.0:
        return 1.0

    return max(0.0, min(1.0, 1.0 - cost / normalizer))


@lru_cache(maxsize=8192)
def _tokenize_cached(text: str) -> tuple[Token, ...]:
    return tuple(tokenize(text))


def word_similarity(word_a: str, word_b: str) -> float:
    """Phonetic similarity of two single words, in [0.0, 1.0].

    Works across scripts: a Malayalam word and its romanization score 1.0
    when they decode to the same phonemes.

    Examples:
        >>> round(word_similarity("Kunhabdulla", "Kunjabdulla"), 2)
        1.0
        >>> round(word_similarity("Lakshmi", "Laxmi"), 2)
        1.0
    """
    if word_a == word_b:
        return 1.0
    tokens_a = list(_tokenize_cached(word_a))
    tokens_b = list(_tokenize_cached(word_b))
    return sequence_similarity(tokens_a, tokens_b)


def skeleton_similarity(word_a: str, word_b: str) -> float:
    """Similarity of two words' consonant skeletons, ignoring all vowels.

    A coarser, more permissive signal than :func:`word_similarity`. Useful
    when the two spellings disagree about vowels entirely.
    """
    tokens_a = [t for t in _tokenize_cached(word_a) if not t.is_vowel]
    tokens_b = [t for t in _tokenize_cached(word_b) if not t.is_vowel]
    return sequence_similarity(tokens_a, tokens_b)
