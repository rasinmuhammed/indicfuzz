"""
Evaluate indicfuzz against generic fuzzy matchers on the same pairs.

Reports ROC AUC, best achievable accuracy, and the one that matters most for
compliance work: precision at fixed recall. A screening system is
configured by recall target, not by accuracy: the question is always "at the
threshold that catches 95% of true matches, how many false alerts do analysts
have to clear?"

Usage:
    python benchmarks/evaluate.py
    python benchmarks/evaluate.py --by-category
    python benchmarks/evaluate.py --errors
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import indicfuzz
from dataset import all_pairs


def roc_auc(positives: list[float], negatives: list[float]) -> float:
    """Probability a random positive outscores a random negative."""
    if not positives or not negatives:
        return float("nan")
    wins = sum(1 for p in positives for n in negatives if p > n)
    ties = sum(1 for p in positives for n in negatives if p == n)
    return (wins + 0.5 * ties) / (len(positives) * len(negatives))


def best_accuracy(positives: list[float], negatives: list[float]) -> tuple[float, float]:
    """Highest accuracy over all thresholds, and the threshold achieving it."""
    best = (0.0, 0.0)
    for threshold in sorted(set(positives + negatives)):
        correct = (
            sum(1 for p in positives if p >= threshold)
            + sum(1 for n in negatives if n < threshold)
        )
        accuracy = correct / (len(positives) + len(negatives))
        if accuracy > best[0]:
            best = (accuracy, threshold)
    return best


def precision_at_recall(
    positives: list[float], negatives: list[float], target: float
) -> tuple[float, float]:
    """Precision and threshold at the loosest threshold meeting a recall target."""
    for threshold in sorted(set(positives + negatives), reverse=True):
        true_positives = sum(1 for p in positives if p >= threshold)
        false_positives = sum(1 for n in negatives if n >= threshold)
        recall = true_positives / len(positives)
        if recall >= target:
            denominator = true_positives + false_positives
            precision = true_positives / denominator if denominator else 0.0
            return precision, threshold
    return 0.0, 0.0


def separation(positives: list[float], negatives: list[float]) -> float:
    """Gap between the worst positive and the best negative.

    Negative means the bands overlap; that overlap is the region no threshold
    can resolve, and its width is the honest measure of how usable a matcher
    is in production.
    """
    return min(positives) - max(negatives)


def build_scorers() -> dict[str, object]:
    scorers: dict[str, object] = {"indicfuzz": indicfuzz.ratio}
    try:
        from rapidfuzz import fuzz
        from rapidfuzz.distance import JaroWinkler

        scorers["rapidfuzz.ratio"] = lambda a, b: fuzz.ratio(a.lower(), b.lower()) / 100
        scorers["rapidfuzz.token_sort"] = (
            lambda a, b: fuzz.token_sort_ratio(a.lower(), b.lower()) / 100
        )
        scorers["JaroWinkler"] = lambda a, b: JaroWinkler.similarity(a.lower(), b.lower())
    except ImportError:
        print("(rapidfuzz not installed, baselines skipped)\n")

    try:
        import jellyfish

        def soundex_match(a: str, b: str) -> float:
            try:
                return float(jellyfish.soundex(a) == jellyfish.soundex(b))
            except Exception:
                return 0.0

        scorers["Soundex"] = soundex_match
    except ImportError:
        pass

    return scorers


def evaluate(show_categories: bool, show_errors: bool) -> None:
    rows = all_pairs()
    scorers = build_scorers()

    print(f"{len(rows)} pairs "
          f"({sum(r[2] for r in rows)} positive, "
          f"{len(rows) - sum(r[2] for r in rows)} negative)\n")

    header = (
        f"{'matcher':<22} {'AUC':>6} {'acc':>6} {'thr':>6} "
        f"{'P@90R':>7} {'P@95R':>7} {'sep':>7} {'us/cmp':>8}"
    )
    print(header)
    print("-" * len(header))

    results: dict[str, tuple[list[float], list[float]]] = {}

    for label, scorer in scorers.items():
        start = time.perf_counter()
        scores = [scorer(a, b) for a, b, _, _ in rows]
        elapsed = time.perf_counter() - start

        positives = [s for s, row in zip(scores, rows) if row[2] == 1]
        negatives = [s for s, row in zip(scores, rows) if row[2] == 0]
        results[label] = (positives, negatives)

        auc = roc_auc(positives, negatives)
        accuracy, threshold = best_accuracy(positives, negatives)
        p90, _ = precision_at_recall(positives, negatives, 0.90)
        p95, _ = precision_at_recall(positives, negatives, 0.95)
        gap = separation(positives, negatives)
        micros = elapsed / len(rows) * 1e6

        print(
            f"{label:<22} {auc:>6.3f} {accuracy:>6.3f} {threshold:>6.3f} "
            f"{p90:>7.3f} {p95:>7.3f} {gap:>+7.3f} {micros:>8.1f}"
        )

    if show_categories:
        print("\nindicfuzz mean score by category")
        print("-" * 46)
        by_category: dict[tuple[str, int], list[float]] = {}
        for a, b, label, category in rows:
            by_category.setdefault((category, label), []).append(indicfuzz.ratio(a, b))
        for (category, label) in sorted(by_category):
            values = by_category[(category, label)]
            kind = "pos" if label == 1 else "neg"
            print(
                f"{category:<20} {kind}  n={len(values):>3}  "
                f"mean={sum(values) / len(values):.3f}  "
                f"min={min(values):.3f}  max={max(values):.3f}"
            )

    if show_errors:
        _, threshold = best_accuracy(*results["indicfuzz"])
        print(f"\nindicfuzz misclassifications at threshold {threshold:.3f}")
        print("-" * 70)
        for a, b, label, category in rows:
            score = indicfuzz.ratio(a, b)
            predicted = 1 if score >= threshold else 0
            if predicted != label:
                kind = "FN" if label == 1 else "FP"
                print(f"  {kind}  {score:.3f}  {a!r} vs {b!r}  [{category}]")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--by-category", action="store_true")
    parser.add_argument("--errors", action="store_true")
    args = parser.parse_args()
    evaluate(args.by_category, args.errors)


if __name__ == "__main__":
    main()
