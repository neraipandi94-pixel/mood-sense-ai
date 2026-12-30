"""Train and evaluate the local 10-class TF-IDF + LogisticRegression emotion classifier.

Run:
  python backend/ml/build_dataset.py
  python backend/ml/train.py
"""

from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = Path(__file__).resolve().parent / "mood_data.csv"
MODEL_PATH = Path(__file__).resolve().parent / "mood_model.joblib"
REPORT_PATH = ROOT / "reports" / "model_evaluation.txt"

EMOTIONS = [
    "Happy", "Sadness", "Anger", "Fear", "Surprise",
    "Love", "Excitement", "Anxiety", "Boredom", "Neutral",
]


def build_features() -> FeatureUnion:
    return FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
    ])


def main() -> None:
    if not DATA_PATH.exists():
        raise SystemExit("Dataset missing. Run 'python backend/ml/build_dataset.py' first.")
    df = pd.read_csv(DATA_PATH)
    df["text"] = df["text"].astype(str).str.strip()
    df["mood"] = df["mood"].astype(str).str.strip()
    df = df[(df["text"] != "") & (df["mood"].isin(EMOTIONS))]
    df = df.drop_duplicates(subset="text").reset_index(drop=True)
    counts = df["mood"].value_counts()
    missing = [m for m in EMOTIONS if counts.get(m, 0) < 10]
    if missing:
        raise SystemExit(f"Not enough examples for: {missing}")

    train_x, test_x, train_y, test_y = train_test_split(
        df["text"], df["mood"], test_size=0.2, random_state=42, stratify=df["mood"]
    )
    features = build_features()
    x_train = features.fit_transform(train_x)
    x_test = features.transform(test_x)
    clf = LogisticRegression(C=0.8, max_iter=2000)
    clf.fit(x_train, train_y)

    preds = clf.predict(x_test)
    classes = list(clf.classes_)
    acc = accuracy_score(test_y, preds)
    f1 = f1_score(test_y, preds, average="weighted", zero_division=0)
    report = classification_report(test_y, preds, labels=classes, zero_division=0)
    cm = confusion_matrix(test_y, preds, labels=classes)
    header = " " * 12 + "".join(f"{c:>11}" for c in classes)
    cm_text = header + "\n" + "\n".join(
        f"{label:<12}" + "".join(f"{v:>11}" for v in row) for label, row in zip(classes, cm)
    )

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        "MoodSense AI - local 10-class classifier evaluation\n"
        "===================================================\n\n"
        f"Dataset: backend/ml/mood_data.csv ({len(df)} unique sentences)\n"
        f"Split: {len(train_x)} train / {len(test_x)} test (stratified, seed 42)\n"
        "Features: TF-IDF word 1-2 grams + char_wb 2-5 grams\n"
        "Model: LogisticRegression(C=0.8, max_iter=2000)\n\n"
        f"Accuracy: {acc:.4f}\nWeighted F1: {f1:.4f}\n\n"
        "Confusion matrix (rows=true, cols=predicted)\n"
        + cm_text + "\n\nPer-class report\n" + report,
        encoding="utf-8",
    )
    joblib.dump({"vectorizer": features, "classifier": clf, "classes": classes}, MODEL_PATH)
    print(f"Accuracy={acc:.4f}  Weighted F1={f1:.4f}")
    print(f"Saved model: {MODEL_PATH}")
    print(f"Saved report: {REPORT_PATH}")
    print(report)


if __name__ == "__main__":
    main()
