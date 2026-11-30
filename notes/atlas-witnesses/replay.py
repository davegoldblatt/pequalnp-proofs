"""Validate seven-input atlas circuits. Optionally print their Lean certificates."""

import argparse
import json
from pathlib import Path


def check(row):
    # Bit i of each wire is its value on assignment i.
    domain = range(128)
    wires = [sum(((i >> j) & 1) << i for i in domain) for j in range(7)]
    for gate in row["gates"]:
        op, *inputs = gate
        if op not in {"and", "or", "not"} or len(inputs) != (1 if op == "not" else 2):
            raise ValueError(f"invalid gate: {gate}")
        if any(type(i) is not int or not 0 <= i < len(wires) for i in inputs):
            raise ValueError(f"invalid wire in {gate}")
        a = wires[inputs[0]]
        if op == "not":
            result = a ^ ((1 << 128) - 1)
        elif op == "or":
            result = a | wires[inputs[1]]
        else:
            result = a & wires[inputs[1]]
        wires.append(result)
    if not row["gates"] or wires[-1] != int(row["table"]):
        raise ValueError(f"wrong output for {row['id']}")


LEAN_HEADER = """import Mathlib.Tactic.FinCases
import Mathlib.Data.Fin.VecNotation
import PEqualNP.Defs.MetaComplexity

namespace AtlasBounds
open PEqualNP.CircuitLowerBounds PEqualNP.MetaComplexity
set_option maxRecDepth 100000
set_option maxHeartbeats 4000000
"""


def lean_certificate(row):
    number = int(row["id"].removeprefix("L-meta-"))
    table = int(row["table"])
    count = len(row["gates"])
    gates = ",\n    ".join(
        f"⟨.{op}, [{', '.join(str(i) for i in inputs)}]⟩"
        for op, *inputs in row["gates"]
    )
    cases = " | ".join(["rfl"] * count)
    return f"""
def c{number} : Circuit :=
  ⟨[{gates}], {6 + count}⟩

theorem upper{number} : HasCircuitSize 7
    (fun x => ({table} : ℕ).testBit (tableIndex x)) {count} := by
  refine ⟨c{number}, ?_, by decide, ?_⟩
  · intro g hg
    simp only [c{number}, List.mem_cons, List.not_mem_nil, or_false] at hg
    rcases hg with {cases} <;> simp
  · have replay : ∀ a b c d e f g : Bool,
        c{number}.eval [a,b,c,d,e,f,g] =
          ({table} : ℕ).testBit (tableIndex ![a,b,c,d,e,f,g]) := by decide
    intro x
    have hx : x = ![x 0,x 1,x 2,x 3,x 4,x 5,x 6] := by
      funext i
      fin_cases i <;> rfl
    conv_rhs => rw [hx]
    conv_lhs => rw [hx]
    exact replay _ _ _ _ _ _ _

#print axioms upper{number}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", action="store_true", help="write Lean source to stdout")
    parser.add_argument("ids", nargs="*", help="limit the check to these desk IDs")
    args = parser.parse_args()
    source = Path(__file__).with_name("circuits.jsonl")
    records = [json.loads(line) for line in source.read_text().splitlines()]
    known = {r["id"] for r in records}
    if len(known) != len(records):
        parser.error("duplicate desk ID in input")
    requested = set(args.ids)
    if requested - known:
        parser.error(f"unknown IDs: {sorted(requested - known)}")
    selected = [r for r in records if not requested or r["id"] in requested]
    for row in selected:
        check(row)
    if args.lean:
        print(LEAN_HEADER)
        for row in selected:
            print(lean_certificate(row))
        print("end AtlasBounds")
    else:
        print(f"{len(selected)} circuits passed on all 128 assignments each.")


if __name__ == "__main__":
    main()
