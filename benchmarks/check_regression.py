"""
Fail the build if matching quality drops below its established floor.

Matching quality is the product. A refactor that leaves every unit test green
while quietly moving AUC from 0.98 to 0.85 has broken the library, and nothing
else in the suite would notice, because the individual assertions are all about
specific pairs, not about the score distribution as a whole.

The floors sit a little below current measured values, so ordinary tuning does
not trip them but a real regression does. Raise them when a genuine improvement
lands; that is the ratchet.

Usage:
    python benchmarks/check_regression.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import indicfuzz
from dataset import all_pairs
from evaluate import best_accuracy, precision_at_recall, roc_auc

# Floors, not targets. Measured at the time of writing: AUC 0.986,
# accuracy 0.944, P@90R 0.957.
MIN_AUC = 0.96
MIN_ACCURACY = 0.92
MIN_PRECISION_AT_90_RECALL = 0.92

# Pairs the library exists to handle. These must not merely rank well, they
# must score high in absolute terms, because downstream systems set literal
# thresholds against them.
MUST_MATCH: list[tuple[str, str, float]] = [
    ("Kunhabdulla", "Kunjabdulla", 0.95),
    ("Lakshmi", "Laxmi", 0.95),
    ("Choudhary", "Chowdhury", 0.90),
    ("Kumar S.", "S. Kumar", 0.95),
    ("Mohd. Rasheed", "Mohammed Rasheed", 0.95),
    ("കുഞ്ഞബ്ദുള്ള", "Kunhabdulla", 0.80),
    ("राजेश कुमार", "Rajesh Kumar", 0.90),
]

# Pairs that must stay apart. A regression here is worse than a missed match:
# it asserts two different people are one.
#
# Kumar/Kumari sits at 0.93, and that ceiling records a real limitation rather
# than endorsing the score. The two differ by one word-final vowel, and the
# position weighting that correctly forgives Ganesh/Ganesan cannot tell a
# gender suffix from a nominative one. No phonetic model resolves it; the
# discriminating signal is a gender field, which lives in the record, not in
# the string. Do not "fix" this by special-casing final vowels. That trades
# a known limitation for a silent regression on the Dravidian suffix cases.
MUST_NOT_MATCH: list[tuple[str, str, float]] = [
    ("Rajesh", "Suresh", 0.75),
    ("Anil", "Sunil", 0.75),
    ("Deepa", "Deepak", 0.85),
    ("Kumar", "Kumari", 0.93),
    ("Lakshmi", "Abubakar", 0.40),
]


def main() -> int:
    rows = all_pairs()
    scores = [indicfuzz.ratio(a, b) for a, b, _, _ in rows]
    positives = [s for s, r in zip(scores, rows) if r[2] == 1]
    negatives = [s for s, r in zip(scores, rows) if r[2] == 0]

    auc = roc_auc(positives, negatives)
    accuracy, _ = best_accuracy(positives, negatives)
    precision, _ = precision_at_recall(positives, negatives, 0.90)

    failures: list[str] = []

    for name, value, floor in (
        ("AUC", auc, MIN_AUC),
        ("accuracy", accuracy, MIN_ACCURACY),
        ("P@90R", precision, MIN_PRECISION_AT_90_RECALL),
    ):
        status = "ok" if value >= floor else "FAIL"
        print(f"{status:>4}  {name:<10} {value:.4f}  (floor {floor})")
        if value < floor:
            failures.append(f"{name} {value:.4f} below floor {floor}")

    print()
    for a, b, floor in MUST_MATCH:
        score = indicfuzz.ratio(a, b)
        status = "ok" if score >= floor else "FAIL"
        print(f"{status:>4}  {score:.3f} >= {floor}  {a!r} vs {b!r}")
        if score < floor:
            failures.append(f"{a!r} vs {b!r} scored {score:.3f}, floor {floor}")

    print()
    for a, b, ceiling in MUST_NOT_MATCH:
        score = indicfuzz.ratio(a, b)
        status = "ok" if score <= ceiling else "FAIL"
        print(f"{status:>4}  {score:.3f} <= {ceiling}  {a!r} vs {b!r}")
        if score > ceiling:
            failures.append(f"{a!r} vs {b!r} scored {score:.3f}, ceiling {ceiling}")

    if failures:
        print(f"\n{len(failures)} regression(s):")
        for failure in failures:
            print(f"  - {failure}")
        return 1

    print("\nno regressions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
