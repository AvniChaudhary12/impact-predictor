"""Find changed functions and methods, and everything that calls them."""
import ast
import sys
from pathlib import Path

import networkx as nx

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def read_project(folder):
    """Parse every .py file (virtual environments are skipped)."""
    root = Path(folder)
    if not root.is_dir():
        sys.exit(f"Folder not found: {folder}")
    trees = {}
    for path in root.rglob("*.py"):
        relative = path.relative_to(root)
        if {"venv", ".venv", "site-packages"} & set(relative.parts):
            continue
        module = ".".join(relative.with_suffix("").parts)
        try:
            trees[module] = ast.parse(path.read_text(encoding="utf-8-sig"))
        except (SyntaxError, UnicodeDecodeError):
            print(f"Skipped (cannot read): {relative}")
    return trees


def find_functions(trees, methods=False):
    """Return {"pricing.get_discount": node}. With methods=True, class methods too."""
    functions = {}
    for module, tree in trees.items():
        for node in tree.body:
            if isinstance(node, FUNCTIONS):
                functions[f"{module}.{node.name}"] = node
            elif methods and isinstance(node, ast.ClassDef):
                for item in node.body:
                    if isinstance(item, FUNCTIONS):
                        functions[f"{module}.{node.name}.{item.name}"] = item
    return functions


def find_imports(module, tree):
    """Map each imported name to what it really points to."""
    names = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:  # from .pricing import x
                package = module.split(".")[:-node.level]
                base = ".".join(package + ([base] if base else []))
            for item in node.names:
                full = f"{base}.{item.name}" if base else item.name
                names[item.asname or item.name] = full
        elif isinstance(node, ast.Import):
            for item in node.names:
                names[item.asname or item.name] = item.name
    return names


def build_graph(trees, functions):
    """Arrow: called function -> the function that calls it."""
    graph = nx.DiGraph()
    graph.add_nodes_from(functions)
    for caller, node in functions.items():
        owner = caller.rsplit(".", 1)[0]  # module, or module.Class
        module = owner if owner in trees else owner.rsplit(".", 1)[0]
        imports = find_imports(module, trees[module])
        for call in ast.walk(node):
            if not isinstance(call, ast.Call):
                continue
            target = None
            func = call.func
            if isinstance(func, ast.Name):  # make_bill()
                target = imports.get(func.id, f"{module}.{func.id}")
            elif isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
                if func.value.id in ("self", "cls") and owner != module:
                    target = f"{owner}.{func.attr}"
                else:
                    base = imports.get(func.value.id)  # billing.make_bill()
                    if base is None and f"{module}.{func.value.id}.{func.attr}" in functions:
                        base = f"{module}.{func.value.id}"
                    if base:
                        target = f"{base}.{func.attr}"
            if target and target not in functions:
                target = f"{target}.__init__"  # Cart() runs Cart.__init__
            if target in functions:
                graph.add_edge(target, caller)
    return graph


def changed_functions(old, new):
    """Compare code structure only; comments and spaces are ignored."""
    changes = {}
    for name in sorted(set(old) | set(new)):
        if name not in new:
            changes[name] = "DELETED"
        elif name not in old:
            changes[name] = "ADDED"
        elif ast.dump(old[name]) != ast.dump(new[name]):
            changes[name] = "CHANGED"
    return changes


def module_level(trees):
    """Code outside any function or class, as one caller per file."""
    skip = FUNCTIONS + (ast.ClassDef,)
    return {f"{module}.<module>": ast.Module(
                body=[n for n in tree.body if not isinstance(n, skip)], type_ignores=[])
            for module, tree in trees.items()}


def main():
    if len(sys.argv) != 3:
        sys.exit("Use: python impact.py <old_folder> <new_folder>")
    old_trees, new_trees = read_project(sys.argv[1]), read_project(sys.argv[2])
    old = find_functions(old_trees, methods=True)
    new = find_functions(new_trees, methods=True)
    changes = changed_functions(old, new)
    if not changes:
        print("No functions changed.")
        return

    graph = nx.compose(
        build_graph(old_trees, {**old, **module_level(old_trees)}),
        build_graph(new_trees, {**new, **module_level(new_trees)}))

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
