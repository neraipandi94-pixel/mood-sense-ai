"""
Build the MoodSense AI emotion dataset from dair-ai/emotion (Hugging Face).

Dataset: dair-ai/emotion
  Licence: CC BY 4.0
  URL: https://huggingface.co/datasets/dair-ai/emotion
  Labels: sadness(0), joy(1), love(2), anger(3), fear(4), surprise(5)

We map 6 source labels → 5 MoodSense categories:
  joy + love  → Happy
  anger       → Angry
  sadness     → Sad
  fear        → Fear
  surprise    → Excited

The resulting CSV is saved to training/dataset/emotion_data.csv
"""

from pathlib import Path
import pandas as pd
from datasets import load_dataset

OUT_DIR = Path(__file__).parent / "dataset"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_CSV = OUT_DIR / "emotion_data.csv"

LABEL_MAP = {
    0: "Sad",       # sadness
    1: "Happy",     # joy
    2: "Happy",     # love → Happy (closest category)
    3: "Angry",     # anger
    4: "Fear",      # fear
    5: "Excited",   # surprise → Excited
}

print("Downloading dair-ai/emotion from Hugging Face (CC BY 4.0)…")
ds = load_dataset("dair-ai/emotion", trust_remote_code=True)

frames = []
for split_name in ("train", "validation", "test"):
    split = ds[split_name]
    df = split.to_pandas()
    df = df.rename(columns={"text": "text", "label": "label_id"})
    df["mood"] = df["label_id"].map(LABEL_MAP)
    frames.append(df[["text", "mood"]])

full = pd.concat(frames, ignore_index=True)

# --- clean ---
full["text"] = full["text"].astype(str).str.strip()
full = full[full["text"] != ""]
full = full.drop_duplicates(subset="text", keep="first")
full = full[full["mood"].notna()].reset_index(drop=True)

print(f"\nTotal rows after cleaning: {len(full)}")
print(full["mood"].value_counts().to_dict())

full.to_csv(OUT_CSV, index=False, encoding="utf-8")
print(f"\nSaved to {OUT_CSV}")
