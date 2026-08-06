"""
Unicode tables for the Brahmi-derived scripts.

Whoever laid out the Indic blocks did something genuinely elegant. Every script
sits on a shared 128-codepoint grid inherited from ISCII, with the same phoneme
at the same offset in each block, so Devanagari क (U+0915) and Malayalam ക
(U+0D15) differ only in the base address. One offset table serves nine scripts.

The elegance is also a trap, and I walked into it.

THE STOP CONSONANTS ARE NOT TWENTY-FIVE CONTIGUOUS CODEPOINTS

U+0929 (ऩ, the alveolar nasal) sits inside the range. So the labial row starts
at offset 0x2A, not 0x29, and any code that assumes twenty-five in a row is off
by one from there onward.

An earlier version of this module made exactly that assumption. Devanagari प
decoded as PHA, फ decoded as BA, and म ran off the end of the table and decoded
as nothing whatsoever. Every Hindi name containing an "m" was quietly missing a
sound. The table below is written out offset by offset so this cannot recur.

Tamil is a real exception rather than an off-by-one. It has no voiced or
aspirated series at all, so its consonants scatter through the block instead of
filling the 5x5 grid, and it gets its own table.
"""

from __future__ import annotations

from typing import NamedTuple


class ScriptBlock(NamedTuple):
    """A script's Unicode block and layout family."""

    name: str
    base: int
    layout: str   # "standard" (ISCII grid) or "tamil"


SCRIPT_BLOCKS: dict[str, ScriptBlock] = {
    "devanagari": ScriptBlock("Devanagari", 0x0900, "standard"),
    "bengali":    ScriptBlock("Bengali",    0x0980, "standard"),
    "gurmukhi":   ScriptBlock("Gurmukhi",   0x0A00, "standard"),
    "gujarati":   ScriptBlock("Gujarati",   0x0A80, "standard"),
    "oriya":      ScriptBlock("Oriya",      0x0B00, "standard"),
    "tamil":      ScriptBlock("Tamil",      0x0B80, "tamil"),
    "telugu":     ScriptBlock("Telugu",     0x0C00, "standard"),
    "kannada":    ScriptBlock("Kannada",    0x0C80, "standard"),
    "malayalam":  ScriptBlock("Malayalam",  0x0D00, "standard"),
}


# ---------------------------------------------------------------------------
# Standard ISCII grid: offset from block base -> phoneme label
# ---------------------------------------------------------------------------

# fmt: off
STANDARD_CONSONANTS: dict[int, str] = {
    0x15: "KA",   0x16: "KHA",  0x17: "GA",   0x18: "GHA",  0x19: "NGA",
    0x1A: "CA",   0x1B: "CHA",  0x1C: "JA",   0x1D: "JHA",  0x1E: "NYA",
    0x1F: "TTA",  0x20: "TTHA", 0x21: "DDA",  0x22: "DDHA", 0x23: "NNA",
    0x24: "TA",   0x25: "THA",  0x26: "DA",   0x27: "DHA",  0x28: "NA",
    0x29: "NNNA",                                    # ऩ / ഩ  alveolar nasal
    0x2A: "PA",   0x2B: "PHA",  0x2C: "BA",   0x2D: "BHA",  0x2E: "MA",
    0x2F: "YA",   0x30: "RA",   0x31: "RRA",  0x32: "LA",   0x33: "LLA",
    0x34: "ZHA",  0x35: "VA",
    0x36: "SHA",  0x37: "SSA",  0x38: "SA",   0x39: "HA",
}

STANDARD_INDEPENDENT_VOWELS: dict[int, str] = {
    0x05: "A",    0x06: "AA",   0x07: "I",    0x08: "II",
    0x09: "U",    0x0A: "UU",   0x0B: "RI",   0x0C: "RI",
    0x0D: "E",    0x0E: "E",    0x0F: "EE",   0x10: "AI",
    0x11: "O",    0x12: "O",    0x13: "OO",   0x14: "AU",
}

# Dependent vowel signs (matras). These replace a consonant's inherent 'a'.
STANDARD_MATRAS: dict[int, str] = {
    0x3E: "AA",   0x3F: "I",    0x40: "II",   0x41: "U",
    0x42: "UU",   0x43: "RI",   0x44: "RI",   0x45: "E",
    0x46: "E",    0x47: "EE",   0x48: "AI",   0x49: "O",
    0x4A: "O",    0x4B: "OO",   0x4C: "AU",   0x62: "RI",
}
# fmt: on

VIRAMA_OFFSET = 0x4D        # suppresses the inherent vowel
NUKTA_OFFSET = 0x3C         # shifts a consonant to its Perso-Arabic value
ANUSVARA_OFFSET = 0x02      # nasalization
CANDRABINDU_OFFSET = 0x01
VISARGA_OFFSET = 0x03

# Nukta shifts a base consonant to a borrowed Perso-Arabic sound.
NUKTA_SHIFTS: dict[str, str] = {
    "KA": "QA",
    "KHA": "KHHA",
    "GA": "GHHA",
    "JA": "ZA",
    "DDA": "DDA",
    "DDHA": "RRA",
    "PHA": "FA",
    "YA": "YA",
    "RA": "RRA",
}

