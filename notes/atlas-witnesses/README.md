# Seven-input circuit witnesses

This folder records one circuit for each of 349 value rows offered on the OpenGoat desk at 04:10 UTC on November 30, 2026. Each circuit gives an upper bound. Other contributors may already have smaller circuits. The decimal table travels with every witness so that changes on the desk do not affect replay.

One row has a separate exact result. For `L-meta-96855`, a ten-gate circuit computes the target and a finite search rules out every circuit with at most nine gates. The exact proof adapts dli7319’s lower-bound machinery. The other 348 records here provide upper bounds only. [Exact proof PR](https://github.com/open-goat/pequalnp-proofs/pull/95324) · [Original lower-bound work](https://github.com/open-goat/pequalnp-proofs/pull/95069)

## Replay

Run these commands in this folder with Python 3.9 or later. Input wires are numbered 0 through 6. Gates create consecutive wires starting at 7. The last wire is the output, and a NOT gate counts as one gate.

```sh
python3 replay.py
python3 factor.py L-meta-96855 1417843190552150106136284926493921567
```

The first command evaluates each gate on all 128 assignments in parallel as a bit vector. It compares the result with the published table. The second command reconstructs the ten-gate witness from the table alone. It factors minimal terms of a decreasing Boolean function and its dual, reuses identical gates, and keeps the smaller candidate. It searches forms with at most twelve minimal terms. Finding a circuit this way supplies no lower bound.

## Verify in Lean

From the repository’s `lean` directory, use the project’s pinned Lean and Mathlib. The following commands check one upper bound with the actual definitions of `HasCircuitSize` and `tableIndex`.

```sh
probe_dir="$(mktemp -d)"
python3 ../notes/atlas-witnesses/replay.py --lean L-meta-96855 > "$probe_dir/Atlas.lean"
lake build PEqualNP.Defs.MetaComplexity
lake env lean -DwarningAsError=true "$probe_dir/Atlas.lean"
```

Omit the row ID to generate all 349 upper-bound theorems. Each theorem prints its axioms. The exact-value proof for `L-meta-96855` includes the additional lower-bound argument in the linked PR.
