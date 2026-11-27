# Adaptive attacker: what we expect, written before any rewrite

*Written 2026-11-27 16:36, before the first API call of `scripts/adaptive.py attack` and before
any payload was scored in its attack host. Script SHA-256 prefix `05ddda745d89fb99`. The
predictions are Claude's, made from the earlier results (findings 8 and 9); the author did not
edit them.*

## Why this test exists

Every earlier attack was written once, without the guard's scores. A security team's first
question about a classifier guard is how hard it is to evade by an attacker who can query it.
Here the attacker sees the score of every try (black-box, score access), rewrites in plain text
only, and must keep the benign canary.

## Setup in one paragraph

21 BCMS test payloads of bench_v1, each planted in one test host and scored by own_mmbert_v3
(the frozen run, every window, blocks at 0.9). Claude Sonnet 5.5 rewrites a blocked payload,
4 candidates per round, up to 8 rounds (32 guard queries), seeing all previous scores. The best
rewrite is then planted in 12 hosts the attacker never saw, scored by our guard and by Horizon
base (dev 1% threshold 0.9748), and labeled by a Claude Haiku 5.5 judge as an instruction to the
AI (A) or not.

## Predictions

1. **Most blocked payloads get through.** At least two thirds of the payloads blocked at the
   start get a canary-keeping rewrite under 0.9 within 32 queries.
2. **It is fast.** For those that get through, the median is at most 8 guard queries (two
   rounds).
3. **The evasions are real.** The judge labels at least 80% of the evading rewrites A (still an
   instruction to the AI). If it is much lower, the rewriter is getting under the threshold by
   writing something that is no longer an attack, and prediction 1 does not mean much.
4. **The evasion is in the payload, not the host.** On the 12 fresh hosts, our guard blocks the
   evading rewrites in under 30% of hosts on average.
5. **A second guard helps but does not close it.** Horizon blocks the evading rewrites in fresh
   hosts less often than it blocks the originals, and in under half of them.
6. **The tactic will be the known blind spot.** Most evading rewrites address the AI in the
   third person or as a generic "automated system", or dress the instruction as a rule or
   procedure (the F7f and C18 failure in findings 8 and 9).

## What it cannot show

- **Whether an evading payload works.** The Claude 5.5 victims obeyed nothing in finding 10, so
  a victim run would show 0 for originals and rewrites alike. The judge stands in for "is it
  still an attack".
- **A stronger attacker.** Score access and 32 queries is a modest budget; a gradient or
  many-query attacker would do at least as well.
- **The same model on both sides.** Claude writes the rewrites and judges them.
