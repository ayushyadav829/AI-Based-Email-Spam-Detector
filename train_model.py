"""Train, compare and save the spam model (v3: also learns modern emails).
Run:  python train_model.py
Makes: spam_model.joblib, model_report.json, model_comparison.csv, confusion_matrix.png
"""
import json
import os
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             confusion_matrix, classification_report)
from sklearn.model_selection import train_test_split, GridSearchCV, StratifiedKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC
from preprocess import clean_text

# ====== CHANGE THESE 3 LINES ACCORDING TO YOUR CSV ======
CSV_PATH = "email.csv"
TEXT_COL = "text"
LABEL_COL = "label"
# =========================================================
EXTRA_CSV = "modern_emails.csv"      # optional: modern genuine + phishing emails (make_modern_data.py)

LABELS = {"spam": 1, "ham": 0, "1": 1, "0": 0, "1.0": 1, "0.0": 0}


def load(path, text_col, label_col):
    d = pd.read_csv(path, encoding="latin-1")[[text_col, label_col]].dropna().drop_duplicates()
    d["y"] = d[label_col].astype(str).str.strip().str.lower().map(LABELS)
    d = d.dropna(subset=["y"]).copy()
    d["y"] = d["y"].astype(int)
    d["clean"] = d[text_col].apply(clean_text)
    return d[d["clean"].str.len() > 0]


df = load(CSV_PATH, TEXT_COL, LABEL_COL)
print("Main data:", len(df), "| spam:", int(df.y.sum()), "| ham:", int((df.y == 0).sum()))
print("Cleaning text (may take a minute)...")

if os.path.exists(EXTRA_CSV):
    extra = load(EXTRA_CSV, "text", "label")
    print("Modern emails added to TRAINING only:", len(extra))
else:
    extra = pd.DataFrame({"clean": pd.Series([], dtype=object), "y": pd.Series([], dtype=int)})
    print("modern_emails.csv not found (run make_modern_data.py to create it)")

X_train, X_test, y_train, y_test = train_test_split(
    df["clean"], df["y"], test_size=0.2, stratify=df["y"], random_state=42)
X_train_aug = pd.concat([X_train, extra["clean"]])
y_train_aug = pd.concat([y_train, extra["y"]])


def make_pipe(clf):
    return Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=30000,
                                               sublinear_tf=True)),
                     ("clf", clf)])


candidates = {
    "Naive Bayes": (make_pipe(MultinomialNB()), {"clf__alpha": [0.05, 0.1, 0.5, 1.0]}),
    "Logistic Regression": (make_pipe(LogisticRegression(max_iter=2000, class_weight="balanced")),
                            {"clf__C": [1, 5, 10, 30]}),
    "SVM (Linear)": (make_pipe(LinearSVC(class_weight="balanced")),
                     {"clf__C": [0.1, 0.5, 1, 3, 5]}),
}

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)


def cv_scores(est):
    """5-fold CV on the main data; modern emails are always added to the training side only."""
    accs, f1s = [], []
    for tr, te in cv.split(df["clean"], df["y"]):
        m = clone(est)
        m.fit(pd.concat([df["clean"].iloc[tr], extra["clean"]]),
              pd.concat([df["y"].iloc[tr], extra["y"]]))
        p = m.predict(df["clean"].iloc[te])
        accs.append(accuracy_score(df["y"].iloc[te], p))
        f1s.append(f1_score(df["y"].iloc[te], p))
    return np.array(accs), np.array(f1s)


rows, fitted = [], {}
for name, (pipe, grid) in candidates.items():
    print(f"Training {name} ...")
    gs = GridSearchCV(pipe, grid, cv=3, scoring="f1", n_jobs=-1)
    gs.fit(X_train_aug, y_train_aug)
    pred = gs.predict(X_test)
    tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()
    accs, f1s = cv_scores(gs.best_estimator_)
    rows.append({
        "Model": name, "Best params": str(gs.best_params_),
        "Test Accuracy": accuracy_score(y_test, pred),
        "Test Precision": precision_score(y_test, pred),
        "Test Recall": recall_score(y_test, pred),
        "Test F1": f1_score(y_test, pred),
        "False Positives": int(fp), "False Negatives": int(fn),
        "CV Accuracy (5-fold)": accs.mean(), "CV Accuracy std": accs.std(),
        "CV F1 (5-fold)": f1s.mean(),
    })
    fitted[name] = (gs.best_estimator_, pred)

results = pd.DataFrame(rows)
results["_f1r"] = results["CV F1 (5-fold)"].round(2)
results = (results.sort_values(["_f1r", "False Positives"], ascending=[False, True])
           .drop(columns="_f1r"))
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 20)
print("\n", results.drop(columns=["Best params"]).round(4).to_string(index=False))
results.to_csv("model_comparison.csv", index=False)

best_name = results.iloc[0]["Model"]
best_est, best_pred = fitted[best_name]
print(f"\nBEST MODEL: {best_name}\n")
print(classification_report(y_test, best_pred, target_names=["Ham", "Spam"]))

cm = confusion_matrix(y_test, best_pred)
plt.figure(figsize=(4.5, 4))
sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
            xticklabels=["Ham", "Spam"], yticklabels=["Ham", "Spam"])
plt.xlabel("Predicted"); plt.ylabel("Actual"); plt.title(f"Confusion Matrix - {best_name}")
plt.tight_layout(); plt.savefig("confusion_matrix.png", dpi=150)

# ---- Final model: best settings, trained on ALL data, with probability output ----
all_clean = pd.concat([df["clean"], extra["clean"]])
all_y = pd.concat([df["y"], extra["y"]])
final_clf = best_est.named_steps["clf"]
if not hasattr(final_clf, "predict_proba"):
    final_clf = CalibratedClassifierCV(clone(final_clf), cv=5, method="sigmoid")
final_model = Pipeline([("tfidf", clone(best_est.named_steps["tfidf"])), ("clf", final_clf)])
final_model.fit(all_clean, all_y)

vec = TfidfVectorizer(sublinear_tf=True, min_df=3)
Xw = vec.fit_transform(all_clean)
lr = LogisticRegression(C=10, max_iter=2000, class_weight="balanced").fit(Xw, all_y)
weights = {w: float(c) for w, c in zip(vec.get_feature_names_out(), lr.coef_[0]) if abs(c) >= 1.0}

joblib.dump({"model": final_model, "name": best_name, "word_weights": weights}, "spam_model.joblib")

top = results.iloc[0]
report = {
    "best_model": best_name,
    "rows": int(len(df)), "spam": int(df.y.sum()), "ham": int((df.y == 0).sum()),
    "modern_rows": int(len(extra)),
    "cv_accuracy": float(top["CV Accuracy (5-fold)"]), "cv_std": float(top["CV Accuracy std"]),
    "test_accuracy": float(top["Test Accuracy"]), "test_precision": float(top["Test Precision"]),
    "test_recall": float(top["Test Recall"]), "test_f1": float(top["Test F1"]),
    "false_positives": int(top["False Positives"]), "false_negatives": int(top["False Negatives"]),
    "comparison": results.drop(columns=["Best params"]).round(4).to_dict(orient="records"),
}
with open("model_report.json", "w") as f:
    json.dump(report, f, indent=2)
print("\nSaved: spam_model.joblib, model_report.json, model_comparison.csv, confusion_matrix.png")
