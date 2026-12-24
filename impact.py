"""V1: badle hue functions aur unke callers dhoondhta hai."""
import ast
import sys
from pathlib import Path

import networkx as nx


def read_project(folder):
    """Har .py file padho aur uska syntax tree banao."""
    root = Path(folder)
    if not root.is_dir():
        sys.exit(f"Folder not found: {folder}")
    trees = {}
    for path in root.rglob("*.py"):
        module = ".".join(path.relative_to(root).with_suffix("").parts)
        trees[module] = ast.parse(path.read_text(encoding="utf-8"))
    return trees


def find_functions(trees):
    """Return: {"pricing.get_discount": function ka tree}"""
    functions = {}
    for module, tree in trees.items():
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions[f"{module}.{node.name}"] = node
    return functions


def find_imports(module, tree):
    """File mein har naam asal mein kis cheez ko point karta hai."""
    names = {}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module:
            for item in node.names:
                names[item.asname or item.name] = f"{node.module}.{item.name}"
        elif isinstance(node, ast.Import):
            for item in node.names:
                names[item.asname or item.name] = item.name
    return names


def build_graph(trees, functions):
    """Arrow: called function -> usko call karne wala."""
    graph = nx.DiGraph()
    graph.add_nodes_from(functions)
    for caller, node in functions.items():
        module = caller.rsplit(".", 1)[0]
        imports = find_imports(module, trees[module])
        for call in ast.walk(node):
            if not isinstance(call, ast.Call):
                continue
            target = None
            func = call.func
            if isinstance(func, ast.Name):  # make_bill()
                target = imports.get(func.id, f"{module}.{func.id}")
            elif isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
                base = imports.get(func.value.id)  # billing.make_bill()
                if base:
                    target = f"{base}.{func.attr}"
            if target in functions:
                graph.add_edge(target, caller)
    return graph


def changed_functions(old, new):
    """Sirf code ka structure compare hota hai; comments/spaces ignore."""
    changes = {}
    for name in sorted(set(old) | set(new)):
        if name not in new:
            changes[name] = "DELETED"
        elif name not in old:
            changes[name] = "ADDED"
        elif ast.dump(old[name]) != ast.dump(new[name]):
            changes[name] = "CHANGED"
    return changes


def main():
    if len(sys.argv) != 3:
        sys.exit("Use: python impact.py <old_folder> <new_folder>")
    old_trees, new_trees = read_project(sys.argv[1]), read_project(sys.argv[2])
    old, new = find_functions(old_trees), find_functions(new_trees)
    changes = changed_functions(old, new)
    if not changes:
        print("No functions changed.")
        return

    # Deleted function ke callers bhi mile, isliye dono graphs jodte hain
    graph = nx.compose(build_graph(old_trees, old), build_graph(new_trees, new))

    for name, status in changes.items():
        print(f"\n{status}: {name}")
        distances = nx.single_source_shortest_path_length(graph, name)
        callers = sorted((d, f) for f, d in distances.items() if d > 0)
        if not callers:
            print("  No callers found")
        for depth, caller in callers:
            print(f"  level {depth}: {caller}")


if __name__ == "__main__":
    main()
