from pathlib import Path

CHANGES = {
    "Folder nahi mila": "Folder not found",
    "Koi function nahi badla.": "No functions changed.",
    "Koi caller nahi mila": "No callers found",
    "ka code nahi chala": "code failed to run",
    "inputs.json nahi mili. Neeche ka text kisi AI chat mein paste karo:":
        "inputs.json not found. Paste the text below into any AI chat:",
    "ke do versions hain. 10 test inputs do": "has two versions. Give 10 test inputs",
    "(normal, boundary aur ajeeb values). Sirf JSON do: list of argument lists.":
        "(normal, boundary and unusual values). Return only JSON: a list of argument lists.",
    "AI ka JSON 'inputs.json' file mein save karo aur command dobara chalao.":
        "Save the AI's JSON in 'inputs.json' and run the command again.",
    "inputs chale, {changed} mein farak mila.": "inputs tested, {changed} behaved differently.",
    "In inputs par farak nahi mila. Iska matlab 'safe' hona saabit nahi hai.":
        "No difference found for these inputs. This does not prove the change is safe.",
    "(sirf ek version mein hai)": "(exists in only one version)",
    "INPUTS NAHI  ": "NO INPUTS    ",
    "} banao": "} is missing",
    '"FARAK NAHI"': '"SAME"',
    '"FARAK"': '"DIFFERENT"',
    'f"FARAK  input': 'f"DIFFERENT  input',
}

for name in ["impact.py", "compare.py", "check_all.py"]:
    path = Path(name)
    if not path.exists():
        print("Not found:", name)
        continue
    text = path.read_text(encoding="utf-8")
    for old, new in CHANGES.items():
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    print("Updated:", name)