"""
Romanization mapping tables for Indic names.

This module maps the chaotic, non-standardized English spellings of
Indic sounds back to their canonical phoneme labels. This is where
the real-world messiness gets resolved.

THE CORE PROBLEM:
    There's no standard for writing Indian names in English. The same
    Malayalam sound ഞ (palatal nasal) gets written as:
        - 'nj'  (linguistic convention)
        - 'nh'  (Malabar/North Kerala convention)
        - 'ny'  (academic/ISO convention)
        - 'gn'  (rare, colonial-era)

    A generic fuzzy matcher sees 'nh' vs 'nj' as a 2-character difference.
    We see it as: both are romanizations of the SAME sound → distance = 0.

HOW THIS WORKS:
    1. The tokenizer (tokenizer.py) splits "Kunhabdulla" into phonetic
       chunks: ['k', 'u', 'nh', 'a', 'b', 'd', 'u', 'l', 'l', 'a']
    2. This module maps each chunk to its phoneme label:
       'nh' → 'NYA', 'nj' → 'NYA', 'b' → 'BA', etc.
    3. The encoder (indicphone.py) then looks up the articulatory
       coordinates for each phoneme label.

IMPORTANT:
    These mappings are ORDER-SENSITIVE. The tokenizer must try LONGER
    patterns first: 'sh' before 's', 'ch' before 'c', 'nj' before 'n'.
    This is handled by the tokenizer, not this module.
"""


# ---------------------------------------------------------------------------
# Consonant Romanization → Phoneme Label Mapping
# ---------------------------------------------------------------------------
# Each entry maps a romanized spelling (as typed in English) to the
# canonical phoneme label from unicode_data.PHONEME_TABLE.
#
# Multiple romanizations can map to the same phoneme — that's the point.
# When two different spellings map to the same label, the phonetic distance
# between them is ZERO.

