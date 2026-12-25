"""Build one dataset from every project in the projects folder."""
import ast
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
BRANCHES = (ast.If, ast.For, ast.While, ast.IfExp, ast.BoolOp)


def function_stats(folder):
    stats = {}
    for path in folder.rglob("*.py"):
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


def collect(project):
    work = ROOT / "work" / project.name
    work.mkdir(parents=True, exist_ok=True)
    for script, folders in (("ai_inputs.py", [project, project]),
                            ("mutate.py", [project])):
        subprocess.run([sys.executable, str(ROOT / script), *map(str, folders)],
                       cwd=work, check=True)
    data = pd.read_csv(work / "data.csv")
    stats = function_stats(project)
    for role in ("changed", "tested"):
        for key in ("lines", "branches", "calls"):
            data[f"{role}_{key}"] = [stats[name][key] for name in data[role]]
    return data.assign(project=project.name)


def main():
    frames = [pd.read_csv(ROOT / f).assign(project=f)
              for f in ("data_shop.csv", "data.csv")]
    for project in sorted((ROOT / "projects").iterdir()):
        if project.is_dir():
            frames.append(collect(project))
    data = pd.concat(frames, ignore_index=True)
    data.to_csv(ROOT / "all_data.csv", index=False)
    print(f"all_data.csv: {len(data)} rows from {len(frames)} projects")


if __name__ == "__main__":
    main()
