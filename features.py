"""Add code features of the changed and tested functions to the data files."""
import ast
from pathlib import Path

import pandas as pd

SOURCES = {"data_shop.csv": "new_code", "data.csv": "practice"}
BRANCHES = (ast.If, ast.For, ast.While, ast.IfExp, ast.BoolOp)


def function_stats(folder):
    stats = {}
    for path in Path(folder).rglob("*.py"):
        module = ".".join(path.relative_to(folder).with_suffix("").parts)
        for func in ast.parse(path.read_text(encoding="utf-8-sig")).body:
            if isinstance(func, ast.FunctionDef):
                nodes = list(ast.walk(func))
                stats[f"{module}.{func.name}"] = {
                    "lines": func.end_lineno - func.lineno + 1,
                    "branches": sum(isinstance(n, BRANCHES) for n in nodes),
                    "calls": sum(isinstance(n, ast.Call) for n in nodes),
                }
    return stats


for file, folder in SOURCES.items():
    data = pd.read_csv(file)
    stats = function_stats(folder)
    for role in ("changed", "tested"):
        for key in ("lines", "branches", "calls"):
            data[f"{role}_{key}"] = [stats[name][key] for name in data[role]]
    data.to_csv(file, index=False)
    print("Updated:", file)