CONSONANT_MAP: dict[str, str] = {
    # ===================================================================
    # VELAR ROW (throat sounds: k, g, ng)
    # ===================================================================
    # Unvoiced, unaspirated: क/ക
    "k": "KA",
    "c": "KA",      # 'c' before a/o/u often = k (e.g., "Calicut")
    "q": "KA",      # Urdu/Arabic origin names in India

    # Unvoiced, aspirated: ख/ഖ
    "kh": "KHA",
    "kha": "KHA",

    # Voiced, unaspirated: ग/ഗ
    "g": "GA",

    # Voiced, aspirated: घ/ഘ
    "gh": "GHA",
    "gha": "GHA",

    # Velar nasal: ङ/ങ (the 'ng' in 'sing')
    "ng": "NGA",

    # ===================================================================
    # PALATAL ROW (roof of mouth: ch, j, nj)
    # This row is WHERE YOUR Kunhabdulla/Kunjabdulla CASE LIVES.
    # ===================================================================
    # Unvoiced, unaspirated: च/ച
    "ch": "CA",
    "c": "CA",      # Context-dependent — tokenizer resolves ambiguity

    # Unvoiced, aspirated: छ/ഛ
    "chh": "CHA",
    "chha": "CHA",

    # Voiced, unaspirated: ज/ജ
    "j": "JA",
    "z": "JA",      # In Indic names, 'z' is often a 'j' (e.g., "Raza" = "Raja")

    # Voiced, aspirated: झ/ഝ
    "jh": "JHA",
    "jha": "JHA",

    # PALATAL NASAL: ञ/ഞ — THE KEY SOUND for your example!
    # This is ഞ in Malayalam. It has NO standard English spelling.
    # Different people write it different ways:
    "nj": "NYA",     # Linguistic standard: "Kunjabdulla"
    "nh": "NYA",     # North Kerala/Malabar: "Kunhabdulla"
    "ny": "NYA",     # Academic/ISO: "Kunyabdulla"
    "gn": "NYA",     # Rare colonial: "Kgnabdulla" (very rare)
    "nha": "NYA",    # Expanded form

    # ===================================================================
    # RETROFLEX ROW (curled tongue: ṭ, ḍ, ṇ)
    # These sounds don't exist in English. In romanization, they often
    # collapse to plain 't', 'd', 'n' — which is why matching is hard.
    # ===================================================================
    # Unvoiced, unaspirated: ट/ട
    "tt": "TTA",      # Doubled to indicate retroflex in informal writing
    "t": "TTA",       # Ambiguous — could be dental or retroflex

    # Unvoiced, aspirated: ठ/ഠ
    "tth": "TTHA",

    # Voiced, unaspirated: ड/ഡ
    "dd": "DDA",
    "d": "DDA",       # Ambiguous — handled by context

    # Voiced, aspirated: ढ/ഢ
    "ddh": "DDHA",

    # Retroflex nasal: ण/ണ
    "nn": "NNA",      # Doubled N often indicates retroflex

    # ===================================================================
    # DENTAL ROW (tongue on teeth: t, d, n)
    # ===================================================================
    # Unvoiced, unaspirated: त/ത
    "th": "THA",      # CRITICAL: In Indic, 'th' = aspirated dental, NOT English 'th'!
    # This is one of the biggest sources of confusion.
    # "Thakur" — the 'th' is NOT like 'the', it's like 't' with a breath.

    # Unvoiced, aspirated: थ/ഥ
    # 'th' is already mapped above — in practice, both dental-unaspirated
    # and dental-aspirated get written as 'th' in romanization.

    # Voiced, unaspirated: द/ദ
    # 'd' is already mapped to DDA (retroflex) above.
    # The tokenizer handles dental vs retroflex disambiguation.

    # Voiced, aspirated: ध/ധ
    "dh": "DHA",
    "dha": "DHA",

    # Dental nasal: न/ന
    "n": "NA",        # Plain 'n' defaults to dental

    # ===================================================================
    # LABIAL ROW (lips: p, b, m)
    # ===================================================================
    # Unvoiced, unaspirated: प/പ
    "p": "PA",

    # Unvoiced, aspirated: फ/ഫ
    "ph": "PHA",
    "f": "PHA",       # 'f' in Indic names is usually फ/ഫ (e.g., "Faisal" → "Phaisal")

    # Voiced, unaspirated: ब/ബ
    "b": "BA",

    # Voiced, aspirated: भ/ഭ
    "bh": "BHA",
    "bha": "BHA",

    # Labial nasal: म/മ
    "m": "MA",

    # ===================================================================
    # SEMI-VOWELS (approximants)
    # ===================================================================
    "y": "YA",        # य/യ
    "r": "RA",        # र/ര
    "l": "LA",        # ल/ല
    "v": "VA",        # व/വ
    "w": "VA",        # 'w' in Indic names is usually व/വ

    # ===================================================================
    # SIBILANTS AND H
    # ===================================================================
    "sh": "SHA",      # श/ശ — palatal sibilant
    "s": "SA",        # स/സ — dental sibilant
    "h": "HA",        # ह/ഹ

    # ===================================================================
    # COMPOUND CONSONANTS / CLUSTERS
    # ===================================================================
    # These are critical for real-world matching.
    # "Lakshmi" vs "Laxmi": 'ksh' and 'x' both represent क्ष/ക്ഷ
    "ksh": "KSHA",    # The compound consonant क्ष/ക്ഷ
    "x": "KSHA",      # English 'x' often = ksh in Indic names
    "ksh": "KSHA",
    "ks": "KSHA",     # Sometimes written without 'h'
    "cch": "CCHA",    # Geminate palatal stop
    "tr": "TRA",      # Common in names like Chitra/Mitra

    # ===================================================================
    # MALAYALAM-SPECIFIC
    # ===================================================================
    "ll": "LLA",      # ള — retroflex lateral (common in Kerala names)
    "zh": "LLLA",     # ഴ — the unique Malayalam/Tamil sound (Kozhikode)
    "rr": "RRA",      # റ — alveolar trill
}


# ---------------------------------------------------------------------------
# Vowel Romanization → Vowel Label Mapping
# ---------------------------------------------------------------------------
# Multiple romanizations for the same vowel sound.
# Key insight: "Deepak" vs "Dipak" — the 'ee'/'i' is a long/short
# vowel difference that should incur minimal penalty.

VOWEL_MAP: dict[str, str] = {
    # Short A
    "a": "A",
    "u": "U",           # Short U

    # Long AA
    "aa": "AA",
    "ah": "AA",          # Some people write long-a as 'ah'

    # Short I / Long II
    "i": "I",
    "ee": "II",
    "ii": "II",
    "ea": "II",          # "Reena" vs "Rina" — 'ea' often = long i

    # Short U / Long UU
    "oo": "UU",
    "uu": "UU",
    "ou": "UU",          # "Moosa" vs "Musa" — 'oo'/'ou' = long u

    # Short E / Long EE
    "e": "E",
    "ai": "EE",
    "ei": "EE",

    # Short O / Long OO
    "o": "O",
    "au": "OO",
    "ow": "OO",          # "Chowdhury" — 'ow' = long o / au
    "ou": "OO",
}


