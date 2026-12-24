import ast
import json
import subprocess
import sys
from pathlib import Path


RUNNER = """
import importlib, json, sys
folder, module, name = sys.argv[1:4]
sys.path.insert(0, folder)
func = getattr(importlib.import_module(module), name)
results = []
for args in json.loads(sys.stdin.read()):
    try:
        results.append(repr(func(*args)))
    except Exception as e:
        results.append("ERROR " + type(e).__name__)
print("@@RESULT@@" + json.dumps(results))
"""


def run(folder, module, name, inputs):
    done = subprocess.run(
        [sys.executable, "-B", "-c", RUNNER, str(Path(folder).resolve()), module, name],
        input=json.dumps(inputs), capture_output=True, text=True, timeout=30,
    )
    if "@@RESULT@@" not in done.stdout:
        sys.exit(f"{folder} code failed to run:\n{done.stderr}")
    return json.loads(done.stdout.split("@@RESULT@@")[-1])


def show_prompt(old, new, module, name):
    print("inputs.json not found. Paste the text below into any AI chat:\n")
    print("-" * 60)
    print(f"Python function '{name}' has two versions. Give 10 test inputs")
    print("(normal, boundary and unusual values). Return only JSON: a list of argument lists.")
    print("Example: [[100], [0], [-5]]\n")
    for label, folder in (("OLD", old), ("NEW", new)):
        source = (Path(folder) / (module.replace(".", "/") + ".py")).read_text(encoding="utf-8")
        for node in ast.parse(source).body:
            if isinstance(node, ast.FunctionDef) and node.name == name:
                print(f"# {label}\n{ast.get_source_segment(source, node)}\n")
    print("-" * 60)
    print("Save the AI's JSON in 'inputs.json' and run the command again.")


def main():
    if len(sys.argv) != 4:
        sys.exit("Use: python compare.py old_code new_code module.function")
    old, new, target = sys.argv[1:]
    module, name = target.rsplit(".", 1)

    if not Path("inputs.json").exists():
        show_prompt(old, new, module, name)
        return

    inputs = json.loads(Path("inputs.json").read_text(encoding="utf-8-sig"))
    before = run(old, module, name, inputs)
    after = run(new, module, name, inputs)

    changed = 0
    for args, a, b in zip(inputs, before, after):
        if a != b:
            changed += 1
            print(f"DIFFERENT  input={args}  old={a}  new={b}")

    print(f"\n{len(inputs)} inputs tested, {changed} behaved differently.")
    if changed == 0:
        print("No difference found for these inputs. This does not prove the change is safe.")


if __name__ == "__main__":
    main()