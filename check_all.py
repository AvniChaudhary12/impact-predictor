"""Ek command: badle hue functions aur unke saare callers check karo."""
import json
import sys
from pathlib import Path

import networkx as nx

from compare import run
from impact import build_graph, changed_functions, find_functions, read_project


def main():
    if len(sys.argv) != 3:
        sys.exit("Use: python check_all.py old_code new_code")
    old_dir, new_dir = sys.argv[1:]
    old_trees, new_trees = read_project(old_dir), read_project(new_dir)
    old, new = find_functions(old_trees), find_functions(new_trees)
    graph = nx.compose(build_graph(old_trees, old), build_graph(new_trees, new))

    # badle hue functions + unke saare callers
    targets = set()
    for name in changed_functions(old, new):
        targets |= {name} | nx.descendants(graph, name)

    if not targets:
        print("No functions changed.")
    for target in sorted(targets):
        file = Path("inputs") / f"{target}.json"
        if target not in old or target not in new:
            print(f"SKIP          {target} (exists in only one version)")
        elif not file.exists():
            print(f"NO INPUTS     {target} -> {file.as_posix()} is missing")
        else:
            inputs = json.loads(file.read_text(encoding="utf-8-sig"))
            module, func = target.rsplit(".", 1)
            before = run(old_dir, module, func, inputs)
            after = run(new_dir, module, func, inputs)
            diff = [(i, a, b) for i, a, b in zip(inputs, before, after) if a != b]
            status = "DIFFERENT" if diff else "SAME"
            print(f"{status:<13} {target} ({len(diff)}/{len(inputs)})")
            for i, a, b in diff[:3]:
                print(f"    input={i}  old={a}  new={b}")
            if len(diff) > 3:
                print(f"    ... and {len(diff) - 3} more")


if __name__ == "__main__":
    main()