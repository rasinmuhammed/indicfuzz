"""
Unicode phonetic data tables for Indic scripts.

This module encodes the fundamental phonetic structure shared by all
Brahmi-derived scripts. The key insight: every Indic script arranges
consonants in the SAME phonetic grid, just with different visual glyphs.

The grid organizes consonants by:
    - Place of articulation (WHERE in the mouth the sound is made)
    - Manner of articulation (HOW the sound is made)
    - Voicing (whether vocal cords vibrate)
    - Aspiration (whether there's a puff of air)

This structure is our algorithm's foundation. Instead of comparing
characters, we compare articulatory positions — so "Kunhabdulla" and
"Kunjabdulla" are recognized as phonetically identical because both
'nh' and 'nj' map to the same articulatory coordinates: (PALATAL, NASAL).

References:
    - Unicode Standard Ch.12: South and Central Asian Scripts
    - Keralapanineeyam (Malayalam grammar)
    - Brahmi script classification: velar → labial ordering
"""

from enum import IntEnum
from typing import NamedTuple


# ---------------------------------------------------------------------------
# Articulatory Feature Enums
# ---------------------------------------------------------------------------
# We use IntEnum so that the distance between two places/manners can be
# computed by simple subtraction: abs(VELAR - PALATAL) = 1 (adjacent),
# abs(VELAR - LABIAL) = 4 (far apart). This is the continuous distance
# that makes our algorithm novel vs binary hash-based approaches.

class Place(IntEnum):
    """Where in the vocal tract the sound is produced.

    Ordered from back of throat (VELAR) to lips (LABIAL),
    matching the traditional Brahmi/Sanskrit phonetic ordering.
    The integer values encode physical distance — adjacent places
    (like PALATAL and RETROFLEX) get close values.
    """
    VELAR = 0       # Back of throat / soft palate:  क ക க
    PALATAL = 1     # Hard palate (roof of mouth):   च ച ச
    RETROFLEX = 2   # Tongue curled back:            ट ട ட
    DENTAL = 3      # Behind upper teeth:            त ത த
    LABIAL = 4      # Lips:                          प പ പ
    # Semi-vowels and sibilants have their own places
    PALATO_ALVEOLAR = 1  # For sh/ś sounds (close to palatal)
    ALVEOLAR = 2         # For s sound (close to retroflex)
    GLOTTAL = 5          # For h sound (back of throat)


class Manner(IntEnum):
    """How the sound is produced.

    STOP: Complete blockage then release (k, t, p)
    NASAL: Air flows through nose (m, n, ŋ)
    FRICATIVE: Air squeezed through narrow gap (s, sh, h)
    APPROXIMANT: Open passage, almost vowel-like (y, r, l, v)
    FLAP: Quick tap of tongue (ɾ as in Malayalam ര)
    LATERAL: Air flows around sides of tongue (l, ḷ)
    """
    STOP = 0
    NASAL = 1
    FRICATIVE = 2
    APPROXIMANT = 3
    FLAP = 4
    LATERAL = 5


# ---------------------------------------------------------------------------
# Phoneme Descriptor
# ---------------------------------------------------------------------------

class Phoneme(NamedTuple):
    """Complete articulatory description of a single sound.

    This is the coordinate in 'phonetic space.' Two Phonemes can be
    compared by computing a weighted distance across these dimensions.

    Attributes:
        place: Where in the mouth (VELAR through LABIAL)
        manner: How the sound is produced (STOP, NASAL, etc.)
        voiced: True if vocal cords vibrate (g=True, k=False)
        aspirated: True if accompanied by a puff of air (kh=True, k=False)
    """
    place: Place
    manner: Manner
    voiced: bool
    aspirated: bool


