"""
The sound inventory, and how far apart any two sounds are.

Every number in this file answers one question: if two Indic sounds are
written in the Latin alphabet, how likely is somebody to write them the same
way? That is not the same question a phonetician asks, and the difference is
the reason this module exists.

WHY NOT JUST SUBTRACT ENUM VALUES

An earlier version stored place of articulation in an IntEnum and used
``abs(int(a.place) - int(b.place))``. Clean, fast, and meaningless. It claims
velar-to-labial is exactly four times velar-to-palatal, a ratio that comes
from nothing but the order somebody typed the enum members in.

The deeper mistake was aiming at the wrong target. Vocal-tract distance is not
what we need. Dental /t/ and retroflex /ʈ/ are contrastive phonemes that
Malayalam minimal pairs depend on, and English spells both "t" essentially
every time, so for name matching they cost almost nothing to swap. Velar /k/
and labial /p/ sit no further apart on a feature chart, and nobody has ever
confused them in writing.

So PLACE_DISTANCE and MANNER_DISTANCE are confusion matrices rather than
anatomy, and CONFUSION_OVERRIDES pins the specific pairs where features and
orthographic reality disagree (f/ph, z/j, v/b).

HOW GOOD ARE THESE NUMBERS

They are hand-set. Linguistically defensible, checked against real Kerala and
North Indian spelling habits, and still ultimately one person's judgment.

They are laid out so that judgment can be deleted later. Take a parallel
transliteration corpus, count how often romanization x and romanization y
align against the same native grapheme, set cost to -log P, and every table
below gets replaced by evidence. Nothing outside this module knows or cares
where the numbers came from, which was the point of confining them here.
"""

from __future__ import annotations

from enum import Enum
from typing import NamedTuple


class Place(str, Enum):
    """Where in the vocal tract a consonant is articulated.

    Values are strings, not ints, specifically so that no arithmetic can be
    performed on them by accident and so that no two members can collide
    into an alias the way ``PALATO_ALVEOLAR = 1`` silently aliased
    ``PALATAL = 1`` in the previous design.
    """

    VELAR = "velar"
    UVULAR = "uvular"
    PALATAL = "palatal"
    RETROFLEX = "retroflex"
    ALVEOLAR = "alveolar"
    DENTAL = "dental"
    LABIODENTAL = "labiodental"
    LABIAL = "labial"
    GLOTTAL = "glottal"


class Manner(str, Enum):
    """How the airflow is shaped."""

    STOP = "stop"
    AFFRICATE = "affricate"
    NASAL = "nasal"
    FRICATIVE = "fricative"
    APPROXIMANT = "approximant"
    LATERAL = "lateral"
    FLAP = "flap"
    TRILL = "trill"


class Phoneme(NamedTuple):
    """A consonant's articulatory description."""

    place: Place
    manner: Manner
    voiced: bool
    aspirated: bool


class Vowel(NamedTuple):
    """A vowel's articulatory description.

    height:   0 = low (a), 1 = mid (e, o), 2 = high (i, u)
    backness: 0 = front (i, e), 1 = central (a), 2 = back (u, o)
    """

    height: float
    backness: float
    rounded: bool
    long: bool


# ---------------------------------------------------------------------------
# Consonant inventory
# ---------------------------------------------------------------------------
# The 25-item stop grid is the structure every Brahmi script shares, followed
# by semivowels, sibilants, Dravidian additions, and the Perso-Arabic imports
# that appear constantly in South Asian Muslim names.

_V, _U = Place.VELAR, Place.UVULAR
_P, _RT, _AL = Place.PALATAL, Place.RETROFLEX, Place.ALVEOLAR
_D, _LD, _L, _G = Place.DENTAL, Place.LABIODENTAL, Place.LABIAL, Place.GLOTTAL

_ST, _AF, _NS, _FR = Manner.STOP, Manner.AFFRICATE, Manner.NASAL, Manner.FRICATIVE
_AP, _LT, _FL, _TR = Manner.APPROXIMANT, Manner.LATERAL, Manner.FLAP, Manner.TRILL