# ---------------------------------------------------------------------------
# Romanization Equivalence Clusters
# ---------------------------------------------------------------------------
# These group all romanizations that represent the SAME underlying sound.
# Used for quick lookup: if two tokens map to the same cluster, their
# phonetic distance is 0.
#
# This is the data structure that directly encodes your insight about
# Kunhabdulla/Kunjabdulla.

PHONETIC_EQUIVALENCE_CLUSTERS: dict[str, list[str]] = {
    # Palatal nasal — YOUR KEY EXAMPLE
    "NYA":  ["nj", "nh", "ny", "gn", "nha", "nja"],

    # Aspirated pairs — often written interchangeably
    "KHA":  ["kh", "kha"],
    "GHA":  ["gh", "gha"],
    "CHA":  ["chh", "chha"],
    "JHA":  ["jh", "jha"],
    "THA":  ["th", "tha"],
    "DHA":  ["dh", "dha"],
    "PHA":  ["ph", "f", "pha"],
    "BHA":  ["bh", "bha"],

    # Sibilants — 'sh'/'s' confusion is very common
    "SHA":  ["sh", "shi"],
    "SA":   ["s", "si"],

    # V/W interchange — universal in Indic names
    "VA":   ["v", "w"],

    # Malayalam retroflex L
    "LLA":  ["ll", "l"],

    # The 'zh' sound unique to Malayalam/Tamil
    "LLLA": ["zh", "zha"],

    # Compound consonant: Lakshmi/Laxmi — CRITICAL for real-world
    "KSHA": ["ksh", "x", "ks"],

    # J/Z interchange — common in Urdu-origin Indic names
    "JA":   ["j", "z"],
}

# Build reverse lookup: romanization → cluster name
_ROMANIZATION_TO_CLUSTER: dict[str, str] = {}
for cluster_name, romanizations in PHONETIC_EQUIVALENCE_CLUSTERS.items():
    for rom in romanizations:
        _ROMANIZATION_TO_CLUSTER[rom] = cluster_name


def are_phonetically_equivalent(rom_a: str, rom_b: str) -> bool:
    """Check if two romanized tokens represent the same sound.

    This is the fast path: before computing any distance, we check if
    both romanizations map to the same phonetic cluster.

    Args:
        rom_a: First romanized token (e.g., 'nh')
        rom_b: Second romanized token (e.g., 'nj')

    Returns:
        True if both map to the same underlying Indic sound.

    Examples:
        >>> are_phonetically_equivalent('nh', 'nj')
        True   # Both are ഞ (palatal nasal)
        >>> are_phonetically_equivalent('v', 'w')
        True   # Both are व/വ
        >>> are_phonetically_equivalent('k', 'g')
        False  # Different voicing
    """
    cluster_a = _ROMANIZATION_TO_CLUSTER.get(rom_a.lower())
    cluster_b = _ROMANIZATION_TO_CLUSTER.get(rom_b.lower())

    if cluster_a is None or cluster_b is None:
        return False

    return cluster_a == cluster_b


def romanization_to_phoneme_label(token: str) -> str | None:
    """Convert a romanized token to its canonical phoneme label.

    Args:
        token: A romanized consonant token (e.g., 'nj', 'sh', 'k').

    Returns:
        Phoneme label (e.g., 'NYA', 'SHA', 'KA') or None if not recognized.
    """
    return CONSONANT_MAP.get(token.lower())


# ---------------------------------------------------------------------------
# Vowel Length Equivalence Groups
# ---------------------------------------------------------------------------
# "Deepak" vs "Dipak": 'ee' and 'i' are long/short versions of the
# SAME vowel. The person is the same — only the vowel length differs.
# These groups let us detect when two vowel romanizations are the
# same vowel at different lengths.

