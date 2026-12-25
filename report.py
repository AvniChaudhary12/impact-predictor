"""Step 6: is the ML model really better? Per-project scores, confidence, graph."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, cross_val_predict

data = pd.read_csv("all_data.csv")
features = pd.get_dummies(data.drop(columns=["mutant", "changed", "tested", "differs", "project"]))
labels = data["differs"]
model = RandomForestClassifier(n_estimators=200, max_depth=3, random_state=42)
data["ml"] = cross_val_predict(model, features, labels, groups=data["project"],
                               cv=GroupKFold(data["project"].nunique()),
                               method="predict_proba")[:, 1]
data["rule"] = -data["distance"]

print(f"{'project':<16}{'rows':>6}{'rule':>7}{'ML':>7}")
for name, part in data.groupby("project"):
    if part["differs"].nunique() == 2:
        print(f"{name:<16}{len(part):>6}"
              f"{roc_auc_score(part['differs'], part['rule']):>7.2f}"
              f"{roc_auc_score(part['differs'], part['ml']):>7.2f}")

# resample whole mutants 2000 times to see how much the gap can move
groups = [part for _, part in data.groupby(["project", "mutant"])]
random = np.random.default_rng(42)
gaps = []
for _ in range(2000):
    sample = pd.concat([groups[i] for i in random.integers(0, len(groups), len(groups))])
    gaps.append(roc_auc_score(sample["differs"], sample["ml"])
                - roc_auc_score(sample["differs"], sample["rule"]))
low, high = np.percentile(gaps, [2.5, 97.5])
print(f"\nML minus rule, 95% range: {low:+.2f} to {high:+.2f}")

model.fit(features, labels)
importance = pd.Series(model.feature_importances_, index=features.columns).sort_values()

figure, (left, right) = plt.subplots(1, 2, figsize=(12, 5))
left.bar(["Random", "Distance rule", "ML model"],
         [0.5, roc_auc_score(labels, data["rule"]), roc_auc_score(labels, data["ml"])])
left.set_ylim(0, 1)
left.set_title("AUC (higher is better)")
right.barh(importance.index, importance.values)
right.set_title("Which features the model uses")
figure.tight_layout()
figure.savefig("results.png", dpi=150)
print("Graph saved: results.png")