# ---------------------------------------------------------------------------
# The Brahmi Consonant Grid
# ---------------------------------------------------------------------------
# This is the universal phonetic grid shared by ALL Brahmi-derived scripts.
# Each consonant is identified by its position in the traditional ordering.
#
# The grid has 5 rows (places) × 5 columns:
#   Col 0: Unvoiced, unaspirated  (ka, ca, ṭa, ta, pa)
#   Col 1: Unvoiced, aspirated    (kha, cha, ṭha, tha, pha)
#   Col 2: Voiced, unaspirated    (ga, ja, ḍa, da, ba)
#   Col 3: Voiced, aspirated      (gha, jha, ḍha, dha, bha)
#   Col 4: Nasal                  (ṅa, ña, ṇa, na, ma)
#
# We build this as a structured dictionary keyed by a canonical label.

# fmt: off
BRAHMI_STOPS = {
    # --- VELAR ROW (throat) ---
    "KA":  Phoneme(Place.VELAR,     Manner.STOP,  voiced=False, aspirated=False),
    "KHA": Phoneme(Place.VELAR,     Manner.STOP,  voiced=False, aspirated=True),
    "GA":  Phoneme(Place.VELAR,     Manner.STOP,  voiced=True,  aspirated=False),
    "GHA": Phoneme(Place.VELAR,     Manner.STOP,  voiced=True,  aspirated=True),
    "NGA": Phoneme(Place.VELAR,     Manner.NASAL, voiced=True,  aspirated=False),

    # --- PALATAL ROW (roof of mouth) ---
    # This is where your Kunhabdulla/Kunjabdulla example lives!
    # ച/च = CA, ഞ/ञ = NYA (the palatal nasal)
    "CA":  Phoneme(Place.PALATAL,   Manner.STOP,  voiced=False, aspirated=False),
    "CHA": Phoneme(Place.PALATAL,   Manner.STOP,  voiced=False, aspirated=True),
    "JA":  Phoneme(Place.PALATAL,   Manner.STOP,  voiced=True,  aspirated=False),
    "JHA": Phoneme(Place.PALATAL,   Manner.STOP,  voiced=True,  aspirated=True),
    "NYA": Phoneme(Place.PALATAL,   Manner.NASAL, voiced=True,  aspirated=False),

    # --- RETROFLEX ROW (tongue curled back) ---
    # These sounds don't exist in English — they're uniquely South Asian.
    # In romanization, usually written with a dot under: ṭ, ḍ, ṇ
    # But in everyday English spelling, they collapse to plain t, d, n
    "TTA": Phoneme(Place.RETROFLEX, Manner.STOP,  voiced=False, aspirated=False),
    "TTHA":Phoneme(Place.RETROFLEX, Manner.STOP,  voiced=False, aspirated=True),
    "DDA": Phoneme(Place.RETROFLEX, Manner.STOP,  voiced=True,  aspirated=False),
    "DDHA":Phoneme(Place.RETROFLEX, Manner.STOP,  voiced=True,  aspirated=True),
    "NNA": Phoneme(Place.RETROFLEX, Manner.NASAL, voiced=True,  aspirated=False),

    # --- DENTAL ROW (tongue touches teeth) ---
    # In Hindi: त थ द ध न | In Malayalam: ത ഥ ദ ധ ന
    "TA":  Phoneme(Place.DENTAL,    Manner.STOP,  voiced=False, aspirated=False),
    "THA": Phoneme(Place.DENTAL,    Manner.STOP,  voiced=False, aspirated=True),
    "DA":  Phoneme(Place.DENTAL,    Manner.STOP,  voiced=True,  aspirated=False),
    "DHA": Phoneme(Place.DENTAL,    Manner.STOP,  voiced=True,  aspirated=True),
    "NA":  Phoneme(Place.DENTAL,    Manner.NASAL, voiced=True,  aspirated=False),

    # --- LABIAL ROW (lips) ---
    # In Hindi: प फ ब भ म | In Malayalam: പ ഫ ബ ഭ മ
    "PA":  Phoneme(Place.LABIAL,    Manner.STOP,  voiced=False, aspirated=False),
    "PHA": Phoneme(Place.LABIAL,    Manner.STOP,  voiced=False, aspirated=True),
    "BA":  Phoneme(Place.LABIAL,    Manner.STOP,  voiced=True,  aspirated=False),
    "BHA": Phoneme(Place.LABIAL,    Manner.STOP,  voiced=True,  aspirated=True),
    "MA":  Phoneme(Place.LABIAL,    Manner.NASAL, voiced=True,  aspirated=False),
}

