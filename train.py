"""Step 4: predict which functions will behave differently after a change."""
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, cross_val_predict

FILES = ["data_shop.csv", "data.csv"]


def main():
    data = pd.concat([pd.read_csv(f).assign(project=f) for f in FILES],
                     ignore_index=True)
    features = pd.get_dummies(data.drop(columns=["mutant", "changed", "tested", "differs", "project"]))
    labels = data["differs"]
    # rows of the same mutant stay together, so the test is fair
    groups = data["project"] + "-" + data["mutant"].astype(str)

    model = RandomForestClassifier(n_estimators=200, max_depth=3, random_state=42)
    scores = cross_val_predict(model, features, labels, groups=groups,
                               cv=GroupKFold(5), method="predict_proba")[:, 1]

    print(f"Rows: {len(data)}, changed behaviour: {labels.sum()}")
    print(f"Features used: {features.shape[1]}")
    print("Random order   AUC: 0.50")
    print(f"Distance rule  AUC: {roc_auc_score(labels, -data['distance']):.2f}")
    print(f"ML model       AUC: {roc_auc_score(labels, scores):.2f}")


if __name__ == "__main__":
    main()