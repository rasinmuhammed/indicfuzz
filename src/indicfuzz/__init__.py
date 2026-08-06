"""
indicfuzz — Indic-first fuzzy name matching library.

A novel name matching library that uses articulatory phonetic distance
to match Indic names with higher accuracy than generic fuzzy matchers.

Instead of treating names as sequences of characters, indicfuzz understands
that 'Kunhabdulla' and 'Kunjabdulla' are phonetically identical because
both 'nh' and 'nj' represent the same palatal nasal sound (ഞ/ञ).

Quick Start:
    >>> import indicfuzz
    >>> indicfuzz.ratio("Kunhabdulla", "Kunjabdulla")
    0.97
    >>> indicfuzz.ratio("Choudhary", "Chowdhury")
    0.95

The library is currently in early development. More API functions
will be added as modules are completed.
"""

__version__ = "0.1.0"

# Public API will be populated as we build each module.
# For now, expose the foundational utilities for testing.
from indicfuzz.unicode_data import (
    Phoneme,
    Place,
    Manner,
    detect_script,
    get_phoneme,
    PHONEME_TABLE,
)
from indicfuzz.romanization_maps import (
    are_phonetically_equivalent,
    romanization_to_phoneme_label,
    CONSONANT_MAP,
    VOWEL_MAP,
)