# Semi-vowels, sibilants, and special consonants
BRAHMI_OTHER = {
    # Semi-vowels (approximants)
    "YA":  Phoneme(Place.PALATAL,        Manner.APPROXIMANT, voiced=True,  aspirated=False),
    "RA":  Phoneme(Place.RETROFLEX,      Manner.FLAP,        voiced=True,  aspirated=False),
    "LA":  Phoneme(Place.DENTAL,         Manner.LATERAL,     voiced=True,  aspirated=False),
    "VA":  Phoneme(Place.LABIAL,         Manner.APPROXIMANT, voiced=True,  aspirated=False),

    # Sibilants (fricatives)
    "SHA": Phoneme(Place.PALATO_ALVEOLAR,Manner.FRICATIVE,   voiced=False, aspirated=False),  # श/ശ
    "SSA": Phoneme(Place.RETROFLEX,      Manner.FRICATIVE,   voiced=False, aspirated=False),  # ष/ഷ
    "SA":  Phoneme(Place.ALVEOLAR,       Manner.FRICATIVE,   voiced=False, aspirated=False),  # स/സ
    "HA":  Phoneme(Place.GLOTTAL,        Manner.FRICATIVE,   voiced=True,  aspirated=False),  # ह/ഹ

    # Malayalam-specific
    "LLA": Phoneme(Place.RETROFLEX,      Manner.LATERAL,     voiced=True,  aspirated=False),  # ള (retroflex L)
    "LLLA":Phoneme(Place.RETROFLEX,      Manner.APPROXIMANT, voiced=True,  aspirated=False),  # ഴ (unique to Malayalam/Tamil)
    "RRA": Phoneme(Place.ALVEOLAR,       Manner.FLAP,        voiced=True,  aspirated=False),  # റ (alveolar trill)
}
# fmt: on

# Combined lookup
PHONEME_TABLE: dict[str, Phoneme] = {**BRAHMI_STOPS, **BRAHMI_OTHER}


# ---------------------------------------------------------------------------
# Unicode Script Blocks
# ---------------------------------------------------------------------------
# Each Indic script occupies a 128-codepoint block in Unicode.
# The BRILLIANT design decision by Unicode: consonants appear at the
# SAME offset within each block. So Devanagari क (U+0915) and
# Malayalam ക (U+0D15) differ only in the block base address.
#
# This means we can convert between scripts by simple arithmetic:
#   target_char = chr(ord(source_char) - source_base + target_base)

class ScriptBlock(NamedTuple):
    """Unicode block definition for an Indic script."""
    name: str
    base: int           # Start of Unicode block
    consonant_start: int  # Offset from base where consonants begin
    # Offsets (from base) of the 25 standard stop consonants (5x5 grid)
    # in their traditional Brahmi order: ka, kha, ga, gha, nga, ca, ...
    stop_offsets: tuple[int, ...]


# The 25 stop consonants always appear at these offsets from the block base.
# This is the same for Devanagari, Malayalam, Bengali, etc.
# Offset 0x15 = ka, 0x16 = kha, 0x17 = ga, ..., 0x28 = ma
_STANDARD_STOP_OFFSETS = tuple(range(0x15, 0x2E))  # 25 consonants

