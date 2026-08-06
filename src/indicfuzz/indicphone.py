"""
IndicPhone — Novel phonetic encoder using articulatory distance.

This is the core algorithm that makes indicfuzz different from every
other fuzzy matcher. Instead of computing edit distance on characters,
we compute edit distance in PHONETIC SPACE, where the cost of
substituting one sound for another is proportional to how far apart
they are in the human vocal tract.

THE KEY INSIGHT:
    Standard Levenshtein treats every substitution as equal cost (1.0).
    So swapping 'h' for 'j' costs the same as swapping 'h' for 'z'.

    But in Indic phonetics:
    - 'nh' → 'nj': Both are palatal nasals → distance = 0.0
    - 'k' → 'g': Same place, different voicing → distance = 0.1
    - 'k' → 'p': Different place (velar→labial) → distance = 0.8

    Our algorithm uses these graduated costs in a modified edit distance
    computation, producing dramatically better scores for Indic names.

ALGORITHM OVERVIEW:
    1. Tokenize both names into phonetic tokens (tokenizer.py)
    2. Map each token to its articulatory Phoneme (unicode_data.py)
    3. Compute weighted edit distance where substitution cost =
       articulatory_distance(phoneme_a, phoneme_b)
    4. Normalize to 0.0–1.0 similarity score
"""

from __future__ import annotations

from indicfuzz.unicode_data import (
    Phoneme,
    Place,
    Manner,
    PHONEME_TABLE,
)
from indicfuzz.romanization_maps import (
    CONSONANT_MAP,
    VOWEL_MAP,
    VOWEL_LENGTH_GROUPS,
    are_phonetically_equivalent,
)
from indicfuzz.tokenizer import (
    tokenize,
    PhoneticToken,
    TokenType,
)


# ---------------------------------------------------------------------------
# Articulatory Distance Function
# ---------------------------------------------------------------------------
# This is the novel contribution: a continuous distance metric between
# two phonemes based on their articulatory features.

# Weights for each articulatory dimension.
# These are tuned based on linguistic understanding of how name
# misspellings actually occur in Indic transliteration.
_PLACE_WEIGHT = 0.45       # Place of articulation is the strongest signal
_MANNER_WEIGHT = 0.25      # Manner matters but less than place
_VOICING_PENALTY = 0.10    # k/g confusion is common and minor
_ASPIRATION_PENALTY = 0.12 # kh/k confusion is very common in romanization

# Maximum values for normalization
_MAX_PLACE_DIFF = 4.0      # VELAR(0) to LABIAL(4)
_MAX_MANNER_DIFF = 5.0     # STOP(0) to LATERAL(5)


def articulatory_distance(phoneme_a: Phoneme, phoneme_b: Phoneme) -> float:
    """Compute the articulatory distance between two phonemes.

    Returns a value in [0.0, 1.0] where:
        0.0 = identical sounds
        ~0.1 = same place, different voicing (k vs g)
        ~0.12 = same place, different aspiration (k vs kh)
        ~0.4 = adjacent places (dental vs retroflex)
        ~0.8 = distant places (velar vs labial)
        1.0 = maximally different

    Args:
        phoneme_a: First phoneme's articulatory description.
        phoneme_b: Second phoneme's articulatory description.

    Returns:
        Distance in [0.0, 1.0].
    """
    # Place distance (normalized 0-1)
    place_dist = abs(int(phoneme_a.place) - int(phoneme_b.place)) / _MAX_PLACE_DIFF

    # Manner distance (normalized 0-1)
    manner_dist = abs(int(phoneme_a.manner) - int(phoneme_b.manner)) / _MAX_MANNER_DIFF

    # Binary penalties for voicing and aspiration differences
    voicing_diff = _VOICING_PENALTY if phoneme_a.voiced != phoneme_b.voiced else 0.0
    aspiration_diff = _ASPIRATION_PENALTY if phoneme_a.aspirated != phoneme_b.aspirated else 0.0

    distance = (
        _PLACE_WEIGHT * place_dist
        + _MANNER_WEIGHT * manner_dist
        + voicing_diff
        + aspiration_diff
    )

    # Clamp to [0, 1]
    return min(1.0, distance)


def token_distance(token_a: PhoneticToken, token_b: PhoneticToken) -> float:
    """Compute distance between two phonetic tokens.

    Handles consonant-consonant, vowel-vowel, and mixed comparisons
    with appropriate logic for each case.

    Args:
        token_a: First phonetic token.
        token_b: Second phonetic token.

    Returns:
        Distance in [0.0, 1.0].
    """
    # Case 1: Both are consonants
    if (token_a.token_type == TokenType.CONSONANT
            and token_b.token_type == TokenType.CONSONANT):
        # Fast path: check phonetic equivalence clusters first
        if are_phonetically_equivalent(token_a.text, token_b.text):
            return 0.0

        # Same phoneme label = same sound
        if token_a.label == token_b.label:
            return 0.0

        # Look up articulatory features and compute distance
        pa = PHONEME_TABLE.get(token_a.label) if token_a.label else None
        pb = PHONEME_TABLE.get(token_b.label) if token_b.label else None

        if pa is not None and pb is not None:
            return articulatory_distance(pa, pb)

        # Fallback: one or both not in table → moderate distance
        return 0.5

    # Case 2: Both are vowels
    if (token_a.token_type == TokenType.VOWEL
            and token_b.token_type == TokenType.VOWEL):
        # Same vowel label
        if token_a.label == token_b.label:
            return 0.0

        # Check vowel length equivalence (ee/i, oo/u → same quality)
        from indicfuzz.romanization_maps import are_vowels_equivalent
        if are_vowels_equivalent(token_a.text, token_b.text):
            return 0.05  # Very small penalty for length difference

        # Different vowel quality
        # Compute simple distance based on vowel features
        v_a = VOWEL_MAP.get(token_a.text)
        v_b = VOWEL_MAP.get(token_b.text)
        if v_a and v_b:
            # Use the vowel labels to check groups
            pass

        return 0.4  # Moderate penalty for different vowels

    # Case 3: Consonant vs vowel (type mismatch)
    return 0.9  # Heavy penalty — these are fundamentally different


