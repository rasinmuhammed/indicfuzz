# Benchmarks

```bash
pip install -e ".[benchmark]"
python benchmarks/evaluate.py --by-category --errors
```

## Read this before quoting any number from here

`dataset.py` holds 196 pairs. 99 positive, 97 negative. I wrote them by hand,
from knowledge of how Indian names get mangled, and then I tuned the model
against them.

That last part is the problem. A model tuned on a set and then evaluated on the
same set will look better than it is, by an amount you cannot measure from
inside the experiment. Everybody knows this and everybody does it anyway during
development, which is fine, right up until the number escapes into a README or
a pitch deck.

So, plainly:

**What these numbers support.** Relative comparison. Every matcher scores the
identical 196 pairs, so when indicfuzz gets 0.987 AUC and rapidfuzz gets 0.669,
the gap is real. Also regression detection, which is most of what a development
set is for.

**What they do not support.** Any claim about accuracy on your data. If someone
asks "how accurate is it", the honest answer today is "we do not have a held-out
benchmark yet, here is the development number and here is why it is inflated".

## The negatives are the interesting half

Positives are easy to write. Anyone can list spelling variants.

The negatives are what make a name-matching benchmark worth anything, and they
have to hurt: `Rajesh`/`Ramesh`, `Anil`/`Sunil`, `Deepa`/`Deepak`,
`K. Rajesh`/`K. Ramesh`, `Naveen`/`Praveen`. Pairs that a character matcher
scores high and that belong to different people.

Fill this half with randomly drawn name pairs instead and every matcher on
earth scores 0.99 AUC, because telling `Lakshmi` from `Abubakar` requires no
skill. Plenty of published benchmarks do exactly that.

## What gets reported

**ROC AUC.** Probability a random positive outranks a random negative.
Threshold-free, so it measures the ranking itself rather than your choice of
cutoff.

**P@90R and P@95R.** Precision at the threshold that catches 90% or 95% of true
matches. This is the number operations actually cares about, because screening
systems get configured by recall target and then precision decides how many
false alerts an analyst clears per genuine hit. Precision of 0.50 at 90% recall
means half their day is wasted.

**sep.** Worst positive minus best negative. When it is negative, the two bands
overlap, and that overlap is the region no threshold can resolve. It is the
least flattering single number available and therefore the most useful one.
Currently about -0.15.

## The benchmark that still needs building

[Aksharantar][aksharantar] has 26 million transliteration pairs across 21
languages, with named-entity splits (AK-NEI, AK-NEF) that are close to
purpose-built for this.

The construction:

1. **Positives.** Two romanizations attested for the same native string. These
   come almost free from the corpus.
2. **Hard negatives.** Two *different* native strings whose romanizations land
   close together. This is the step that takes real work, and skipping it is
   the most common way to produce a benchmark that proves nothing.
3. **A held-out split.** Tune on train, report on test, never the reverse. The
   current set has no such separation, which is exactly why its numbers are
   inflated.

Check the dataset license before redistributing anything derived from it.

The same corpus retires the hand-set weights in `phonology.py`. Count grapheme
alignments, take `-log P`, done. Evidence instead of opinion.

[aksharantar]: https://arxiv.org/abs/2205.03018

## Adding pairs

Append to `POSITIVES` or `NEGATIVES` in `dataset.py` as
`(name_a, name_b, category)`.

Two rules, both of which exist because I broke them at least once:

- A positive must be the **same human being**, not a similar or related name.
  `Deepa`/`Deepak` and `Kumar`/`Kumari` are negatives. Tempting, but no.
- A negative should be **hard enough to be worth scoring**. Unrelated names
  contribute nothing except an inflated AUC.

If you cannot decide whether a pair is the same person, leave it out. An
ambiguous pair labelled with false confidence is worse than a pair you never
added, because it teaches the model something untrue and then grades it on
having learned that.
