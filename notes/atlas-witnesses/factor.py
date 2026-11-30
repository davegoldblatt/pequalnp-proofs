"""Factor a nonconstant, decreasing seven-input table into a small circuit."""

import argparse
import json
from functools import cache, reduce
from operator import and_

from replay import check


def minimal_true_inputs(table):
    return tuple(
        i for i in range(128) if table >> i & 1
        and all(not (table >> (i ^ (1 << j)) & 1) for j in range(7) if i >> j & 1)
    )


@cache
def factor(terms):
    if len(terms) == 1:
        inputs = [j for j in range(7) if terms[0] >> j & 1]
        return len(inputs) - 1, reduce(lambda a, b: ("and", a, b), inputs)
    common = reduce(and_, terms)
    if common:
        left, a = factor((common,))
        right, b = factor(tuple(sorted(t ^ common for t in terms)))
        return left + right + 1, ("and", a, b)
    best = None
    # The first term fixes which half is called left. Try each unordered split once.
    for subset in range(1, (1 << len(terms)) - 1, 2):
        left, a = factor(tuple(t for j, t in enumerate(terms) if subset >> j & 1))
        right, b = factor(tuple(t for j, t in enumerate(terms) if not (subset >> j & 1)))
        cost = left + right + 1
        if best is None or cost < best[0]:
            best = cost, ("or", a, b)
    return best


def as_circuit(tree, dual):
    gates = []
    outputs = {}

    def emit(node):
        if isinstance(node, int):
            return node
        op, a, b = node
        if dual:
            op = {"and": "or", "or": "and"}[op]
        inputs = sorted((emit(a), emit(b)))
        key = (op, *inputs)
        if key not in outputs:
            outputs[key] = 7 + len(gates)
            gates.append(list(key))
        return outputs[key]

    output = emit(tree)
    gates.append(["not", output])
    return gates


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("row_id")
    p.add_argument("table", type=int)
    args = p.parse_args()
    table = args.table
    full = (1 << 128) - 1
    if not 0 < table < full:
        p.error("supply a nonconstant 128-bit table")
    if any((table >> (i | (1 << j)) & 1) > (table >> i & 1) for i in range(128) for j in range(7)):
        p.error("this method expects a decreasing table")
    reversed_bits = int(f"{table:0128b}"[::-1], 2)
    candidates = []
    for mask, dual in ((full ^ table, False), (reversed_bits, True)):
        terms = minimal_true_inputs(mask)
        if len(terms) <= 12:
            _, tree = factor(terms)
            candidates.append(as_circuit(tree, dual))
    if not candidates:
        p.error("both forms exceed the 12-term search limit")
    row = {"id": args.row_id, "table": str(table), "gates": min(candidates, key=len)}
    check(row)
    print(json.dumps(row, separators=(",", ":")))


if __name__ == "__main__":
    main()