VOWEL_LENGTH_GROUPS: dict[str, list[str]] = {
    "A_GROUP":  ["a", "aa", "ah"],           # अ/आ — short/long A
    "I_GROUP":  ["i", "ee", "ii", "ea"],     # इ/ई — short/long I
    "U_GROUP":  ["u", "oo", "uu", "ou"],     # उ/ऊ — short/long U
    "E_GROUP":  ["e", "ai", "ei"],           # ए — short/long E
    "O_GROUP":  ["o", "au", "ow"],           # ओ — short/long O
}

# Build reverse lookup: vowel romanization → group name
_VOWEL_TO_GROUP: dict[str, str] = {}
for group_name, romanizations in VOWEL_LENGTH_GROUPS.items():
    for rom in romanizations:
        _VOWEL_TO_GROUP[rom] = group_name


def are_vowels_equivalent(vowel_a: str, vowel_b: str) -> bool:
    """Check if two vowel romanizations represent the same vowel quality.

    They may differ in length (short vs long) but represent the same
    underlying vowel. This is critical for matching "Deepak"/"Dipak",
    "Moosa"/"Musa", etc.

    Args:
        vowel_a: First vowel token (e.g., 'ee')
        vowel_b: Second vowel token (e.g., 'i')

    Returns:
        True if both vowels have the same quality (differ only in length).

    Examples:
        >>> are_vowels_equivalent('ee', 'i')
        True   # Both are the I vowel (long vs short)
        >>> are_vowels_equivalent('oo', 'u')
        True   # Both are the U vowel
        >>> are_vowels_equivalent('a', 'i')
        False  # Different vowel quality
    """
    group_a = _VOWEL_TO_GROUP.get(vowel_a.lower())
    group_b = _VOWEL_TO_GROUP.get(vowel_b.lower())

    if group_a is None or group_b is None:
        return False

    return group_a == group_b


# ---------------------------------------------------------------------------
# Common Indic Name Prefixes/Suffixes
# ---------------------------------------------------------------------------
# These are compound name elements common in Kerala and other regions.
# "Kunhabdulla" = "Kunhi" (diminutive) + "Abdulla"
# Recognizing these helps us match compound vs split forms.

COMPOUND_PREFIXES: dict[str, list[str]] = {
    # Kerala Muslim diminutive prefix — all forms of "little/young"
    "kunju": ["kunhi", "kunji", "kunhu", "kunju", "kunj"],

    # Common Kerala name prefixes
    "pokkar": ["pokker", "pokkar", "pocker"],
    "umar": ["ummer", "ummar", "umar", "omar", "omer"],
    "muhammed": [
        "mohammed", "mohammad", "muhammed", "muhammad",
        "mohamad", "mohamed", "mohd", "muhd", "md",
    ],
    "abdul": ["abdal", "abd", "abdel"],
    "abubakar": [
        "abubaker", "aboobacker", "aboobucker", "abubucker",
        "abubakkar", "aboobaker", "abubakr",
    ],
    "ibrahim": ["ebrahim", "ibraheem", "brahim"],
    "ismail": ["esmail", "ismayil", "ishmael"],
    "hussain": ["hossain", "husain", "hussein", "husein"],
    "rashid": ["rasheed", "rasheed", "rashiid"],
    "hameed": ["hamid", "haamid", "hameed"],
    "sulaiman": ["suleiman", "suleyman", "solaman", "solomon"],
    "haneefa": ["hanifa", "haneef", "hanif"],
    "ali": ["aly"],
    "fathima": ["fatima", "fathma", "faathima", "fathimah"],
}

# Build reverse lookup: variant → canonical form
CANONICAL_PREFIX: dict[str, str] = {}
for canonical, variants in COMPOUND_PREFIXES.items():
    for variant in variants:
        CANONICAL_PREFIX[variant.lower()] = canonical
    CANONICAL_PREFIX[canonical.lower()] = canonical


# ---------------------------------------------------------------------------
# Name Abbreviation Dictionary
# ---------------------------------------------------------------------------
# Common abbreviations used in Indian databases.
# "Mohd" → "Mohammed", "Dr." → "Doctor", etc.

NAME_ABBREVIATIONS: dict[str, str] = {
    "mohd": "mohammed",
    "muhd": "mohammed",
    "md": "mohammed",
    "mr": "",           # Strip — it's a title, not a name
    "mrs": "",
    "ms": "",
    "dr": "",
    "shri": "",
    "smt": "",
    "sri": "",
    "sree": "",
    "prof": "",
    "haji": "",
    "hajj": "",
    "moulavi": "",
    "thangal": "",
}