# fmt: off
PHONEME_TABLE: dict[str, Phoneme] = {
    # --- Velar row: क ख ग घ ङ / ക ഖ ഗ ഘ ങ ---
    "KA":    Phoneme(_V,  _ST, False, False),
    "KHA":   Phoneme(_V,  _ST, False, True),
    "GA":    Phoneme(_V,  _ST, True,  False),
    "GHA":   Phoneme(_V,  _ST, True,  True),
    "NGA":   Phoneme(_V,  _NS, True,  False),

    # --- Palatal row: च छ ज झ ञ / ച ഛ ജ ഝ ഞ ---
    # Articulated as affricates, not plain stops: "ch" in Chandra is /tʃ/.
    "CA":    Phoneme(_P,  _AF, False, False),
    "CHA":   Phoneme(_P,  _AF, False, True),
    "JA":    Phoneme(_P,  _AF, True,  False),
    "JHA":   Phoneme(_P,  _AF, True,  True),
    "NYA":   Phoneme(_P,  _NS, True,  False),   # ഞ / ञ, the Kunhi/Kunji sound

    # --- Retroflex row: ट ठ ड ढ ण / ട ഠ ഡ ഢ ണ ---
    "TTA":   Phoneme(_RT, _ST, False, False),
    "TTHA":  Phoneme(_RT, _ST, False, True),
    "DDA":   Phoneme(_RT, _ST, True,  False),
    "DDHA":  Phoneme(_RT, _ST, True,  True),
    "NNA":   Phoneme(_RT, _NS, True,  False),

    # --- Dental row: त थ द ध न / ത ഥ ദ ധ ന ---
    "TA":    Phoneme(_D,  _ST, False, False),
    "THA":   Phoneme(_D,  _ST, False, True),
    "DA":    Phoneme(_D,  _ST, True,  False),
    "DHA":   Phoneme(_D,  _ST, True,  True),
    "NA":    Phoneme(_D,  _NS, True,  False),

    # --- Labial row: प फ ब भ म / പ ഫ ബ ഭ മ ---
    "PA":    Phoneme(_L,  _ST, False, False),
    "PHA":   Phoneme(_L,  _ST, False, True),
    "BA":    Phoneme(_L,  _ST, True,  False),
    "BHA":   Phoneme(_L,  _ST, True,  True),
    "MA":    Phoneme(_L,  _NS, True,  False),

    # --- Semivowels ---
    "YA":    Phoneme(_P,  _AP, True,  False),
    "RA":    Phoneme(_AL, _FL, True,  False),
    "LA":    Phoneme(_D,  _LT, True,  False),
    "VA":    Phoneme(_LD, _AP, True,  False),

    # --- Sibilants and h ---
    "SHA":   Phoneme(_P,  _FR, False, False),   # श / ശ
    "SSA":   Phoneme(_RT, _FR, False, False),   # ष / ഷ
    "SA":    Phoneme(_AL, _FR, False, False),   # स / സ
    "HA":    Phoneme(_G,  _FR, True,  False),

    # --- Dravidian additions ---
    "LLA":   Phoneme(_RT, _LT, True,  False),   # ള / ள  retroflex lateral
    "ZHA":   Phoneme(_RT, _AP, True,  False),   # ഴ / ழ  (Kozhikode, Tamizh)
    "RRA":   Phoneme(_AL, _TR, True,  False),   # റ / ற  alveolar trill
    "NNNA":  Phoneme(_AL, _NS, True,  False),   # ന(alveolar) / ன

    # --- Perso-Arabic imports (Urdu-influenced names) ---
    "QA":    Phoneme(_U,  _ST, False, False),   # क़  Qadir, Ishaq
    "KHHA":  Phoneme(_U,  _FR, False, False),   # ख़  Khan (for some speakers)
    "GHHA":  Phoneme(_U,  _FR, True,  False),   # ग़  Ghalib
    "ZA":    Phoneme(_AL, _FR, True,  False),   # ज़  Zahir, Riaz
    "FA":    Phoneme(_LD, _FR, False, False),   # फ़  Farooq, Irfan
    "ZHHA":  Phoneme(_P,  _FR, True,  False),   # ژ   rare
}
# fmt: on


# ---------------------------------------------------------------------------
# Place confusion matrix
# ---------------------------------------------------------------------------
# Read as: how likely are two places to be spelled identically when a name is
# romanized? 0.0 = always interchangeable, 1.0 = never confused.
# Unlisted pairs default to _DEFAULT_PLACE_DISTANCE.

_DEFAULT_PLACE_DISTANCE = 0.95

