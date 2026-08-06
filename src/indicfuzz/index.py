"""
Blocking and search over large name collections.

Scoring is far too expensive to run against every record in a watchlist, so
retrieval is two-stage: a cheap phonetic key narrows millions of candidates
to a manageable set, and only those get scored.

Without this the stated use case is unreachable. A linear scan at roughly four
thousand comparisons per second takes over a minute to screen one name against
300,000 records, and twenty-odd minutes against ten million.

WHY THE KEY CLASSES ARE DERIVED, NOT LISTED
    A blocking key that disagrees with the scoring model is worse than no
    blocking at all: a true match whose key differs is never scored, and no
    threshold recovers it. Recall lost here is lost silently.

    A hand-written class table drifts from the model that way. The first
    version of this file assigned FA to the labial-approximant class while
    phonology.py rated FA and PHA as 0.05 apart, so Irfan and Irphan, a pair
    the scorer calls identical, never met. The classes below are instead
    computed as connected components of "phoneme_distance <= threshold", which
    makes the contradiction impossible to write: anything the model considers
    confusable shares a class by construction.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable, NamedTuple

from indicfuzz.names import name_similarity, parse_name
from indicfuzz.phonology import PHONEME_TABLE, phoneme_distance
from indicfuzz.tokenizer import consonant_skeleton

# Phonemes closer than this share a blocking class. Chosen just under the
# smallest genuinely-contrastive distance: at 0.35 the classes chain (LA joins
# SA via YA) and blocking stops discriminating at all.
_CLASS_THRESHOLD = 0.25

_KEY_LENGTH = 4

# A bucket holding more than this fraction of the corpus carries almost no
# information. "Everyone named Nair" narrows nothing. Buckets that big get
# skipped at query time, unless there is nothing else to go on.
_MAX_BUCKET_FRACTION = 0.05


def _build_key_classes() -> dict[str, str]:
    """Group phonemes into blocking classes by single-linkage clustering."""
    labels = sorted(PHONEME_TABLE)
    parent = {label: label for label in labels}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, a in enumerate(labels):
        for b in labels[i + 1:]:
            if phoneme_distance(a, b) <= _CLASS_THRESHOLD:
                root_a, root_b = find(a), find(b)
                if root_a != root_b:
                    parent[root_a] = root_b

    members: dict[str, list[str]] = defaultdict(list)
    for label in labels:
        members[find(label)].append(label)

    # Each class gets a distinct single-character code, preferring the initial
    # of its alphabetically first member so keys stay readable in a debugger.
    #
    # The preference must be checked for collisions. Naming a class after that
    # initial unconditionally silently merged {NA, NNA, NNNA}, {NGA} and {NYA}
    # into one code "N": three classes the model keeps apart, aliased into
    # one exactly as Place.PALATO_ALVEOLAR once aliased Place.PALATAL.
    available = iter("0123456789")
    classes: dict[str, str] = {}
    used: set[str] = set()

    for group in sorted(members.values(), key=min):
        preferred = min(group)[0]
        if preferred in used:
            preferred = next(available)
        used.add(preferred)
        for label in group:
            classes[label] = preferred

    return classes


KEY_CLASSES: dict[str, str] = _build_key_classes()


def phonetic_key(name: str) -> str:
    """Coarse phonetic code for a single word.

    Built from the consonant skeleton mapped to blocking classes, with
    adjacent repeats collapsed and truncated to four characters.

    Examples:
        >>> phonetic_key("Kunhabdulla") == phonetic_key("Kunjabdulla")
        True
        >>> phonetic_key("Lakshmi") == phonetic_key("Laxmi")
        True
        >>> phonetic_key("Irfan") == phonetic_key("Irphan")
        True
    """
    classes: list[str] = []
    for label in consonant_skeleton(name):
        code = KEY_CLASSES.get(label)
        if code is None:
            continue
        if classes and classes[-1] == code:
            continue
        classes.append(code)
    return "".join(classes[:_KEY_LENGTH])


def _word_keys(word: str) -> set[str]:
    """Keys one word is registered under.

    A key at full length also registers its shortened form, because the class
    that filled the last slot may belong to a suffix rather than to the stem.
    Dravidian names take productive nominative endings that databases record
    inconsistently, so Ganesh keys as "KNS" while Ganesan keys as "KNSN"; the
    shortened form is what lets the two meet.
    """
    key = phonetic_key(word)
    if not key:
        return set()
    if len(key) >= _KEY_LENGTH:
        return {key, key[:_KEY_LENGTH - 1]}
    return {key}


def blocking_keys(name: str) -> set[str]:
    """All keys a name should be indexed and searched under.

    One key per token, plus an order-independent whole-name key. Indexing
    individual tokens is what lets "S. Ravi" and "Sundar Ravi" collide: they
    share the key for "Ravi" even though their full-name keys differ.
    """
    keys: set[str] = set()
    token_keys: list[str] = []

    for token in parse_name(name):
        if token.is_initial:
            continue
        word_keys = _word_keys(token.text)
        keys |= word_keys
        primary = phonetic_key(token.text)
        if primary:
            token_keys.append(primary)

    if len(token_keys) > 1:
        keys.add("|".join(sorted(token_keys)))

    return keys


class Match(NamedTuple):
    """One search result."""

    name: str
    score: float
    payload: Any


class NameIndex:
    """An inverted index over names, for fuzzy retrieval at scale.

    Examples:
        >>> index = NameIndex()
        >>> _ = index.add("Kunhabdulla Musaliar", payload={"id": 1})
        >>> _ = index.add("Rajesh Kumar", payload={"id": 2})
        >>> index.search("Kunjabdulla Musliyar")[0].payload
        {'id': 1}
    """

    def __init__(self, max_bucket_fraction: float = _MAX_BUCKET_FRACTION) -> None:
        self._buckets: dict[str, list[int]] = defaultdict(list)
        self._names: list[str] = []
        self._payloads: list[Any] = []
        self._max_bucket_fraction = max_bucket_fraction

    def __len__(self) -> int:
        return len(self._names)

    def add(self, name: str, payload: Any = None) -> int:
        """Index one name. Returns its internal record id."""
        record_id = len(self._names)
        self._names.append(name)
        self._payloads.append(payload)
        for key in blocking_keys(name):
            self._buckets[key].append(record_id)
        return record_id

    def extend(self, names: Iterable[str]) -> None:
        """Index many names, using each name as its own payload."""
        for name in names:
            self.add(name, payload=name)

    def candidates(self, query: str) -> set[int]:
        """Record ids sharing at least one informative blocking key.

        Buckets covering more than ``max_bucket_fraction`` of the corpus are
        skipped, because a key matching a large share of all records has not
        narrowed anything, and a true match will normally also be reachable
        through one of the query's more selective keys. If every key is
        over-large, the smallest one is used rather than returning nothing.
        """
        keys = blocking_keys(query)
        if not keys:
            return set()

        limit = max(1, int(len(self._names) * self._max_bucket_fraction))

        found: set[int] = set()
        skipped: list[tuple[int, str]] = []
        for key in keys:
            bucket = self._buckets.get(key)
            if not bucket:
                continue
            if len(bucket) > limit:
                skipped.append((len(bucket), key))
                continue
            found.update(bucket)

        if not found and skipped:
            _, smallest = min(skipped)
            found.update(self._buckets[smallest])

        return found

    def search(
        self,
        query: str,
        limit: int = 10,
        score_cutoff: float = 0.60,
    ) -> list[Match]:
        """Find the best matches for a query name.

        Args:
            query: The name to look up.
            limit: Maximum results to return.
            score_cutoff: Minimum score to include.

        Returns:
            Matches sorted by descending score.
        """
        results = [
            Match(self._names[rid], score, self._payloads[rid])
            for rid in self.candidates(query)
            if (score := name_similarity(query, self._names[rid])) >= score_cutoff
        ]
        results.sort(key=lambda m: m.score, reverse=True)
        return results[:limit]


def extract(
    query: str,
    choices: Iterable[str],
    limit: int | None = 5,
    score_cutoff: float = 0.0,
) -> list[tuple[str, float]]:
    """Score a query against a list of names, best first.

    Fine for a one-off comparison against a short list. For repeated queries
    against a large collection, build a :class:`NameIndex` instead, because
    this function scores every single choice you hand it.
    """
    scored = [
        (choice, score)
        for choice in choices
        if (score := name_similarity(query, choice)) >= score_cutoff
    ]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored if limit is None else scored[:limit]


def extract_one(
    query: str,
    choices: Iterable[str],
    score_cutoff: float = 0.0,
) -> tuple[str, float] | None:
    """Return the single best match, or None if none clears the cutoff."""
    best = extract(query, choices, limit=1, score_cutoff=score_cutoff)
    return best[0] if best else None
