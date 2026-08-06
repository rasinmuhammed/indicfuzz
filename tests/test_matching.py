"""End-to-end matching behaviour: scores, structure, and search."""

from __future__ import annotations

import pytest

import indicfuzz
from indicfuzz import NameIndex, extract, extract_one, parse_name, ratio, word_ratio


# ---------------------------------------------------------------------------
# Score invariants
# ---------------------------------------------------------------------------

NAMES = [
    "Kunhabdulla", "Rajesh Kumar", "Lakshmi", "Mohd. Rasheed",
    "കുഞ്ഞബ്ദുള്ള", "राजेश", "S. Ravi", "", "...", "Fathima Beevi",
]


@pytest.mark.parametrize("name", NAMES)
def test_identity(name: str) -> None:
    assert ratio(name, name) == 1.0


@pytest.mark.parametrize("a", NAMES)
@pytest.mark.parametrize("b", NAMES)
def test_symmetry_and_range(a: str, b: str) -> None:
    forward = ratio(a, b)
    assert 0.0 <= forward <= 1.0
    assert forward == ratio(b, a)


def test_empty_and_degenerate_input() -> None:
    assert ratio("", "") == 1.0
    assert ratio("Rajesh", "") == 0.0
    assert ratio("", "Rajesh") == 0.0
    assert ratio("...", "...") == 1.0
    assert ratio("Rajesh", "!!!") == 0.0


def test_case_and_whitespace_are_irrelevant() -> None:
    assert ratio("RAJESH KUMAR", "rajesh kumar") == 1.0
    assert ratio("  Rajesh   Kumar  ", "Rajesh Kumar") == 1.0


# ---------------------------------------------------------------------------
# The cases the library exists for
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "a,b",
    [
        ("Kunhabdulla", "Kunjabdulla"),
        ("Choudhary", "Chowdhury"),
        ("Lakshmi", "Laxmi"),
        ("Deepak", "Dipak"),
        ("Moosa", "Musa"),
        ("Sreekumar", "Srikumar"),
        ("Irfan", "Irphan"),
        ("Ishaq", "Ishak"),
        ("Waseem", "Vaseem"),
        ("Rasheed", "Rashid"),
    ],
)
def test_known_variants_score_high(a: str, b: str) -> None:
    assert ratio(a, b) >= 0.85, f"{a} vs {b} = {ratio(a, b)}"


@pytest.mark.parametrize(
    "a,b",
    [
        ("Rajesh", "Suresh"),
        ("Anil", "Sunil"),
        ("Amit", "Sumit"),
        ("Priya", "Pooja"),
        ("Lakshmi", "Abubakar"),
        ("Rajesh Kumar", "Fathima Beevi"),
    ],
)
def test_different_names_score_low(a: str, b: str) -> None:
    assert ratio(a, b) <= 0.75, f"{a} vs {b} = {ratio(a, b)}"


def test_variants_outscore_non_variants() -> None:
    """The ordering matters more than any absolute score."""
    assert ratio("Kunhabdulla", "Kunjabdulla") > ratio("Rajesh", "Ramesh")
    assert ratio("Deepak", "Dipak") > ratio("Deepa", "Deepak")
    assert ratio("Lakshmi", "Laxmi") > ratio("Lakshmi", "Lakshman")


# ---------------------------------------------------------------------------
# Cross-script
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "native,roman",
    [
        ("കുഞ്ഞബ്ദുള്ള", "Kunhabdulla"),
        ("രാജേഷ്", "Rajesh"),
        ("गोपाल", "Gopal"),
        ("राजेश कुमार", "Rajesh Kumar"),
        ("ಗಣೇಶ್", "Ganesh"),
    ],
)
def test_cross_script_matching(native: str, roman: str) -> None:
    assert ratio(native, roman) >= 0.80, f"{native} vs {roman} = {ratio(native, roman)}"


def test_cross_script_negatives_stay_low() -> None:
    assert ratio("രാജേഷ്", "Ramesh") < ratio("രാജേഷ്", "Rajesh")


# ---------------------------------------------------------------------------
# Structural layer
# ---------------------------------------------------------------------------

