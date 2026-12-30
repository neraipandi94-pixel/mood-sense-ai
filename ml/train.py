"""Train the MoodSense AI mood classifier and save ml/mood_model.joblib."""

from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_union

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = Path(__file__).resolve().parent / "mood_data.csv"
MODEL_PATH = Path(__file__).resolve().parent / "mood_model.joblib"
REPORT_PATH = ROOT / "reports" / "model_evaluation.txt"
MOODS = ["Happy", "Excited", "Sad", "Angry", "Bored"]


def build_features():
    return make_union(
        TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english"),
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True),
    )


def load_dataset() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH)
    if list(df.columns) != ["text", "mood"]:
        raise ValueError(f"Expected columns text,mood but found {list(df.columns)}")
    df["text"] = df["text"].astype(str).str.strip()
    df["mood"] = df["mood"].astype(str).str.strip().str.title()
    before = len(df)
    df = df[(df["text"] != "") & (df["mood"].isin(MOODS))]
    df = df.drop_duplicates(subset="text", keep="first").reset_index(drop=True)
    removed = before - len(df)
    counts = df["mood"].value_counts()
    if len(df) < 125:
        raise ValueError(f"Dataset too small after cleaning: {len(df)} rows (min 125).")
    missing = [m for m in MOODS if counts.get(m, 0) < 25]
    if missing:
        raise ValueError(f"These moods have fewer than 25 sentences: {missing}.")

    print("Dataset validation")
    print(f"  rows kept    : {len(df)}")
    print(f"  rows dropped : {removed} (empty or duplicate)")
    for mood in MOODS:
        print(f"  {mood:<8}    : {counts.get(mood, 0)} sentences")
    return df


def main() -> None:
    df = load_dataset()

    train_texts, test_texts, train_labels, test_labels = train_test_split(
        df["text"], df["mood"], test_size=0.2, random_state=42, stratify=df["mood"]
    )
    print(f"\nStratified split: {len(train_texts)} train / {len(test_texts)} test")

    features = build_features()
    X_train = features.fit_transform(train_texts)
    X_test = features.transform(test_texts)

    classifier = LogisticRegression(C=0.5, max_iter=2000)
    classifier.fit(X_train, train_labels)

    predictions = classifier.predict(X_test)
    classes = list(classifier.classes_)

    accuracy = accuracy_score(test_labels, predictions)
    precision = precision_score(test_labels, predictions, average="weighted", zero_division=0)
    recall = recall_score(test_labels, predictions, average="weighted", zero_division=0)
    f1 = f1_score(test_labels, predictions, average="weighted", zero_division=0)
    cm = confusion_matrix(test_labels, predictions, labels=classes)
    report = classification_report(test_labels, predictions, labels=classes, zero_division=0)

    header = " " * 10 + "".join(f"{c:>9}" for c in classes)
    print("\nTest-set evaluation")
    print(f"  Accuracy : {accuracy:.4f}")
    print(f"  Precision: {precision:.4f}")
    print(f"  Recall   : {recall:.4f}")
    print(f"  F1-score : {f1:.4f}")
    print("\nConfusion matrix (rows = true, columns = predicted)")
    print(header)
    for label, row in zip(classes, cm):
        print(f"{label:<10}" + "".join(f"{v:>9}" for v in row))
    print("\nPer-class report")
    print(report)

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        "MoodSense AI - model evaluation\n"
        "===============================\n\n"
        f"Dataset file      : ml/mood_data.csv\n"
        f"unique sentences  : {len(df)}\n"
        f"train / test      : {len(train_texts)} / {len(test_texts)} (stratified, random_state=42)\n\n"
        "Features          : TF-IDF word unigrams+bigrams (English stop words removed)\n"
        "                    TF-IDF char_wb 2-5 grams, sublinear tf, feature union\n"
        "Model             : LogisticRegression(C=0.5, max_iter=2000)\n\n"
        f"Accuracy  : {accuracy:.4f}\n"
        f"Precision : {precision:.4f}\n"
        f"Recall    : {recall:.4f}\n"
        f"F1-score  : {f1:.4f}\n\n"
        "Confusion matrix (rows = true, columns = predicted)\n"
        f"{header}\n"
        + "".join(f"{label:<10}" + "".join(f"{v:>9}" for v in row) + "\n" for label, row in zip(classes, cm))
        + "\nPer-class report\n"
        + report,
        encoding="utf-8",
    )
    print(f"Saved evaluation report to {REPORT_PATH}")

    joblib.dump(
        {"vectorizer": features, "classifier": classifier, "classes": classes},
        MODEL_PATH,
    )
    print(f"Saved trained model to {MODEL_PATH}")


if __name__ == "__main__":
    main()
