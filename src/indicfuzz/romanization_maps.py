"""
Every way people write Indic sounds in the Latin alphabet.

There is no standard here and there never has been. Mandarin got Pinyin,
state-sanctioned and enforced. Indic languages got whichever spelling a colonial
clerk, a passport office, or somebody's grandfather settled on. So this file
does not implement a scheme. It records what people actually do, and when
several spellings turn out to be the same sound, they all decode to the same
phoneme and the distance between them falls to zero.

Three rules govern the tables, and each one is here because breaking it caused
a bug that nothing caught.

NO CONSONANT PATTERN MAY SWALLOW THE NEXT VOWEL

An earlier version mapped "nha" to NYA. Looks harmless. It meant
"Kunhabdulla" tokenized into eight units while "Kunjabdulla" tokenized into
nine, so the two sequences were already misaligned before the scorer saw them.
The library's headline example, broken by its own lookup table. Consonant
patterns contain consonants, full stop.

CLUSTERS EXPAND, THEY DO NOT FUSE

"ksh" and "x" both yield (KA, SSA), two real phonemes. The previous design
invented a single "KSHA" label instead, and then never added it to the phoneme
table, so every comparison touching it silently fell through to a flat 0.5.
Lakshmi matched Laxmi by luck, through a different code path.

NO KEY APPEARS TWICE

Python takes the last binding on a duplicate dict key without a word of
complaint. This file once bound "c" twice, which made it a palatal and broke
Calicut, and bound "ou" twice, which rebound it from UU to OO and broke
Moosa/Mousa. Nothing failed. The answers were just wrong. There is now a test
that parses this file's AST and fails on any repeated literal key.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Consonant patterns
# ---------------------------------------------------------------------------
# Each pattern maps to a tuple of phoneme labels. The tokenizer applies these
# longest-first, so "ksh" is consumed before "ks" before "k".

CONSONANT_MAP: dict[str, tuple[str, ...]] = {
    # --- Three-character clusters ---
    "ksh": ("KA", "SSA"),     # Lakshmi
    "chh": ("CHA",),          # Chhaya
    "tth": ("TTHA",),
    "ddh": ("DDHA",),
    "shh": ("SSA",),
    "sch": ("SA", "CA"),
    # --- Two-character digraphs ---
    "kh": ("KHA",),
    "gh": ("GHA",),
    "ng": ("NGA",),
    "ch": ("CA",),
    "jh": ("JHA",),
    "sh": ("SHA",),
    "th": ("THA",),
    "dh": ("DHA",),
    "ph": ("PHA",),
    "bh": ("BHA",),
    "zh": ("ZHA",),           # Kozhikode, Tamizh
    "gn": ("NYA",),
    "kn": ("NA",),            # silent k, as in anglicized spellings
    "ks": ("KA", "SSA"),      # Laksmi without the h
    "cq": ("KA",),
    "ck": ("KA",),            # Aboobacker
    "qu": ("KA", "U"),
    # The palatal nasal ഞ / ञ. No standard romanization exists; all four of
    # these appear on real documents for the same sound.
    "nj": ("NYA",),           # Kunjabdulla,  linguistic convention
    "nh": ("NYA",),           # Kunhabdulla,  Malabar convention
    "ny": ("NYA",),           # Kunyabdulla,  ISO/academic
    "gy": ("NYA",),           # rare, from ज्ञ
    # Nasal assimilation. A nasal takes the place of the stop that follows it,
    # and Indic scripts write it that way, so "Thankappan" and "Thangappan"
    # are one name. Decoding "nk" as a dental nasal plus a velar stop would
    # make them two.
    "nk": ("NGA", "KA"),
    "nkh": ("NGA", "KHA"),
    "nch": ("NYA", "CA"),
    "mp": ("MA", "PA"),
    "mb": ("MA", "BA"),
    # Geminates. Doubling in romanization signals either a true geminate or a
    # retroflex; both resolve to a single phoneme here, and the retroflex
    # question costs almost nothing thanks to the coronal overrides.
    "kk": ("KA",),
    "gg": ("GA",),
    "cc": ("CA",),
    "jj": ("JA",),
    "tt": ("TTA",),
    "dd": ("DDA",),
    "nn": ("NNA",),
    "pp": ("PA",),
    "bb": ("BA",),
    "mm": ("MA",),
    "ll": ("LLA",),           # Abdulla, ള in Malayalam
    "rr": ("RRA",),           # റ
    "ss": ("SA",),
    "yy": ("YA",),
    "vv": ("VA",),
    "zz": ("ZA",),
    "ff": ("FA",),
    # --- Single characters ---
    "k": ("KA",),
    "g": ("GA",),
    "c": ("KA",),             # default; tokenizer overrides to CA before e/i/y
    "j": ("JA",),
    "t": ("TA",),
    "d": ("DA",),
    "n": ("NA",),
    "p": ("PA",),
    "b": ("BA",),
    "m": ("MA",),
    "y": ("YA",),
    "r": ("RA",),
    "l": ("LA",),
    "v": ("VA",),
    "w": ("VA",),             # Waseem / Vaseem
    "s": ("SA",),
    "h": ("HA",),
    "f": ("FA",),
    "z": ("ZA",),
    "q": ("QA",),
    "x": ("KA", "SSA"),       # Laxmi
}

# 'c' is genuinely ambiguous in romanized Indic names: "Calicut" opens with a
# velar, "Cetan" with a palatal. English orthography resolves it by the
# following vowel, and that convention carries over.
C_PALATAL_FOLLOWERS = frozenset("eiy")


# ---------------------------------------------------------------------------
# Vowel patterns
# ---------------------------------------------------------------------------

VOWEL_MAP: dict[str, tuple[str, ...]] = {
    # --- Three-character ---
    "aai": ("AA", "I"),
    "eea": ("II", "A"),
    # --- Two-character ---
    "aa": ("AA",),
    "ah": ("AA",),            # Shahnaz, where 'h' marks vowel length
    "ai": ("AI",),
    "au": ("AU",),
    "aw": ("AU",),
    "ay": ("AI",),
    "ea": ("II",),            # Reena / Rina
    "ee": ("II",),            # Deepak / Dipak
    "ei": ("EE",),
    "ey": ("EE",),
    "ie": ("II",),
    "ii": ("II",),
    "oa": ("OO",),
    "oe": ("OO",),
    "oi": ("OO", "I"),
    "oo": ("UU",),            # Moosa / Musa. English 'oo' is a long u
    "ou": ("AU",),            # Choudhary / Chaudhary
    "ow": ("AU",),            # Chowdhury
    "oy": ("OO", "I"),
    "ua": ("U", "A"),
    "ue": ("U", "E"),
    "ui": ("U", "I"),
    "uu": ("UU",),
    # --- Single ---
    "a": ("A",),
    "e": ("E",),
    "i": ("I",),
    "o": ("O",),
    "u": ("U",),
}


# ---------------------------------------------------------------------------
# Honorifics and relational particles
# ---------------------------------------------------------------------------
# These carry no identifying information and appear inconsistently across
# databases, so the name layer removes them before matching. Dropping "bin"
# is what lets "Mohammed bin Rashid" match "Mohammed Rashid".

# Restricted to tokens that are *only ever* titles. The test for inclusion is
# whether anyone is named this. If they are, stripping it deletes real
# identifying content.
#
# Deliberately excluded, and previously present in error: Kumari, Beevi,
# Musaliar, Thangal, Sahib, Haji. Each is a title in some records and a name
# component in others. Fathima Beevi is a person's name, not "Fathima" plus
# an honorific, and stripping them erased tokens that distinguish records.
# They are matched as ordinary tokens instead, where the half-weight penalty
# for an unmatched token already handles their inconsistent presence.
HONORIFICS: frozenset[str] = frozenset({
    "mr", "mrs", "ms", "miss", "dr", "prof", "er", "adv",
    "shri", "sri", "sree", "shree", "smt", "smti",
    "shrimati", "shrimathi", "late",
})

RELATIONAL_PARTICLES: frozenset[str] = frozenset({
    "bin", "binte", "bint", "ibn", "ibne",
    "s/o", "d/o", "w/o", "c/o", "son", "daughter", "wife",
    "al", "el", "ul",
})

# ---------------------------------------------------------------------------
# Abbreviation expansions
# ---------------------------------------------------------------------------
# Restricted to documented, unambiguous clerical abbreviations: forms that
# are never themselves a name. "Mohd" is not the letter M and is not a name,
# so expanding it is safe.
#
# Deliberately excluded: truncations like "Raj", "Krish" or "Venk". Raj is a
# complete name in its own right, and expanding it to Rajan asserts an
# identity between two different people.

ABBREVIATIONS: dict[str, str] = {
    "mohd": "mohammed",
    "muhd": "mohammed",
    "mhd": "mohammed",
    "md": "mohammed",
}


# ---------------------------------------------------------------------------
# On curated name-equivalence tables
# ---------------------------------------------------------------------------
# An earlier revision of this file carried a NAME_VARIANTS table asserting
# that Varghese = Varkey = Vareed = Geevarghese, Thomas = Ouseph, John =
# Ninan, and Krishnan = Kishan = Kannan. Those are wrong. They are distinct
# names, sometimes borne by different members of the same family, and not
# spellings of one name, and the same objection applies to most such lists.
#
# The failure mode is asymmetric and severe. A missed spelling variant costs
# recall, which a lower threshold recovers. A false equivalence asserts that
# two different people are one person, at score 1.0, where no threshold can
# reach it. Sanctions screening and civil registry deduplication are exactly
# the settings where that error is unacceptable.
#
# So there is no equivalence table. Spellings of one name differ phonetically
# by very little and the distance model already scores them high; names that
# merely co-occur in a community do not, and should not. If a deployment
# genuinely needs domain equivalences, they belong in that deployment's
# configuration, where someone owns the consequences, rather than compiled into a
# general-purpose library.
