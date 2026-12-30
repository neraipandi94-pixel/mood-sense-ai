"""Create a labelled demo account and seed real model analyses for exploration.

Run from moodsense-ai/backend:
  ..\venv\Scripts\python.exe seed_demo.py
"""

from app.ai.emotion_model import get_engine
from app.database import SessionLocal, init_db
from app.models import User, UserSettings
from app.security.passwords import hash_password
from app.services.analysis_service import analyze_and_store

DEMO_EMAIL = "demo@moodsense.ai"
DEMO_USERNAME = "demo"
DEMO_PASSWORD = "DemoPass123"

SENTENCES = [
    "I am extremely happy today.",
    "I lost something very important to me.",
    "I am angry about what happened.",
    "I am afraid of tomorrow.",
    "Wow, this is unbelievable!",
    "I love spending time with my family.",
    "Today was an ordinary day.",
    "I feel completely exhausted and bored.",
    "I worked very hard for this project, and finally I achieved my dream!",
    "I cannot wait for my birthday next week.",
    "I am worried about the presentation tomorrow.",
    "The meeting notes were circulated by email.",
]


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == DEMO_EMAIL).first()
        if user is None:
            user = User(
                full_name="MoodSense Demo",
                username=DEMO_USERNAME,
                email=DEMO_EMAIL,
                password_hash=hash_password(DEMO_PASSWORD),
            )
            db.add(user)
            db.flush()
            db.add(UserSettings(user_id=user.id, theme="dark"))
            db.commit()
            db.refresh(user)
            print(f"Created demo user: {DEMO_EMAIL} / {DEMO_PASSWORD} (username: {DEMO_USERNAME})")
        else:
            print(f"Demo user already exists: {DEMO_EMAIL}")

        engine = get_engine()
        engine.load()
        print(f"AI engine: {engine.backend} / {engine.model_name}")

        existing = db.query(User).filter(User.id == user.id).first()
        from app.models import MoodAnalysis

        count = db.query(MoodAnalysis).filter(MoodAnalysis.user_id == user.id).count()
        for text in SENTENCES:
            if db.query(MoodAnalysis).filter(MoodAnalysis.user_id == user.id, MoodAnalysis.input_text == text).first():
                continue
            record = analyze_and_store(text, user, db)
            print(f"  seeded #{record.id}: {record.primary_emotion} ({record.confidence:.2%}) <- {text[:52]}")
        print(f"Total analyses for demo user: {db.query(MoodAnalysis).filter(MoodAnalysis.user_id == user.id).count()}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
