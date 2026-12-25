"""Train on the example projects, test on a real library the model never saw."""
import shutil
from pathlib import Path

import humanize
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

from collect import collect

DROP = ["mutant", "changed", "tested", "differs", "project"]
project = Path("real_projects/humanize").resolve()
if not project.exists():
    shutil.copytree(Path(humanize.__file__).parent, project / "humanize",
                    ignore=shutil.ignore_patterns("__pycache__", "locale"))

real = collect(project)
real.to_csv("real_data.csv", index=False)

train = pd.read_csv("all_data.csv")
X = pd.get_dummies(train.drop(columns=DROP))
T = pd.get_dummies(real.drop(columns=DROP)).reindex(columns=X.columns, fill_value=0)
model = RandomForestClassifier(n_estimators=200, max_depth=3, random_state=42)
real["ml"] = model.fit(X, train["differs"]).predict_proba(T)[:, 1]
real["rule"] = -real["distance"]

parts = [part for _, part in real.groupby("mutant")]
random = np.random.default_rng(42)
gaps = []
for _ in range(2000):
    sample = pd.concat([parts[i] for i in random.integers(0, len(parts), len(parts))])
    gaps.append(roc_auc_score(sample["differs"], sample["ml"])
                - roc_auc_score(sample["differs"], sample["rule"]))
low, high = np.percentile(gaps, [2.5, 97.5])

print(f"Real library rows: {len(real)}, changed behaviour: {real['differs'].sum()}")
print(f"Distance rule  AUC: {roc_auc_score(real['differs'], real['rule']):.2f}")
print(f"ML model       AUC: {roc_auc_score(real['differs'], real['ml']):.2f}")
print(f"ML minus rule, 95% range: {low:+.2f} to {high:+.2f}")