SCRIPT_BLOCKS = {
    "devanagari": ScriptBlock(
        name="Devanagari",
        base=0x0900,
        consonant_start=0x15,
        stop_offsets=_STANDARD_STOP_OFFSETS,
    ),
    "malayalam": ScriptBlock(
        name="Malayalam",
        base=0x0D00,
        consonant_start=0x15,
        stop_offsets=_STANDARD_STOP_OFFSETS,
    ),
    "bengali": ScriptBlock(
        name="Bengali",
        base=0x0980,
        consonant_start=0x15,
        stop_offsets=_STANDARD_STOP_OFFSETS,
    ),
    "tamil": ScriptBlock(
        name="Tamil",
        base=0x0B80,
        consonant_start=0x15,
        stop_offsets=_STANDARD_STOP_OFFSETS,
    ),
    "telugu": ScriptBlock(
        name="Telugu",
        base=0x0C00,
        consonant_start=0x15,
        stop_offsets=_STANDARD_STOP_OFFSETS,
    ),
    "kannada": ScriptBlock(
        name="Kannada",
        base=0x0C80,
        consonant_start=0x15,
        stop_offsets=_STANDARD_STOP_OFFSETS,
    ),
    "gujarati": ScriptBlock(
        name="Gujarati",
        base=0x0A80,
        consonant_start=0x15,
        stop_offsets=_STANDARD_STOP_OFFSETS,
    ),
    "gurmukhi": ScriptBlock(
        name="Gurmukhi",
        base=0x0A00,
        consonant_start=0x15,
        stop_offsets=_STANDARD_STOP_OFFSETS,
    ),
    "oriya": ScriptBlock(
        name="Oriya",
        base=0x0B00,
        consonant_start=0x15,
        stop_offsets=_STANDARD_STOP_OFFSETS,
    ),
}

# The ordered list of phoneme labels for the 25 stops, matching the
# offset order. This lets us convert: Unicode offset → phoneme label → Phoneme.
STOP_LABELS = [
    "KA", "KHA", "GA", "GHA", "NGA",
    "CA", "CHA", "JA", "JHA", "NYA",
    "TTA", "TTHA", "DDA", "DDHA", "NNA",
    "TA", "THA", "DA", "DHA", "NA",
    "PA", "PHA", "BA", "BHA", "MA",
]

# Additional consonant offsets (semi-vowels, sibilants) from block base
ADDITIONAL_OFFSETS: dict[int, str] = {
    0x2F: "YA",   # य/യ
    0x30: "RA",   # र/ര
    0x32: "LA",   # ल/ല
    0x35: "VA",   # व/വ
    0x36: "SHA",  # श/ശ
    0x37: "SSA",  # ष/ഷ
    0x38: "SA",   # स/സ
    0x39: "HA",   # ह/ഹ
}

# Malayalam-specific additional offsets
MALAYALAM_EXTRA_OFFSETS: dict[int, str] = {
    0x33: "LLA",   # ള (retroflex lateral)
    0x34: "LLLA",  # ഴ (unique approximant)
    0x31: "RRA",   # റ (alveolar trill)
}


# ---------------------------------------------------------------------------
# Vowel Classifications
# ---------------------------------------------------------------------------
# Vowels are less critical for name matching (people misspell consonants
# more than vowels), but we still need to handle long/short vowel collapse.
# In romanization: "Deepak" vs "Dipak" — the "ee"/"i" difference is a
# long/short vowel distinction that shouldn't tank the match score.

class VowelLength(IntEnum):
    SHORT = 0
    LONG = 1


class Vowel(NamedTuple):
    """Articulatory description of a vowel."""
    height: int     # 0=open(a), 1=mid(e/o), 2=close(i/u)
    backness: int   # 0=front(i/e), 1=central(a), 2=back(u/o)
    length: VowelLength
    rounded: bool


