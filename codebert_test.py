"""Does CodeBERT similarity improve the ranking on the unseen library?"""
import ast
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from transformers import AutoModel, AutoTokenizer

FOLDERS = {"data_shop.csv": "new_code", "data.csv": "practice",
           "bank": "projects/bank", "grades": "projects/grades",
           "travel": "projects/travel", "humanize": "real_projects/humanize"}
DROP = ["mutant", "changed", "tested", "differs", "project"]

tokenizer = AutoTokenizer.from_pretrained("microsoft/codebert-base")
encoder = AutoModel.from_pretrained("microsoft/codebert-base").eval()
cache = {}


def sources(folder):
    found = {}
    for path in Path(folder).rglob("*.py"):
        module = ".".join(path.relative_to(folder).with_suffix("").parts)
        text = path.read_text(encoding="utf-8-sig")
        for node in ast.parse(text).body:
            if isinstance(node, ast.FunctionDef):
                found[f"{module}.{node.name}"] = ast.get_source_segment(text, node)
    return found


def embed(code):
    if code not in cache:
        tokens = tokenizer(code, return_tensors="pt", truncation=True, max_length=512)
        with torch.no_grad():
            vector = encoder(**tokens).last_hidden_state[0].mean(dim=0)
        cache[code] = vector / vector.norm()
    return cache[code]


def add_similarity(data):
    code = {name: sources(FOLDERS[name]) for name in data["project"].unique()}
    data["similarity"] = [
        float(embed(code[p][c]) @ embed(code[p][t]))
        for p, c, t in zip(data["project"], data["changed"], data["tested"])]
    return data


train = add_similarity(pd.read_csv("all_data.csv"))
test = add_similarity(pd.read_csv("real_data.csv"))


def predict(drop):
    X = pd.get_dummies(train.drop(columns=drop))
    T = pd.get_dummies(test.drop(columns=drop)).reindex(columns=X.columns, fill_value=0)
    model = RandomForestClassifier(n_estimators=200, max_depth=3, random_state=42)
    return model.fit(X, train["differs"]).predict_proba(T)[:, 1]


test["base"] = predict(DROP + ["similarity"])
test["bert"] = predict(DROP)

parts = [part for _, part in test.groupby("mutant")]
random = np.random.default_rng(42)
gaps = []
for _ in range(2000):
    sample = pd.concat([parts[i] for i in random.integers(0, len(parts), len(parts))])
    gaps.append(roc_auc_score(sample["differs"], sample["bert"])
                - roc_auc_score(sample["differs"], sample["base"]))
low, high = np.percentile(gaps, [2.5, 97.5])

print(f"ML without CodeBERT AUC: {roc_auc_score(test['differs'], test['base']):.2f}")
print(f"ML with CodeBERT    AUC: {roc_auc_score(test['differs'], test['bert']):.2f}")
print(f"Difference, 95% range: {low:+.2f} to {high:+.2f}")
