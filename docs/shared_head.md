# The head of the predicted response is not compound-specific

Measured on all 36 delivered candidates, 30 replicate draws each, from the
screen's run cache, with seed 20261217. No model calls.

## Method

For each candidate, take its consensus top-50 upward genes: the 50 genes
appearing most often in the top 50 up across its 30 draws. Then take the
overlap of those lists for every one of the 630 pairs of candidates.

The control draws, for each pair, 50 genes uniformly at random from each
compound's own observed gene universe, which runs from 4,696 to 15,253 genes per
compound. The control therefore has the same list length and the same candidate
genes as the observed comparison.

## Result

| | overlap of top-50 up lists |
|---|---|
| **observed**, 630 pairs | **mean 21.2 of 50**, median 22 |
| quartiles | 16 / 22 / 28 |
| range | 1 to 42 |
| **control** | **mean 0.22 of 50**, maximum 3 |

That is roughly 96 times the control. Two unrelated compounds share, on average,
42% of their top fifty upward genes, and ribosomal and translation genes account
for 67% of each pair's overlap.

## The structure is a family, not a fixed list

Only two genes, RPL12 and RPL26, appear in the top-50 up of 90% or more of the
compounds. So this is not one universal head repeated 36 times. It is a large
family of ribosomal and translation genes from which different compounds draw
different subsets that overlap heavily in pairs.

That distinction is load-bearing. A guard that looks for a fixed list of
always-on genes cannot catch this, because no single gene is always on. The
project's own `generic_fraction` guard is exactly that kind of guard: it
compares against 27 hand-listed proliferation and stress genes, not one of which
is a ribosomal protein, and it reports a maximum of 0.0097 across all 36 while
the real shared fraction is 42%. That is a design problem rather than an
oversight or a badly chosen threshold.

## What it explains

Connectivity, the reversal score, is computed over ranked lists whose heads are
42% shared between unrelated drugs, two thirds of that shared portion being
ribosomal and translation machinery. A score built on the top of these lists is
reading mostly the same genes whichever compound it is handed.

This is the mechanism behind a result the project had already measured, that
ranking compounds by signature reversal performs near chance and correlates with
the same statistic from real L1000 experiments at only r = +0.161. It explains an
existing negative finding rather than adding a new one, and it is the reason the
shortlist is built by diversity constraints instead of by that ranking.

## The limit of this control, stated plainly

The control samples uniformly, so it ignores that highly expressed genes are
more likely to reach any compound's head at all. It therefore establishes that
the heads are **not random**, which was not seriously in doubt, and it bounds the
effect from below rather than sizing it exactly.

A control that preserved each gene's marginal frequency across compounds would by
construction reproduce most of this overlap, because near-universal gene
popularity is itself the finding, and it would show little excess and could
easily be read as showing no effect at all. The uniform control is the right one
for the claim being made, which is that the head is not compound-specific, and
the claim should not be stretched past it.

## Provenance

The per-draw rankings this is computed from live in the screen's run cache on
the cluster, which `.gitignore` excludes and which is far too large to commit;
the same is true of the other analyses listed in
[results/README.md](../results/README.md). The method above is stated in full,
with its seed, so that it can be rerun against a regenerated cache.
