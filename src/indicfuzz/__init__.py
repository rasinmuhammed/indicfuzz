"""
Fuzzy name matching that works on Indian names.

Generic matchers compare characters, so "Kunhabdulla" and "Kunjabdulla" look
like a two-character difference to them. They are one man. The sound in the
middle of his name is ഞ, the palatal nasal, and it has no agreed English
spelling: North Kerala writes it "nh", linguists write it "nj", and his bank
has him down twice.

indicfuzz decodes spellings into the sounds they stand for, then charges each
substitution by how readily those sounds get written the same way. A structural
layer on top handles what actually wrecks Indian identity records: token order,
expanded initials, honorifics, missing surnames.

    >>> import indicfuzz
    >>> indicfuzz.ratio("Kunhabdulla", "Kunjabdulla")
    1.0
    >>> indicfuzz.ratio("Kumar S.", "S. Kumar")
    1.0
    >>> indicfuzz.ratio("Rajesh", "Suresh")
    0.413

Scores run 0.0 to 1.0. rapidfuzz uses 0 to 100, so watch the scale if you are
swapping one for the other.

Script does not matter. Native, romanized, or a mix of both in one string:

    >>> indicfuzz.ratio("കുഞ്ഞബ്ദുള്ള", "Kunhabdulla")
    1.0

Searching a collection means blocking first, because scoring every row is not
viable:

    >>> index = indicfuzz.NameIndex()
    >>> index.extend(["Kunhabdulla", "Rajesh Kumar"])
    >>> index.search("Kunjabdulla")[0].name
    'Kunhabdulla'
"""

from indicfuzz.distance import (
    sequence_similarity,
    skeleton_similarity,
    word_similarity,
)
from indicfuzz.index import (
    KEY_CLASSES,
    Match,
    NameIndex,
    blocking_keys,
    extract,
    extract_one,
    phonetic_key,
)
from indicfuzz.names import NameToken, name_similarity, parse_name
from indicfuzz.phonology import (
    Manner,
    Phoneme,
    Place,
    Vowel,
    get_phoneme,
    get_vowel,
    phoneme_distance,
    vowel_distance,
    PHONEME_TABLE,
    VOWEL_TABLE,
)
from indicfuzz.tokenizer import (
    Token,
    TokenType,
    consonant_skeleton,
    tokenize,
)
from indicfuzz.unicode_data import codepoint_to_phoneme, detect_script

__version__ = "0.2.0"


def ratio(name_a: str, name_b: str) -> float:
    """Similarity of two names, in [0.0, 1.0].

    The main entry point. Handles multi-token names, word order, initials,
    honorifics, and any mix of scripts.

    Examples:
        >>> ratio("Choudhary", "Chowdhury")
        0.9078
        >>> ratio("Anil", "Sunil")
        0.6913
    """
    return round(name_similarity(name_a, name_b), 4)


def word_ratio(word_a: str, word_b: str) -> float:
    """Similarity of two single words, in [0.0, 1.0].

    Skips the structural layer. Use when the inputs are known to be single
    tokens and word-order handling would only add cost.
    """
    return round(word_similarity(word_a, word_b), 4)


__all__ = [
    "ratio",
    "word_ratio",
    "name_similarity",
    "word_similarity",
    "skeleton_similarity",
    "sequence_similarity",
    "NameIndex",
    "Match",
    "extract",
    "extract_one",
    "phonetic_key",
    "blocking_keys",
    "KEY_CLASSES",
    "parse_name",
    "NameToken",
    "tokenize",
    "consonant_skeleton",
    "Token",
    "TokenType",
    "detect_script",
    "codepoint_to_phoneme",
    "phoneme_distance",
    "vowel_distance",
    "get_phoneme",
    "get_vowel",
    "Phoneme",
    "Vowel",
    "Place",
    "Manner",
    "PHONEME_TABLE",
    "VOWEL_TABLE",
    "__version__",
]