_PLACE_PAIRS: dict[tuple[Place, Place], float] = {
    # The coronal cluster. This is the single most important entry in the
    # file: Indic distinguishes dental, retroflex and alveolar, and English
    # orthography collapses all three onto "t", "d", "n", "l", "s". A matcher
    # that charges real cost here fails on essentially every Indian name.
    (_D, _RT): 0.10,
    (_D, _AL): 0.12,
    (_RT, _AL): 0.12,
    # Sibilant space: श/ष/स are freely confused ("Shashi"/"Sasi"/"Sashi").
    (_P, _RT): 0.35,
    (_P, _AL): 0.40,
    # Labial space: p/f, b/v, v/w all interchange in Indic romanization.
    (_L, _LD): 0.15,
    # Back-of-mouth space: k/q, kh/x are Urdu spelling variants.
    (_V, _U): 0.08,
    (_U, _G): 0.35,
    (_V, _G): 0.45,
    # Genuinely distant pairs.
    (_V, _P): 0.65,
    (_V, _RT): 0.85,
    (_V, _AL): 0.85,
    (_V, _D): 0.90,
    (_V, _L): 1.00,
    (_V, _LD): 1.00,
    (_P, _D): 0.80,
    (_P, _L): 1.00,
    (_P, _LD): 0.95,
    (_P, _G): 0.75,
    (_RT, _L): 0.95,
    (_RT, _LD): 0.90,
    (_RT, _G): 0.85,
    (_AL, _L): 0.90,
    (_AL, _LD): 0.80,
    (_AL, _G): 0.75,
    (_D, _L): 0.90,
    (_D, _LD): 0.80,
    (_D, _G): 0.85,
    (_L, _G): 0.90,
    (_LD, _G): 0.75,
    (_U, _P): 0.75,
    (_U, _RT): 0.90,
    (_U, _AL): 0.90,
    (_U, _D): 0.92,
    (_U, _L): 1.00,
    (_U, _LD): 1.00,
}

# ---------------------------------------------------------------------------
# Manner confusion matrix
# ---------------------------------------------------------------------------

_DEFAULT_MANNER_DISTANCE = 0.85

_MANNER_PAIRS: dict[tuple[Manner, Manner], float] = {
    (_ST, _AF): 0.25,   # t/ch boundary blurs across regional pronunciations
    (_AF, _FR): 0.35,   # ch/sh, j/zh
    (_ST, _FR): 0.65,
    (_FL, _TR): 0.10,   # र vs റ, both written "r"
    (_LT, _FL): 0.45,   # l/r interchange (Dravidian ḷ/ṛ)
    (_LT, _TR): 0.50,
    (_AP, _LT): 0.40,   # ഴ behaves as both
    (_AP, _FL): 0.50,
    (_AP, _TR): 0.55,
    (_AP, _FR): 0.55,   # v/f, y/j
    (_NS, _LT): 0.70,
    (_NS, _AP): 0.75,
    (_NS, _ST): 0.85,
    (_NS, _AF): 0.85,
    (_NS, _FL): 0.80,
    (_NS, _TR): 0.80,
    (_NS, _FR): 0.90,
    (_ST, _LT): 0.90,
    (_ST, _AP): 0.85,
    (_ST, _FL): 0.85,
    (_ST, _TR): 0.85,
    (_AF, _LT): 0.90,
    (_AF, _AP): 0.70,
    (_AF, _FL): 0.85,
    (_AF, _TR): 0.85,
    (_FR, _LT): 0.80,
    (_FR, _FL): 0.80,
    (_FR, _TR): 0.80,
}


def _symmetrize(pairs: dict) -> dict:
    """Expand a half-filled pair table into a full symmetric lookup."""
    out: dict = {}
    for (a, b), value in pairs.items():
        out[(a, b)] = value
        out[(b, a)] = value
    return out


PLACE_DISTANCE = _symmetrize(_PLACE_PAIRS)
MANNER_DISTANCE = _symmetrize(_MANNER_PAIRS)


# ---------------------------------------------------------------------------
# Combining the feature dimensions
# ---------------------------------------------------------------------------
# The dimensions compound rather than add. Read each (1 - d) term as "how
# confusable the pair is along this dimension"; a pair is confusable overall
# only if it is confusable on every dimension at once, so the terms multiply:
#
#     distance = 1 - (1-place) * (1-manner) * (1-voicing) * (1-aspiration)
#
# An additive form gets this badly wrong at the extremes. /r/ and /s/ are both
# alveolar, so an additive score charges only the manner term and lands near
# 0.28, yet no one has ever written "Rajesh" as "Sajesh". Multiplying makes
# a maximal difference on any single dimension dominate, which matches how
# spelling confusion actually behaves, while leaving the small penalties
# almost unchanged: k/g still costs 0.12 and k/kh still costs 0.08.

