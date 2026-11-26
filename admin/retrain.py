"""Safe re-training. Run from anywhere:  python admin/retrain.py
Adds user corrections (feedback.csv) to the training data, trains a candidate model, and replaces the
live model ONLY if it is not worse on a held-out test set. The old model is always backed up.
The running server picks up the new model by itself (no restart)."""
import csv, json, os, shutil, sys, time
import joblib, pandas as pd
from sklearn.base import clone
from sklearn.metrics import f1_score, precision_score, recall_score, accuracy_score
from sklearn.model_selection import train_test_split

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT); sys.path.insert(0, ROOT)
from preprocess import clean_text

TOLERANCE = 0.003          # new model may be at most this much lower in F1 than the old one
LABELS = {"spam": 1, "ham": 0, "1": 1, "0": 0, "1.0": 1, "0.0": 0}


def load(path, tcol="text", lcol="label"):
    if not os.path.exists(path):
        return pd.DataFrame({"clean": [], "y": []})
    d = pd.read_csv(path, encoding="latin-1")[[tcol, lcol]].dropna().drop_duplicates()
    d["y"] = d[lcol].astype(str).str.strip().str.lower().map(LABELS)
    d = d.dropna(subset=["y"]).copy(); d["y"] = d["y"].astype(int)
    d["clean"] = d[tcol].apply(clean_text)
    return d[d["clean"].str.len() > 0][["clean", "y"]]

main, extra, fb = load("email.csv"), load("modern_emails.csv"), load("feedback.csv")
if main.empty:
    sys.exit("email.csv not found or empty (put it in the project folder).")
print(f"main {len(main)} | modern {len(extra)} | user feedback {len(fb)}")

old = joblib.load("spam_model.joblib")
report = json.load(open("model_report.json")) if os.path.exists("model_report.json") else {}
old_f1 = report.get("test_f1", 0.0)

Xtr, Xte, ytr, yte = train_test_split(main["clean"], main["y"], test_size=0.2, stratify=main["y"], random_state=42)
train_X = pd.concat([Xtr, extra["clean"], fb["clean"]]); train_y = pd.concat([ytr, extra["y"], fb["y"]])
cand = clone(old["model"]).fit(train_X, train_y)
pred = cand.predict(Xte)
f1, pr, rc, ac = (f1_score(yte, pred), precision_score(yte, pred), recall_score(yte, pred), accuracy_score(yte, pred))
print(f"old F1 {old_f1:.4f}  ->  new F1 {f1:.4f}  (precision {pr:.4f}, recall {rc:.4f})")

ok = f1 >= old_f1 - TOLERANCE
if ok:
    os.makedirs("models", exist_ok=True)
    shutil.copy("spam_model.joblib", f"models/spam_model_{time.strftime('%Y%m%d_%H%M%S')}.joblib")   # backup
    final = clone(old["model"]).fit(pd.concat([main["clean"], extra["clean"], fb["clean"]]),
                                    pd.concat([main["y"], extra["y"], fb["y"]]))
    joblib.dump({**old, "model": final}, "spam_model.tmp"); os.replace("spam_model.tmp", "spam_model.joblib")
    report.update(test_f1=float(f1), test_precision=float(pr), test_recall=float(rc), test_accuracy=float(ac),
                  rows=int(len(main)))
    json.dump(report, open("model_report.json", "w"), indent=2)
    print("NEW MODEL SAVED. Old one is backed up in the models/ folder.")
else:
    print("New model was worse, so the OLD model is kept. Nothing changed.")

new_log = not os.path.exists("retrain_log.csv")
with open("retrain_log.csv", "a", newline="") as f:
    w = csv.writer(f)
    if new_log: w.writerow(["time", "feedback_rows", "old_f1", "new_f1", "promoted"])
    w.writerow([time.strftime("%Y-%m-%d %H:%M"), len(fb), round(old_f1, 4), round(f1, 4), ok])
