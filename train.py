"""Step 4: predict behaviour changes, tested on a project the model never saw."""
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, cross_val_predict


def main():
    data = pd.read_csv("all_data.csv")
    features = pd.get_dummies(data.drop(columns=["mutant", "changed", "tested", "differs", "project"]))
    labels = data["differs"]
    groups = data["project"]

    model = RandomForestClassifier(n_estimators=200, max_depth=3, random_state=42)
    scores = cross_val_predict(model, features, labels, groups=groups,
                               cv=GroupKFold(groups.nunique()),
                               method="predict_proba")[:, 1]

    print(f"Rows: {len(data)}, projects: {groups.nunique()}")
    print("Random order   AUC: 0.50")
    print(f"Distance rule  AUC: {roc_auc_score(labels, -data['distance']):.2f}")
    print(f"ML model       AUC: {roc_auc_score(labels, scores):.2f}")


if __name__ == "__main__":
    main()
