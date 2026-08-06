"""Tokenization: romanized, native script, and the boundary between them."""

from __future__ import annotations

import pytest

from indicfuzz.tokenizer import (
    collapse_geminates,
    consonant_skeleton,
    tokenize,
    tokenize_latin,
)
from indicfuzz.unicode_data import codepoint_to_phoneme, detect_script


def labels(text: str) -> list[str]:
    return [t.label for t in tokenize(text)]


# ---------------------------------------------------------------------------
# Romanized
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "spelling_a,spelling_b",
    [
        ("Kunhabdulla", "Kunjabdulla"),   # the palatal nasal, four ways
        ("Kunhabdulla", "Kunyabdulla"),
        ("Lakshmi", "Laxmi"),             # cluster expansion
        ("Lakshmi", "Laksmi"),
        ("Waseem", "Vaseem"),             # v/w
        ("Kozhikode", "Kozhikkode"),      # gemination
    ],
)
def test_spelling_variants_produce_identical_phonemes(
    spelling_a: str, spelling_b: str
) -> None:
    assert labels(spelling_a) == labels(spelling_b)


def test_consonant_patterns_do_not_swallow_the_next_vowel() -> None:
    """A consonant pattern must never consume a following vowel.

    "nha" -> NYA made Kunhabdulla one token shorter than Kunjabdulla, so the
    two sequences were misaligned before scoring began.
    """
    assert labels("Kunhabdulla") == labels("Kunjabdulla")
    assert "A" in labels("Kunhabdulla")
    # Each of these opens with an aspirated digraph; the vowel after it must
    # survive as its own token rather than being absorbed into the consonant.
    for word in ("Khan", "Ghosh", "Dhar", "Bhat", "Jha", "Chhaya"):
        assert tokenize(word)[1].is_vowel, word


def test_c_is_velar_by_default_and_palatal_before_front_vowels() -> None:
    assert labels("Calicut")[0] == "KA"
    assert labels("Cochin")[0] == "KA"
    assert labels("Cetan")[0] == "CA"
    assert labels("Cinta")[0] == "CA"


def test_geminates_collapse() -> None:
    assert labels("Kozhikkode") == labels("Kozhikode")
    assert collapse_geminates([]) == []


def test_unmapped_characters_are_skipped_not_scored() -> None:
    assert labels("Rajesh!") == labels("Rajesh")
    assert labels("O'Brien") == labels("OBrien")
    assert tokenize("") == []
    assert tokenize("...") == []


# ---------------------------------------------------------------------------
# Native script
# ---------------------------------------------------------------------------

def test_script_detection() -> None:
    assert detect_script("Kunhabdulla") == "latin"
    assert detect_script("കുഞ്ഞബ്ദുള്ള") == "malayalam"
    assert detect_script("राजेश") == "devanagari"
    assert detect_script("ரமேஷ்") == "tamil"
    assert detect_script("রাজেশ") == "bengali"
    assert detect_script("") is None
    assert detect_script("123") is None


def test_identical_native_strings_are_identical() -> None:
    """Regression: this returned 0.0 because native text became UNKNOWN."""
    for name in ("കുഞ്ഞബ്ദുള്ള", "राजेश", "ரமேஷ்", "ಗಣೇಶ್"):
        assert labels(name) == labels(name)
        assert labels(name), f"{name} produced no tokens"


def test_labial_row_decodes_correctly() -> None:
    """Regression: U+0929 sits inside the stop range, so assuming twenty-five
    contiguous consonants shifted every labial one position early, so प decoded
    as PHA and म fell off the table entirely."""
    assert codepoint_to_phoneme("प") == "PA"    # प
    assert codepoint_to_phoneme("फ") == "PHA"   # फ
    assert codepoint_to_phoneme("ब") == "BA"    # ब
    assert codepoint_to_phoneme("भ") == "BHA"   # भ
    assert codepoint_to_phoneme("म") == "MA"    # म
    assert codepoint_to_phoneme("ऩ") == "NNNA"  # ऩ


def test_tamil_uses_its_own_layout() -> None:
    """Tamil is sparse within its block; the ISCII grid does not apply."""
    assert codepoint_to_phoneme("க") == "KA"   # க
    assert codepoint_to_phoneme("ச") == "CA"   # ச
    assert codepoint_to_phoneme("ப") == "PA"   # ப
    assert codepoint_to_phoneme("ம") == "MA"   # ம
    assert codepoint_to_phoneme("ழ") == "ZHA"  # ழ


def test_inherent_vowel_and_virama() -> None:
    # क alone carries an inherent 'a'; क् does not.
    assert labels("क") == ["KA", "A"]
    assert labels("क्") == ["KA"]
    # A matra replaces the inherent vowel rather than adding to it.
    assert labels("का") == ["KA", "AA"]


def test_word_final_schwa_is_deleted_in_indo_aryan() -> None:
    """राम is romanized "Ram", not "Rama"."""
    assert labels("राम") == ["RA", "AA", "MA"]


def test_malayalam_chillu_carries_no_vowel() -> None:
    # രാജൻ, where the final ൻ is a chillu n.
    assert labels("രാജൻ") == ["RA", "AA", "JA", "NA"]


def test_mixed_script_input_is_routed_per_word() -> None:
    assert labels("Rajesh കുമാർ") == labels("Rajesh") + labels("കുമാർ")


def test_consonant_skeleton_drops_vowels() -> None:
    assert consonant_skeleton("Kunhabdulla") == ["KA", "NYA", "BA", "DA", "LLA"]
    assert consonant_skeleton("Kunjabdulla") == consonant_skeleton("Kunhabdulla")


def test_tokenize_latin_directly() -> None:
    assert [t.label for t in tokenize_latin("laxmi")] == labels("Lakshmi")