_VOICING_PENALTY = 0.12      # k/g, t/d: real, but varied often enough to forgive
_ASPIRATION_PENALTY = 0.08   # k/kh: the single most common Indic variation


# ---------------------------------------------------------------------------
# Pairs the feature decomposition gets wrong
# ---------------------------------------------------------------------------
# Where orthographic reality and articulatory features disagree, reality wins.
# Each entry here is a claim about how Indian names are actually spelled.

_OVERRIDE_PAIRS: dict[tuple[str, str], float] = {
    # Perso-Arabic vs native spellings of the same sound.
    ("FA", "PHA"): 0.05,     # Irfan / Irphan, Faisal / Phaisal
    ("ZA", "JA"): 0.10,      # Riaz / Riaj, Zahir / Jahir
    ("QA", "KA"): 0.05,      # Ishaq / Ishak, Qadir / Kadir
    ("KHHA", "KHA"): 0.05,
    ("GHHA", "GA"): 0.12,
    ("GHHA", "GHA"): 0.10,
    ("ZHHA", "JA"): 0.20,
    # Coronal collapse, pushed below what place distance alone would give.
    ("TA", "TTA"): 0.08,
    ("DA", "DDA"): 0.08,
    ("THA", "TTHA"): 0.08,
    ("DHA", "DDHA"): 0.08,
    ("NA", "NNA"): 0.06,
    ("NA", "NNNA"): 0.05,
    ("NNA", "NNNA"): 0.06,
    ("LA", "LLA"): 0.08,
    ("RA", "RRA"): 0.06,
    # Sibilants. The three-way श/ष/स distinction is not maintained by most
    # speakers and is not maintained at all in spelling.
    ("SHA", "SSA"): 0.08,
    ("SA", "SSA"): 0.15,
    ("SA", "SHA"): 0.15,     # Sasi / Shashi, Sivan / Shivan, Santosh / Shanthosh
    ("SA", "ZA"): 0.25,
    # Labials. Arabic has no /p/, so Arabic-origin names entering Indic
    # languages swap p and f freely in both directions: Pathumma / Fathumma.
    ("VA", "BA"): 0.22,      # Bengali/Odia b~v: Vijay / Bijoy, Vasu / Basu
    ("PA", "FA"): 0.30,
    ("PA", "PHA"): 0.08,
    ("BA", "FA"): 0.45,
    ("VA", "FA"): 0.40,
    # The Dravidian ഴ has no stable romanization: zh, l, r, and silence all
    # occur (Kozhikode / Kolikode / Korikode).
    ("ZHA", "LLA"): 0.22,
    ("ZHA", "LA"): 0.30,
    ("ZHA", "RA"): 0.40,
    # Liquid interchange, common in Dravidian names.
    ("RA", "LA"): 0.45,
    ("LLA", "RRA"): 0.45,
    # Nasal place assimilation: anusvara surfaces as whichever nasal follows,
    # so nasals interchange far more freely than their places suggest.
    ("NA", "MA"): 0.35,
    ("NA", "NGA"): 0.28,
    ("NA", "NYA"): 0.28,
    ("MA", "NGA"): 0.45,
    ("MA", "NYA"): 0.45,
    ("NGA", "NYA"): 0.30,
    ("NNA", "NYA"): 0.30,
    # Semivowel/affricate: Bengali "Jogesh" for "Yogesh".
    ("YA", "JA"): 0.35,
    ("YA", "II"): 0.30,
    # h is weakly articulated and often dropped or added entirely.
    ("HA", "GHA"): 0.50,
    ("HA", "KHA"): 0.45,
}

CONFUSION_OVERRIDES = _symmetrize(_OVERRIDE_PAIRS)


