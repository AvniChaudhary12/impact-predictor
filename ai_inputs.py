"""Step 2: generate test inputs automatically (local AI + boundary values)."""
import ast
import json
import sys
import time
import urllib.request
from pathlib import Path

import networkx as nx

from compare import run
from impact import build_graph, changed_functions, find_functions, read_project

MODEL = "qwen2.5-coder:1.5b"
URL = "http://localhost:11434/api/generate"
SCHEMA = {
    "type": "object",
    "properties": {"inputs": {"type": "array", "items": {"type": "array"}}},
    "required": ["inputs"],
}


def read_source(folder, module):
    path = Path(folder) / (module.replace(".", "/") + ".py")
    return path.read_text(encoding="utf-8-sig")


def param_range(source, name):
    """Return (required, total) number of parameters of a function."""
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            total = len(node.args.args)
            return total - len(node.args.defaults), total
    return None


def boundary_values(folders):
    """Take every number written in the code, plus one below and one above."""
    values = set()
    for folder in folders:
        for path in Path(folder).rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
                if isinstance(node, ast.Constant) and type(node.value) in (int, float):
                    values |= {node.value - 1, node.value, node.value + 1}
    return sorted(values)


def ask_ai(source, name, required, total):
    prompt = (
        f"Here is a Python file:\n\n{source}\n\n"
        f"Give 10 test inputs for the function '{name}'. "
        "Each input is a list of arguments. Include normal, edge and unusual values."
    )
    body = json.dumps({
        "model": MODEL, "prompt": prompt, "format": SCHEMA,
        "stream": False, "options": {"temperature": 0.2, "num_predict": 600},
    }).encode()
    request = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    for _ in range(3):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                answer = json.loads(json.load(response)["response"])
            good = [a for a in answer["inputs"]
                    if isinstance(a, list) and required <= len(a) <= total]
            if good:
                return good
        except (ValueError, KeyError, TypeError):
            pass  # bad answer from the model, try again
        except TimeoutError:
            print('  AI too slow, trying again')
        except urllib.error.HTTPError as error:
            print(f'  Ollama error {error.code}, waiting and trying again')
            time.sleep(15)
        except OSError as error:
            sys.exit(f"Could not reach Ollama. Is it running? ({error})")
    return []


def useful(old_dir, new_dir, module, name, candidates):
    """Drop duplicates and inputs that fail on both versions."""
    unique = list({json.dumps(c): c for c in candidates}.values())
    if not unique:
        return []
    before = run(old_dir, module, name, unique)
    after = run(new_dir, module, name, unique)
    return [c for c, a, b in zip(unique, before, after)
            if not (a.startswith("ERROR") and b.startswith("ERROR"))]


def main():
    if len(sys.argv) != 3:
        sys.exit("Use: python ai_inputs.py old_code new_code")
    old_dir, new_dir = sys.argv[1:]
    old_trees, new_trees = read_project(old_dir), read_project(new_dir)
    old, new = find_functions(old_trees), find_functions(new_trees)
    graph = nx.compose(build_graph(old_trees, old), build_graph(new_trees, new))

    targets = set()
    for changed in (new if old_dir == new_dir else changed_functions(old, new)):
        targets |= {changed} | nx.descendants(graph, changed)

    Path("inputs").mkdir(exist_ok=True)
    numbers = boundary_values([old_dir, new_dir])

    for target in sorted(targets):
        file = Path("inputs") / f"{target}.json"
        if file.exists():
            print(f"KEPT    {target} (file already exists)")
            continue
        if target not in old or target not in new:
            print(f"SKIP    {target} (exists in only one version)")
            continue
        module, name = target.rsplit(".", 1)
        source = read_source(new_dir, module)
        params = param_range(source, name)
        if params is None:
            print(f"SKIP    {target} (not a top-level function)")
            continue
        required, total = params
        if total == 0:
            candidates = [[]]
        else:
            print(f"Asking AI about {target} ...")
            candidates = ask_ai(source, name, required, total)
            texts = sum(isinstance(c[0], str) for c in candidates if c)
            if required <= 1 <= total and texts <= len(candidates) / 2:
                candidates += [[v] for v in numbers] + [[[v]] for v in numbers]
        inputs = useful(old_dir, new_dir, module, name, candidates)
        if len(inputs) < 5 and required <= 1 <= total:
            candidates += [[v] for v in numbers]
            inputs = useful(old_dir, new_dir, module, name, candidates)
        if inputs:
            file.write_text(json.dumps(inputs), encoding="utf-8")
            print(f"SAVED   {target} ({len(inputs)} inputs)")
        else:
            print(f"FAILED  {target} (no usable inputs, write this file yourself)")


if __name__ == "__main__":
    main()