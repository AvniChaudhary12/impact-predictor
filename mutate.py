"""Step 3: plant small bugs and record which functions behave differently."""
import ast
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import networkx as nx

from compare import run
from impact import build_graph, find_functions, read_project

COMPARE = {ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Lt: ast.LtE,
           ast.LtE: ast.Lt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
MATH = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult}


def mutate(source, name, index):
    """Apply mutation number `index` to one function. Return (code, type) or None."""
    tree = ast.parse(source)
    func = next(n for n in tree.body
                if isinstance(n, ast.FunctionDef) and n.name == name)
    count = 0
    for node in ast.walk(func):
        if isinstance(node, ast.Compare) and type(node.ops[0]) in COMPARE:
            kind = "compare"
        elif isinstance(node, ast.BinOp) and type(node.op) in MATH:
            kind = "math"
        elif isinstance(node, ast.Constant) and type(node.value) in (int, float):
            kind = "number"
        else:
            continue
        if count == index:
            if kind == "compare":
                node.ops[0] = COMPARE[type(node.ops[0])]()
            elif kind == "math":
                node.op = MATH[type(node.op)]()
            else:
                node.value += 1
            return ast.unparse(tree), kind
        count += 1
    return None


def main():
    if len(sys.argv) != 2:
        sys.exit("Use: python mutate.py new_code")
    root = Path(sys.argv[1])
    trees = read_project(str(root))
    graph = build_graph(trees, find_functions(trees))

    inputs = {f.stem: json.loads(f.read_text(encoding="utf-8-sig"))
              for f in Path("inputs").glob("*.json")}
    baseline = {}
    for target, values in inputs.items():
        module, name = target.rsplit(".", 1)
        baseline[target] = run(str(root), module, name, values)

    rows, mutant = [], 0
    with tempfile.TemporaryDirectory() as temp:
        copy = Path(temp) / "code"
        shutil.copytree(root, copy)
        for path in sorted(root.rglob("*.py")):
            relative = path.relative_to(root)
            module = ".".join(relative.with_suffix("").parts)
            source = path.read_text(encoding="utf-8-sig")
            for func in ast.parse(source).body:
                if not isinstance(func, ast.FunctionDef):
                    continue
                changed = f"{module}.{func.name}"
                distances = {changed: 0}
                if changed in graph:
                    distances = nx.single_source_shortest_path_length(graph, changed)
                index = 0
                while (result := mutate(source, func.name, index)) is not None:
                    code, kind = result
                    (copy / relative).write_text(code, encoding="utf-8")
                    mutant += 1
                    for target, distance in distances.items():
                        if target not in inputs:
                            continue
                        target_module, target_name = target.rsplit(".", 1)
                        try:
                            output = run(str(copy), target_module,
                                         target_name, inputs[target])
                        except subprocess.TimeoutExpired:
                            output = None
                        callers = graph.out_degree(target) if target in graph else 0
                        rows.append([mutant, changed, kind, target, distance,
                                     callers, int(output != baseline[target])])
                    (copy / relative).write_text(source, encoding="utf-8")
                    index += 1

    with open("data.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["mutant", "changed", "change_type", "tested",
                         "distance", "callers", "differs"])
        writer.writerows(rows)
    print(f"{mutant} mutants, {len(rows)} rows saved to data.csv, "
          f"{sum(r[-1] for r in rows)} behaved differently.")


if __name__ == "__main__":
    main()