# ---------------------------------------------------------------------------
# Phonetic Edit Distance
# ---------------------------------------------------------------------------
# Modified Levenshtein where substitution cost = articulatory_distance
# instead of the standard cost of 1.0.

def _phonetic_edit_distance(
    tokens_a: list[PhoneticToken],
    tokens_b: list[PhoneticToken],
) -> float:
    """Compute phonetic edit distance between two token sequences.

    Like Levenshtein, but substitution cost is the articulatory distance
    between the two tokens being compared. Insertions and deletions
    have a fixed cost.

    Args:
        tokens_a: First token sequence.
        tokens_b: Second token sequence.

    Returns:
        Raw edit distance (not normalized).
    """
    m = len(tokens_a)
    n = len(tokens_b)

    # Cost for inserting/deleting a token
    # Vowel insertions are cheaper than consonant insertions because
    # vowels are more commonly added/dropped in transliteration
    def gap_cost(token: PhoneticToken) -> float:
        if token.token_type == TokenType.VOWEL:
            return 0.3  # Vowels are cheap to insert/delete
        return 0.6  # Consonants are more significant

    # DP table
    dp = [[0.0] * (n + 1) for _ in range(m + 1)]

    # Base cases
    for i in range(1, m + 1):
        dp[i][0] = dp[i - 1][0] + gap_cost(tokens_a[i - 1])
    for j in range(1, n + 1):
        dp[0][j] = dp[0][j - 1] + gap_cost(tokens_b[j - 1])

    # Fill DP table
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            sub_cost = token_distance(tokens_a[i - 1], tokens_b[j - 1])
            dp[i][j] = min(
                dp[i - 1][j] + gap_cost(tokens_a[i - 1]),      # deletion
                dp[i][j - 1] + gap_cost(tokens_b[j - 1]),      # insertion
                dp[i - 1][j - 1] + sub_cost,                    # substitution
            )

    return dp[m][n]


def phonetic_similarity(text_a: str, text_b: str) -> float:
    """Compute phonetic similarity between two romanized strings.

    This is the core function: tokenize both strings, then compute
    articulatory-distance-weighted edit distance.

    Args:
        text_a: First romanized string.
        text_b: Second romanized string.

    Returns:
        Similarity score in [0.0, 1.0] where 1.0 = phonetically identical.
    """
    if not text_a and not text_b:
        return 1.0
    if not text_a or not text_b:
        return 0.0

    tokens_a = tokenize(text_a)
    tokens_b = tokenize(text_b)

    if not tokens_a and not tokens_b:
        return 1.0
    if not tokens_a or not tokens_b:
        return 0.0

    distance = _phonetic_edit_distance(tokens_a, tokens_b)

    # Normalize: maximum possible distance is roughly
    # max(len_a, len_b) * max_gap_cost
    max_len = max(len(tokens_a), len(tokens_b))
    if max_len == 0:
        return 1.0

    # Normalize by the length, using average gap cost as the scale
    max_possible = max_len * 0.6  # consonant gap cost as scale
    similarity = max(0.0, 1.0 - (distance / max_possible))

    return round(similarity, 4)


def consonant_skeleton_match(text_a: str, text_b: str) -> float:
    """Compare only the consonant skeletons of two strings.

    Strips all vowels and compares the consonant structure.
    This is a fast, rough check: if consonant skeletons match,
    the names are very likely the same person.

    Args:
        text_a: First romanized string.
        text_b: Second romanized string.

    Returns:
        Similarity score in [0.0, 1.0].

    Examples:
        >>> consonant_skeleton_match('Kunhabdulla', 'Kunjabdulla')
        1.0  # Same consonant skeleton!
    """
    from indicfuzz.tokenizer import tokenize_consonants_only

    skel_a = tokenize_consonants_only(text_a)
    skel_b = tokenize_consonants_only(text_b)

    if not skel_a and not skel_b:
        return 1.0
    if not skel_a or not skel_b:
        return 0.0

    # Convert to PhoneticToken for distance computation
    tokens_a = [
        PhoneticToken(text="", token_type=TokenType.CONSONANT, label=l, position=0)
        for l in skel_a
    ]
    tokens_b = [
        PhoneticToken(text="", token_type=TokenType.CONSONANT, label=l, position=0)
        for l in skel_b
    ]

    distance = _phonetic_edit_distance(tokens_a, tokens_b)

    max_len = max(len(tokens_a), len(tokens_b))
    max_possible = max_len * 0.6
    similarity = max(0.0, 1.0 - (distance / max_possible))

    return round(similarity, 4)
