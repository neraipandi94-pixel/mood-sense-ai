# MoodSense AI — Text-in, AI-out

**Assignment:** Forward Deployed AI and Business Systems Engineering — Mini Project  
**Problem statement:** Text-in, AI-out  

---

## What it does

A user types any English sentence. The app sends it to the backend, the ML model reads it, and the page shows the predicted mood. No external AI APIs are used — the model runs fully locally.

**Five mood labels:** Happy · Excited · Sad · Angry · Bored

---

## Live demo sentences

| Sentence | Expected mood |
|---|---|
| I feel wonderful and grateful today | Happy |
| I cannot wait for my birthday party | Excited |
| I miss my best friend and it makes me sad | Sad |
| How dare they treat me that way | Angry |
| Nothing interesting ever happens here | Bored |

---

## How to run (Windows)

```
cd D:\mood-app\moodsense-ai

python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt

python ml\train.py

uvicorn app.main:app --port 8000
```

Open **http://127.0.0.1:8000** in Chrome or Edge.

---

## API

```
POST /api/analyze
Content-Type: application/json

{ "text": "I cannot wait for my birthday" }
```

Response:
```json
{
  "id": 1,
  "mood": "Excited",
  "confidence": 0.47,
  "created_at": "2026-12-31T10:00:00"
}
```

The API returns `{"mood": "..."}` for every valid sentence. Empty text returns HTTP 400. The confidence value comes from the trained model's probability output — not a hardcoded number.

---

## The model

**Algorithm:** TF-IDF vectoriser → Logistic Regression

**Features:**
- Word unigrams and bigrams (English stop words removed)
- Character 2–5 grams inside words (`char_wb`) — connects *bored* / *boring*, *cry* / *cried*

Both feature sets are combined in a feature union before the classifier.

**Why logistic regression:** Fast, explainable, and suited to a small labelled dataset. Its output is a probability per class, which is what the confidence value shows on the page.

**Why character n-grams:** Word-only features reached ~43% cross-validation accuracy on this dataset. Adding character n-grams raised it to ~83%, because the model can generalise across word forms it has never seen.

---

## Data

File: `ml/mood_data.csv`

| Mood | Sentences |
|---|---|
| Happy | 57 |
| Excited | 53 |
| Sad | 60 |
| Angry | 60 |
| Bored | 59 |
| **Total** | **289** |

The dataset includes the original curated examples **plus 15 student-written sentences** (added by classmates as required by the assignment). Training and serving are separated: `ml/train.py` creates `ml/mood_model.joblib`; the API server only loads the saved bundle.

---

## Model evaluation (held-out 20% split, 58 sentences)

| Metric | Value |
|---|---|
| Accuracy | **0.8448** |
| Precision (weighted) | 0.8524 |
| Recall (weighted) | 0.8448 |
| F1-score (weighted) | 0.8471 |

Confusion matrix (rows = true, columns = predicted):

```
           Angry   Bored  Excited   Happy     Sad
Angry          9       0        0       1       2
Bored          0      10        0       0       2
Excited        0       0       11       0       0
Happy          0       0        0      10       1
Sad            2       1        0       0       9
```

Excited reached 100% F1 on the held-out set. Sad is the weakest class (it shares vocabulary with Happy). These are real numbers from a held-out split — the model was not evaluated on its own training data.

---

## Why the model answered that way

A sentence becomes a mood prediction in four steps:

1. **Split into features.** The text is chopped into word pairs ("cannot wait", "birthday party") and letter chunks ("birt", "irthd"). Each becomes a feature.

2. **Weight by TF-IDF.** Features that appear in this sentence and rarely elsewhere get high weight. Words like "the" that appear everywhere get almost none.

3. **Multiply by learned weights.** Each feature has a weight for each mood class, learned from the training sentences. High-weight Excited features ("cannot wait", "thrilled", "looking forward") push the Excited score up.

4. **Pick the highest probability.** Softmax turns the five scores into percentages. The highest one is the predicted mood and its percentage is the confidence shown on screen.

---

## Project structure

```
moodsense-ai/
├── app/              FastAPI backend
│   ├── main.py       Entry point, page routes
│   ├── routers/      API routes (auth, analyze, history, dashboard)
│   ├── models.py     SQLAlchemy ORM
│   ├── security.py   JWT + bcrypt
│   └── ...
├── ml/
│   ├── train.py      Training script
│   ├── mood_data.csv 289 labelled sentences
│   └── mood_model.joblib  Trained model bundle
├── static/           Frontend (HTML, CSS, JS)
├── tests/            Automated test suite
├── requirements.txt
└── Procfile          Railway deployment
```

---

## Done-when checklist

- [x] UI: sentence in, mood on screen, loading state, error state
- [x] API: `POST /analyze` returns `{"mood":"..."}` for valid text
- [x] Model: predicts labels for sentences it was never shown during training
- [x] Data: original examples + 15 student-written sentences
- [x] Demo: 5 new sentences ready, server running

---

## Limitations

- Negation is not modelled ("I am not happy" → predicted Happy)
- Sarcasm and mixed feelings fall outside the five classes
- Confidence can be modest (30–50%) when several moods compete — ranking is usually still correct

---

## Production deployment

Deployed on Railway: **https://web-production-fb409446.up.railway.app**

The production server uses PostgreSQL (Railway managed database) instead of SQLite. The JWT secret and database URL are set as environment variables — never committed to the repository.