def test_parse_name_strips_noise() -> None:
    assert [t.text for t in parse_name("Shri Mohd. Rasheed")] == ["mohammed", "rasheed"]
    assert [t.text for t in parse_name("Mohammed bin Rashid")] == ["mohammed", "rashid"]
    assert [t.text for t in parse_name("Dr. Priya Menon")] == ["priya", "menon"]
    assert [t.text for t in parse_name("Rajesh Kumar s/o Gopalan")] == [
        "rajesh", "kumar", "gopalan",
    ]


@pytest.mark.parametrize(
    "name", ["Kumari", "Beevi", "Musaliar", "Thangal", "Haji", "Sahib"]
)
def test_name_components_are_not_stripped_as_honorifics(name: str) -> None:
    """Tokens that are titles in some records and names in others must survive.

    These were all in the honorific list. Fathima Beevi is a person's name, not
    "Fathima" plus a title, and stripping "Kumari" made it score 0.0 against
    "Kumar", an identical prefix scoring as a total mismatch.
    """
    assert [t.text for t in parse_name(name)] == [name.lower()]


def test_stripping_does_not_erase_a_whole_name() -> None:
    assert ratio("Kumar", "Kumari") > 0.85
    assert ratio("Fathima Beevi", "Fathima Beevi") == 1.0
    assert parse_name("Kumari Beevi")


def test_initials_are_identified() -> None:
    tokens = parse_name("A. K. Antony")
    assert [t.is_initial for t in tokens] == [True, True, False]


def test_word_order_is_irrelevant() -> None:
    assert ratio("Kumar S.", "S. Kumar") == 1.0
    assert ratio("Rajesh Kumar", "Kumar Rajesh") == 1.0
    assert ratio("Gopalan Nair", "Nair Gopalan") == 1.0


def test_initials_match_compatible_words() -> None:
    assert ratio("S. Ravi", "Sundar Ravi") > 0.85
    assert ratio("A. Ravi", "B. Ravi") < ratio("A. Ravi", "A. Ravi")


def test_initials_do_not_match_incompatible_words() -> None:
    assert ratio("S. Ravi", "Mohammed Ravi") < ratio("S. Ravi", "Sundar Ravi")


def test_missing_token_is_penalized_but_not_fatal() -> None:
    score = ratio("Suresh", "Suresh Kumar")
    assert 0.60 < score < 1.0


def test_abbreviations_expand() -> None:
    assert ratio("Mohd. Rasheed", "Mohammed Rasheed") >= 0.95
    assert ratio("Md Iqbal", "Mohammed Iqbal") >= 0.95


def test_truncations_are_not_treated_as_abbreviations() -> None:
    """Raj is a name, not short for Rajan; asserting otherwise merges people."""
    assert ratio("Raj", "Rajan") < 1.0


# ---------------------------------------------------------------------------
# Blocking and search
# ---------------------------------------------------------------------------

def test_blocking_classes_have_distinct_codes() -> None:
    """Two classes the model keeps apart must not share a code.

    Naming each class after its representative's initial letter merged
    {NA,NNA,NNNA}, {NGA} and {NYA} into a single code: the same aliasing
    failure as the original Place enum, one layer up.
    """
    from indicfuzz.index import KEY_CLASSES
    from indicfuzz.phonology import phoneme_distance

    for label_a, code_a in KEY_CLASSES.items():
        for label_b, code_b in KEY_CLASSES.items():
            if code_a == code_b:
                continue
            # Different codes must mean genuinely distant phonemes.
            assert phoneme_distance(label_a, label_b) > 0.25


def test_blocking_key_agrees_with_the_distance_model() -> None:
    """Anything the scorer calls confusable must share a blocking class.

    A key that disagrees with the model loses recall silently: the pair is
    never scored, so no threshold can recover it. FA and PHA are 0.05 apart
    and previously landed in different classes, so Irfan never met Irphan.
    """
    from indicfuzz.index import KEY_CLASSES
    from indicfuzz.phonology import PHONEME_TABLE, phoneme_distance

    for label_a in PHONEME_TABLE:
        for label_b in PHONEME_TABLE:
            if phoneme_distance(label_a, label_b) <= 0.25:
                assert KEY_CLASSES[label_a] == KEY_CLASSES[label_b], (
                    f"{label_a}/{label_b} are confusable but block differently"
                )


