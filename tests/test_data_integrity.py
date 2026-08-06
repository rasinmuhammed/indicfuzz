"""
Structural checks on the data tables.

These guard the class of bug that is invisible at runtime: a dict literal with
a repeated key raises nothing, produces no warning, and silently discards the
earlier binding. The original tables bound "c" twice, "ksh" twice, and "ou"
twice, so "c" decoded as palatal (breaking Calicut) and "ou" decoded as a back
vowel (breaking Moosa/Mousa). Nothing failed; the results were just wrong.
"""

from __future__ import annotations

import ast
import collections
from pathlib import Path

import pytest

from indicfuzz.phonology import (
    CONFUSION_OVERRIDES,
    MANNER_DISTANCE,
    PHONEME_TABLE,
    PLACE_DISTANCE,
    VOWEL_TABLE,
    Manner,
    Place,
    phoneme_distance,
    vowel_distance,
)
from indicfuzz.romanization_maps import CONSONANT_MAP, VOWEL_MAP
from indicfuzz.unicode_data import (
    MALAYALAM_CHILLU,
    STANDARD_CONSONANTS,
    STANDARD_PRECOMPOSED,
    TAMIL_CONSONANTS,
)

SOURCE_DIR = Path(__file__).resolve().parent.parent / "src" / "indicfuzz"


@pytest.mark.parametrize("path", sorted(SOURCE_DIR.glob("*.py")), ids=lambda p: p.name)
def test_no_duplicate_dict_keys(path: Path) -> None:
    """No dict literal anywhere in the package may repeat a key."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue
        keys = [k.value for k in node.keys if isinstance(k, ast.Constant)]
        duplicates = [k for k, n in collections.Counter(keys).items() if n > 1]
        assert not duplicates, (
            f"{path.name}:{node.lineno} repeats dict key(s): {duplicates}"
        )


def test_every_romanization_maps_to_a_known_phoneme() -> None:
    """No pattern may produce a label absent from the phoneme tables.

    KSHA, CCHA and TRA were previously produced by the consonant map but
    missing from the phoneme table, so every comparison involving them fell
    back to a flat 0.5 instead of being scored.
    """
    known = set(PHONEME_TABLE) | set(VOWEL_TABLE)
    for pattern, labels in CONSONANT_MAP.items():
        for label in labels:
            assert label in known, f"consonant pattern {pattern!r} -> unknown {label!r}"
    for pattern, labels in VOWEL_MAP.items():
        for label in labels:
            assert label in known, f"vowel pattern {pattern!r} -> unknown {label!r}"


def test_every_unicode_table_maps_to_a_known_phoneme() -> None:
    known = set(PHONEME_TABLE) | set(VOWEL_TABLE)
    for table in (
        STANDARD_CONSONANTS,
        STANDARD_PRECOMPOSED,
        TAMIL_CONSONANTS,
        MALAYALAM_CHILLU,
    ):
        for offset, label in table.items():
            assert label in known, f"offset {offset:#x} -> unknown label {label!r}"


def test_place_enum_has_no_aliases() -> None:
    """Distinct places must not collapse into one another.

    ``PALATO_ALVEOLAR = 1`` aliased ``PALATAL = 1`` in the original IntEnum,
    so two places that the tables treated as different were the same object.
    """
    assert len(set(Place)) == len(Place.__members__)
    assert len(set(Manner)) == len(Manner.__members__)


def test_confusion_tables_are_symmetric_and_in_range() -> None:
    for table, name in (
        (PLACE_DISTANCE, "PLACE_DISTANCE"),
        (MANNER_DISTANCE, "MANNER_DISTANCE"),
        (CONFUSION_OVERRIDES, "CONFUSION_OVERRIDES"),
    ):
        for (a, b), value in table.items():
            assert 0.0 <= value <= 1.0, f"{name}[{a},{b}] = {value} out of range"
            assert table[(b, a)] == value, f"{name} asymmetric at ({a},{b})"


def test_override_labels_exist() -> None:
    known = set(PHONEME_TABLE) | set(VOWEL_TABLE)
    for (a, b) in CONFUSION_OVERRIDES:
        assert a in known and b in known, f"override references unknown label: {a},{b}"


@pytest.mark.parametrize("label", sorted(PHONEME_TABLE))
def test_phoneme_distance_is_a_metric_like_score(label: str) -> None:
    """Identity, range and symmetry over the whole inventory."""
    assert phoneme_distance(label, label) == 0.0
    for other in PHONEME_TABLE:
        forward = phoneme_distance(label, other)
        assert 0.0 <= forward <= 1.0
        assert forward == phoneme_distance(other, label)


@pytest.mark.parametrize("label", sorted(VOWEL_TABLE))
def test_vowel_distance_is_a_metric_like_score(label: str) -> None:
    assert vowel_distance(label, label) == 0.0
    for other in VOWEL_TABLE:
        forward = vowel_distance(label, other)
        assert 0.0 <= forward <= 1.0
        assert forward == vowel_distance(other, label)


def test_unknown_labels_do_not_read_as_a_match() -> None:
    """An unrecognized symbol must never come back as similar."""
    assert phoneme_distance("KA", "NOT_A_PHONEME") > 0.5
    assert vowel_distance("A", "NOT_A_VOWEL") > 0.0
