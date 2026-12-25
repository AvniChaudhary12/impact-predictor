"""Rank the functions to test first after a code change."""
import ast
import sys
from pathlib import Path

import networkx as nx
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from collect import function_stats
from impact import build_graph, changed_functions, find_functions, read_project


def function_nodes(folder):
    nodes = {}
    for path in Path(folder).rglob("*.py"):
        module = ".".join(path.relative_to(folder).with_suffix("").parts)
        for node in ast.parse(path.read_text(encoding="utf-8-sig")).body:
            if isinstance(node, ast.FunctionDef):
                nodes[f"{module}.{node.name}"] = node
    return nodes


def change_type(old, new):
    def operators(node, kind):
        return [ast.dump(op) for n in ast.walk(node) if isinstance(n, kind)
                for op in getattr(n, "ops", [getattr(n, "op", None)])]

    if operators(old, ast.Compare) != operators(new, ast.Compare):
        return "compare"
    if operators(old, ast.BinOp) != operators(new, ast.BinOp):
        return "math"
    return "number"


def main():
    if len(sys.argv) != 3:
        sys.exit("Use: python rank.py old_code new_code")
    old_dir, new_dir = sys.argv[1:]

    data = pd.read_csv("all_data.csv")
    features = pd.get_dummies(data.drop(columns=["mutant", "changed", "tested", "differs", "project"]))
    model = RandomForestClassifier(n_estimators=200, max_depth=3, random_state=42)
    model.fit(features, data["differs"])

    old_trees, new_trees = read_project(old_dir), read_project(new_dir)
    old, new = find_functions(old_trees), find_functions(new_trees)
    graph = build_graph(new_trees, new)
    old_nodes, new_nodes = function_nodes(old_dir), function_nodes(new_dir)
    stats = function_stats(Path(new_dir))

    rows = []
    for changed in changed_functions(old, new):
        if changed not in old_nodes or changed not in new_nodes or changed not in graph:
            continue
        kind = change_type(old_nodes[changed], new_nodes[changed])
        for tested, distance in nx.single_source_shortest_path_length(graph, changed).items():
            row = {"tested": tested, "changed": changed, "distance": distance,
                   "callers": graph.out_degree(tested), f"change_type_{kind}": 1}
            for role, name in (("changed", changed), ("tested", tested)):
                for key, value in stats[name].items():
                    row[f"{role}_{key}"] = value
            rows.append(row)

    if not rows:
        print("No changed functions found.")
        return
    table = pd.DataFrame(rows)
    table["score"] = model.predict_proba(
        table.reindex(columns=features.columns, fill_value=0))[:, 1]
    best = table.sort_values("score", ascending=False).drop_duplicates("tested")

    print("Test in this order:")
    for place, row in enumerate(best.itertuples(), 1):
        print(f"{place}. {row.tested:<28} score {row.score:.2f}  (changed: {row.changed})")


if __name__ == "__main__":
    main()