@pytest.mark.parametrize(
    "a,b",
    [
        ("Kunhabdulla", "Kunjabdulla"),
        ("Lakshmi", "Laxmi"),
        ("Choudhary", "Chowdhury"),
        ("Irfan", "Irphan"),
        ("Ganesh", "Ganesan"),
        ("Sudhakaran", "Sudhakar"),
        ("Deepak", "Dipak"),
        ("Waseem", "Vaseem"),
        ("Ishaq", "Ishak"),
        ("Sivadasan", "Shivadasan"),
        ("കുഞ്ഞബ്ദുള്ള", "Kunhabdulla"),
        ("രാജേഷ്", "Rajesh"),
    ],
)
def test_blocking_retains_known_variants(a: str, b: str) -> None:
    """Blocking must not drop a pair the scorer would have matched."""
    assert indicfuzz.blocking_keys(a) & indicfuzz.blocking_keys(b), (
        f"{a} and {b} share no blocking key"
    )


def test_phonetic_key_is_stable_across_spellings() -> None:
    assert indicfuzz.phonetic_key("Kunhabdulla") == indicfuzz.phonetic_key("Kunjabdulla")
    assert indicfuzz.phonetic_key("Lakshmi") == indicfuzz.phonetic_key("Laxmi")
    assert indicfuzz.phonetic_key("Choudhary") == indicfuzz.phonetic_key("Chowdhury")
    assert indicfuzz.phonetic_key("Irfan") == indicfuzz.phonetic_key("Irphan")


def test_oversized_buckets_are_skipped() -> None:
    """A key matching most of the corpus has not narrowed anything."""
    index = NameIndex(max_bucket_fraction=0.05)
    for i in range(200):
        index.add(f"Rajesh Nair {i}")
    index.add("Kunhabdulla Musaliar")
    # The huge "Nair"/"Rajesh" buckets are skipped, so this stays cheap.
    assert len(index.candidates("Rajesh Nair")) < len(index)


def test_search_still_works_when_every_bucket_is_oversized() -> None:
    index = NameIndex(max_bucket_fraction=0.001)
    index.extend(["Rajesh Kumar", "Rajesh Kumaran"])
    assert index.search("Rajesh Kumar")


def test_index_retrieves_variant_spellings() -> None:
    index = NameIndex()
    index.add("Kunhabdulla Musaliar", payload={"id": 1})
    index.add("Rajesh Kumar", payload={"id": 2})
    index.add("Lakshmi Devi", payload={"id": 3})

    assert len(index) == 3
    results = index.search("Kunjabdulla Musaliar")
    assert results and results[0].payload == {"id": 1}

    assert index.search("Laxmi Devi")[0].payload == {"id": 3}


def test_index_blocks_on_individual_tokens() -> None:
    """"S. Ravi" and "Sundar Ravi" share no whole-name key, only a token key."""
    index = NameIndex()
    index.add("Sundar Ravi")
    assert index.search("S. Ravi", score_cutoff=0.7)


def test_index_returns_nothing_for_unrelated_queries() -> None:
    index = NameIndex()
    index.extend(["Rajesh Kumar", "Lakshmi Devi"])
    assert index.search("Zbigniew Brzezinski") == []


def test_extract_and_extract_one() -> None:
    choices = ["Rajesh Kumar", "Kunjabdulla", "Lakshmi"]
    best = extract_one("Kunhabdulla", choices)
    assert best is not None and best[0] == "Kunjabdulla"

    ranked = extract("Kunhabdulla", choices, limit=2)
    assert len(ranked) == 2
    assert ranked[0][1] >= ranked[1][1]

    assert extract_one("Kunhabdulla", [], score_cutoff=0.9) is None


def test_word_ratio_skips_the_structural_layer() -> None:
    assert word_ratio("Kunhabdulla", "Kunjabdulla") == 1.0
    # Without the structural layer, word order matters again.
    assert word_ratio("Kumar Rajesh", "Rajesh Kumar") < 1.0


def test_public_api_is_importable() -> None:
    for name in indicfuzz.__all__:
        assert hasattr(indicfuzz, name), f"__all__ lists missing attribute {name}"
