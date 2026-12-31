"""
Train the MoodSense AI emotion classifier on the dair-ai/emotion dataset.

Features  : TF-IDF word (1-2grams) + char_wb (2-5grams), sublinear_tf
Classifier: LogisticRegression with class_weight='balanced' (handles imbalance)
Output    : ml/mood_model.joblib  (replaces old 289-sentence model)
Report    : training/evaluation_results/report.txt

Run from the project root:
    python training/train_model.py
"""

from pathlib import Path
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, classification_report, confusion_matrix,
    f1_score, precision_score, recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_union

ROOT    = Path(__file__).resolve().parents[1]
DATA    = Path(__file__).parent / "dataset" / "emotion_data.csv"
OUT     = ROOT / "ml" / "mood_model.joblib"
RESULTS = Path(__file__).parent / "evaluation_results"
RESULTS.mkdir(parents=True, exist_ok=True)

MOODS = ["Happy", "Excited", "Sad", "Angry", "Fear"]

# ── load & validate ──────────────────────────────────────────────
df = pd.read_csv(DATA)
df["text"] = df["text"].astype(str).str.strip()
df["mood"] = df["mood"].astype(str).str.strip().str.title()
df = df[df["text"] != ""].drop_duplicates(subset="text")
df = df[df["mood"].isin(MOODS)].reset_index(drop=True)

print(f"Dataset: {len(df)} rows")
print(df["mood"].value_counts().to_dict())

# ── stratified split ─────────────────────────────────────────────
X_train, X_test, y_train, y_test = train_test_split(
    df["text"], df["mood"], test_size=0.15, random_state=42, stratify=df["mood"]
)
print(f"\nTrain: {len(X_train)}  Test: {len(X_test)}")

# ── features ─────────────────────────────────────────────────────
features = make_union(
    TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english", max_features=80_000),
    TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, max_features=80_000),
)
X_tr = features.fit_transform(X_train)
X_te = features.transform(X_test)

# ── model ─────────────────────────────────────────────────────────
# class_weight='balanced' compensates for Happy >> Fear/Excited
clf = LogisticRegression(C=1.0, max_iter=3000, class_weight="balanced")
clf.fit(X_tr, y_train)

# ── evaluate ──────────────────────────────────────────────────────
preds = clf.predict(X_te)
classes = list(clf.classes_)

acc  = accuracy_score(y_test, preds)
prec = precision_score(y_test, preds, average="weighted", zero_division=0)
rec  = recall_score(y_test, preds, average="weighted", zero_division=0)
f1   = f1_score(y_test, preds, average="weighted", zero_division=0)
cm   = confusion_matrix(y_test, preds, labels=classes)
rpt  = classification_report(y_test, preds, labels=classes, zero_division=0)

header = " " * 10 + "".join(f"{c:>10}" for c in classes)
cm_str = header + "\n" + "".join(
    f"{label:<10}" + "".join(f"{v:>10}" for v in row) + "\n"
    for label, row in zip(classes, cm)
)

print(f"\nAccuracy : {acc:.4f}")
print(f"Precision: {prec:.4f}")
print(f"Recall   : {rec:.4f}")
print(f"F1-score : {f1:.4f}")
print("\nConfusion matrix:\n" + cm_str)
print(rpt)

# ── save model ────────────────────────────────────────────────────
bundle = {"vectorizer": features, "classifier": clf, "classes": classes}
joblib.dump(bundle, OUT)
print(f"Saved model → {OUT}")

# ── save report ───────────────────────────────────────────────────
report_path = RESULTS / "report.txt"
report_path.write_text(
    f"MoodSense AI — model evaluation\n"
    f"================================\n\n"
    f"Dataset  : dair-ai/emotion (CC BY 4.0)\n"
    f"Rows     : {len(df)}\n"
    f"Classes  : {', '.join(MOODS)}\n"
    f"Split    : 85% train / 15% test (stratified)\n\n"
    f"Accuracy : {acc:.4f}\n"
    f"Precision: {prec:.4f}\n"
    f"Recall   : {rec:.4f}\n"
    f"F1-score : {f1:.4f}\n\n"
    f"Confusion matrix:\n{cm_str}\n"
    f"Per-class report:\n{rpt}",
    encoding="utf-8",
)
print(f"Saved report → {report_path}")