VOWEL_TABLE = {
    # Short vowels
    "A":   Vowel(height=0, backness=1, length=VowelLength.SHORT, rounded=False),  # अ/അ
    "I":   Vowel(height=2, backness=0, length=VowelLength.SHORT, rounded=False),  # इ/ഇ
    "U":   Vowel(height=2, backness=2, length=VowelLength.SHORT, rounded=True),   # उ/ഉ
    "E":   Vowel(height=1, backness=0, length=VowelLength.SHORT, rounded=False),  # ए/എ (short in Dravidian)
    "O":   Vowel(height=1, backness=2, length=VowelLength.SHORT, rounded=True),   # ओ/ഒ (short in Dravidian)
    # Long vowels — same quality, different duration
    "AA":  Vowel(height=0, backness=1, length=VowelLength.LONG,  rounded=False),  # आ/ആ
    "II":  Vowel(height=2, backness=0, length=VowelLength.LONG,  rounded=False),  # ई/ഈ
    "UU":  Vowel(height=2, backness=2, length=VowelLength.LONG,  rounded=True),   # ऊ/ഊ
    "EE":  Vowel(height=1, backness=0, length=VowelLength.LONG,  rounded=False),  # ऐ/ഏ
    "OO":  Vowel(height=1, backness=2, length=VowelLength.LONG,  rounded=True),   # औ/ഓ
}


# ---------------------------------------------------------------------------
# Utility Functions
# ---------------------------------------------------------------------------

def detect_script(text: str) -> str | None:
    """Detect which Indic script a string is written in.

    Looks at the Unicode block of each character. Returns the script name
    if >50% of alphabetic characters belong to one Indic block, or 'latin'
    for romanized text, or None if ambiguous.

    Args:
        text: Input string to analyze.

    Returns:
        Script name ('devanagari', 'malayalam', 'latin', etc.) or None.
    """
    if not text:
        return None

    script_counts: dict[str, int] = {}
    alpha_count = 0

    for char in text:
        code = ord(char)

        # Check Latin (A-Z, a-z, and Latin extended)
        if (0x0041 <= code <= 0x005A) or (0x0061 <= code <= 0x007A):
            script_counts["latin"] = script_counts.get("latin", 0) + 1
            alpha_count += 1
            continue

        # Check each Indic script block
        for script_name, block in SCRIPT_BLOCKS.items():
            if block.base <= code < block.base + 0x80:
                script_counts[script_name] = script_counts.get(script_name, 0) + 1
                alpha_count += 1
                break

    if alpha_count == 0:
        return None

    # Return the dominant script
    dominant = max(script_counts, key=script_counts.get)  # type: ignore[arg-type]
    if script_counts[dominant] / alpha_count > 0.5:
        return dominant

    return None


def unicode_offset_to_phoneme(char: str, script: str | None = None) -> str | None:
    """Convert a single Unicode Indic character to its phoneme label.

    Uses the parallel Unicode block layout: the same phoneme has the
    same offset in every script's block.

    Args:
        char: A single Indic script character.
        script: Optional script name hint to avoid auto-detection.

    Returns:
        Phoneme label (e.g., 'KA', 'NYA', 'SHA') or None if not a consonant.
    """
    code = ord(char)

    # Find which script block this character belongs to
    target_block = None
    if script and script in SCRIPT_BLOCKS:
        block = SCRIPT_BLOCKS[script]
        if block.base <= code < block.base + 0x80:
            target_block = block
    else:
        for block in SCRIPT_BLOCKS.values():
            if block.base <= code < block.base + 0x80:
                target_block = block
                break

    if target_block is None:
        return None

    offset = code - target_block.base

    # Check standard 25 stops
    if 0x15 <= offset <= 0x2D:
        idx = offset - 0x15
        if idx < len(STOP_LABELS):
            return STOP_LABELS[idx]

    # Check additional consonants
    if offset in ADDITIONAL_OFFSETS:
        return ADDITIONAL_OFFSETS[offset]

    # Check Malayalam-specific consonants
    if target_block.name == "Malayalam" and offset in MALAYALAM_EXTRA_OFFSETS:
        return MALAYALAM_EXTRA_OFFSETS[offset]

    return None


def get_phoneme(label: str) -> Phoneme | None:
    """Look up the articulatory description of a phoneme by label.

    Args:
        label: Canonical phoneme label (e.g., 'KA', 'NYA').

    Returns:
        Phoneme namedtuple with articulatory features, or None.
    """
    return PHONEME_TABLE.get(label)