def phoneme_distance(label_a: str, label_b: str) -> float:
    """Distance between two consonant phonemes, in [0.0, 1.0].

    0.0 means the two are written interchangeably in practice; 1.0 means a
    substitution that effectively never happens by accident.

    Args:
        label_a: Phoneme label, e.g. ``"KA"``.
        label_b: Phoneme label, e.g. ``"GA"``.

    Returns:
        Distance in [0.0, 1.0]. Unknown labels return 0.0 if equal and
        ``_DEFAULT_PLACE_DISTANCE`` otherwise, so an unrecognized symbol
        never silently reads as a match.
    """
    if label_a == label_b:
        return 0.0

    override = CONFUSION_OVERRIDES.get((label_a, label_b))
    if override is not None:
        return override

    pa = PHONEME_TABLE.get(label_a)
    pb = PHONEME_TABLE.get(label_b)
    if pa is None or pb is None:
        return _DEFAULT_PLACE_DISTANCE

    if pa.place == pb.place:
        place_d = 0.0
    else:
        place_d = PLACE_DISTANCE.get((pa.place, pb.place), _DEFAULT_PLACE_DISTANCE)

    if pa.manner == pb.manner:
        manner_d = 0.0
    else:
        manner_d = MANNER_DISTANCE.get((pa.manner, pb.manner), _DEFAULT_MANNER_DISTANCE)

    confusability = (1.0 - place_d) * (1.0 - manner_d)
    if pa.voiced != pb.voiced:
        confusability *= 1.0 - _VOICING_PENALTY
    if pa.aspirated != pb.aspirated:
        confusability *= 1.0 - _ASPIRATION_PENALTY

    return max(0.0, min(1.0, 1.0 - confusability))


# ---------------------------------------------------------------------------
# Vowel inventory
# ---------------------------------------------------------------------------
# Vowels carry less identifying weight than consonants in Indic name matching:
# romanization of vowel length is almost unconstrained (Deepak/Dipak/Deepack)
# and schwa is deleted unpredictably. They are scored, but at reduced mass.

VOWEL_TABLE: dict[str, Vowel] = {
    "A":  Vowel(height=0.0, backness=1.0, rounded=False, long=False),
    "AA": Vowel(height=0.0, backness=1.0, rounded=False, long=True),
    "I":  Vowel(height=2.0, backness=0.0, rounded=False, long=False),
    "II": Vowel(height=2.0, backness=0.0, rounded=False, long=True),
    "U":  Vowel(height=2.0, backness=2.0, rounded=True,  long=False),
    "UU": Vowel(height=2.0, backness=2.0, rounded=True,  long=True),
    "E":  Vowel(height=1.0, backness=0.0, rounded=False, long=False),
    "EE": Vowel(height=1.0, backness=0.0, rounded=False, long=True),
    "AI": Vowel(height=0.5, backness=0.5, rounded=False, long=True),
    "O":  Vowel(height=1.0, backness=2.0, rounded=True,  long=False),
    "OO": Vowel(height=1.0, backness=2.0, rounded=True,  long=True),
    "AU": Vowel(height=0.5, backness=1.5, rounded=True,  long=True),
    "RI": Vowel(height=1.5, backness=1.0, rounded=False, long=False),  # vocalic ऋ
}

_VOWEL_AXIS_SCALE = 0.90       # a maximal difference on one axis is near-total
_VOWEL_ROUNDING_PENALTY = 0.08
_VOWEL_LENGTH_PENALTY = 0.04   # deliberately tiny: see Deepak/Dipak


def vowel_distance(label_a: str, label_b: str) -> float:
    """Distance between two vowels, in [0.0, 1.0].

    Height and backness compound for the same reason place and manner do: an
    additive form rated /u/ against /iː/ at only 0.48, because they share a
    height, which made Suma and Seema look like the same name.

    Length differences are charged almost nothing, because Indic romanization does
    not reliably encode vowel length, which is the whole of Deepak/Dipak.
    """
    if label_a == label_b:
        return 0.0

    va = VOWEL_TABLE.get(label_a)
    vb = VOWEL_TABLE.get(label_b)
    if va is None or vb is None:
        return 0.6

    height_d = abs(va.height - vb.height) / 2.0
    backness_d = abs(va.backness - vb.backness) / 2.0

    confusability = (
        (1.0 - _VOWEL_AXIS_SCALE * height_d)
        * (1.0 - _VOWEL_AXIS_SCALE * backness_d)
    )
    if va.rounded != vb.rounded:
        confusability *= 1.0 - _VOWEL_ROUNDING_PENALTY
    if va.long != vb.long:
        confusability *= 1.0 - _VOWEL_LENGTH_PENALTY

    return max(0.0, min(1.0, 1.0 - confusability))


def get_phoneme(label: str) -> Phoneme | None:
    """Look up a consonant's articulatory description by label."""
    return PHONEME_TABLE.get(label)


def get_vowel(label: str) -> Vowel | None:
    """Look up a vowel's articulatory description by label."""
    return VOWEL_TABLE.get(label)