# Precomposed nukta forms that Unicode assigns their own codepoints.
STANDARD_PRECOMPOSED: dict[int, str] = {
    0x58: "QA",    # क़
    0x59: "KHHA",  # ख़
    0x5A: "GHHA",  # ग़
    0x5B: "ZA",    # ज़
    0x5C: "DDA",   # ड़
    0x5D: "RRA",   # ढ़
    0x5E: "FA",    # फ़
    0x5F: "YA",    # य़
}

# Malayalam chillu letters: consonants with no inherent vowel. Extremely
# common in real Kerala names (രാജൻ, ഗോപാൽ) and absent from the ISCII grid.
MALAYALAM_CHILLU: dict[int, str] = {
    0x7A: "NNA",   # ൺ
    0x7B: "NA",    # ൻ
    0x7C: "RRA",   # ർ
    0x7D: "LA",    # ൽ
    0x7E: "LLA",   # ൾ
    0x7F: "KA",    # ൿ
}


# ---------------------------------------------------------------------------
# Tamil
# ---------------------------------------------------------------------------
# Tamil writes one grapheme per place of articulation, with voicing and
# aspiration determined by position rather than spelling. க is /k/, /g/ or /h/
# depending on where it sits in the word. We decode to the unvoiced member and
# let the low voicing penalty in the distance model absorb the rest.

# fmt: off
TAMIL_CONSONANTS: dict[int, str] = {
    0x15: "KA",   0x19: "NGA",  0x1A: "CA",   0x1C: "JA",   0x1E: "NYA",
    0x1F: "TTA",  0x23: "NNA",  0x24: "TA",   0x28: "NA",   0x29: "NNNA",
    0x2A: "PA",   0x2E: "MA",   0x2F: "YA",   0x30: "RA",   0x31: "RRA",
    0x32: "LA",   0x33: "LLA",  0x34: "ZHA",  0x35: "VA",
    0x36: "SHA",  0x37: "SSA",  0x38: "SA",   0x39: "HA",
}

TAMIL_INDEPENDENT_VOWELS: dict[int, str] = {
    0x05: "A",    0x06: "AA",   0x07: "I",    0x08: "II",
    0x09: "U",    0x0A: "UU",   0x0E: "E",    0x0F: "EE",
    0x10: "AI",   0x12: "O",    0x13: "OO",   0x14: "AU",
}

TAMIL_MATRAS: dict[int, str] = {
    0x3E: "AA",   0x3F: "I",    0x40: "II",   0x41: "U",
    0x42: "UU",   0x46: "E",    0x47: "EE",   0x48: "AI",
    0x4A: "O",    0x4B: "OO",   0x4C: "AU",
}
# fmt: on


class ScriptTables(NamedTuple):
    """The decoding tables for one script layout."""

    consonants: dict[int, str]
    vowels: dict[int, str]
    matras: dict[int, str]


_LAYOUTS: dict[str, ScriptTables] = {
    "standard": ScriptTables(
        {**STANDARD_CONSONANTS, **STANDARD_PRECOMPOSED},
        STANDARD_INDEPENDENT_VOWELS,
        STANDARD_MATRAS,
    ),
    "tamil": ScriptTables(
        TAMIL_CONSONANTS, TAMIL_INDEPENDENT_VOWELS, TAMIL_MATRAS
    ),
}

# Zero-width joiners appear inside conjuncts and carry no sound.
ZERO_WIDTH = frozenset({0x200C, 0x200D})


def script_for_codepoint(code: int) -> str | None:
    """Return the script name owning a codepoint, or None."""
    for name, block in SCRIPT_BLOCKS.items():
        if block.base <= code < block.base + 0x80:
            return name
    return None


def tables_for_script(script: str) -> ScriptTables:
    """Return the decoding tables for a script name."""
    return _LAYOUTS[SCRIPT_BLOCKS[script].layout]


def detect_script(text: str) -> str | None:
    """Identify the dominant script of a string.

    Returns a script name, ``"latin"`` for romanized text, or None when the
    string has no alphabetic content or no script reaches a majority.

    Examples:
        >>> detect_script("Kunhabdulla")
        'latin'
        >>> detect_script("കുഞ്ഞബ്ദുള്ള")
        'malayalam'
    """
    if not text:
        return None

    counts: dict[str, int] = {}
    total = 0

    for char in text:
        code = ord(char)
        if (0x41 <= code <= 0x5A) or (0x61 <= code <= 0x7A):
            script = "latin"
        else:
            script = script_for_codepoint(code)
            if script is None:
                continue
        counts[script] = counts.get(script, 0) + 1
        total += 1

    if total == 0:
        return None

    dominant = max(counts, key=lambda k: counts[k])
    return dominant if counts[dominant] / total > 0.5 else None


def codepoint_to_phoneme(char: str, script: str | None = None) -> str | None:
    """Decode a single Indic character to a phoneme or vowel label.

    Args:
        char: One character.
        script: Optional script hint, avoiding a block scan.

    Returns:
        A phoneme label (``"KA"``), a vowel label (``"AA"``), or None for
        combining marks and unassigned codepoints.
    """
    code = ord(char)
    script = script or script_for_codepoint(code)
    if script is None:
        return None

    block = SCRIPT_BLOCKS[script]
    offset = code - block.base
    tables = tables_for_script(script)

    if script == "malayalam" and offset in MALAYALAM_CHILLU:
        return MALAYALAM_CHILLU[offset]
    if offset in tables.consonants:
        return tables.consonants[offset]
    if offset in tables.vowels:
        return tables.vowels[offset]
    if offset in tables.matras:
        return tables.matras[offset]
    return None
