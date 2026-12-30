"""SQLite engine, sessions, migrations and dependency."""

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import get_settings

settings = get_settings()
connect_args = {"check_same_thread": False} if settings.db_url.startswith("sqlite") else {}
engine = create_engine(settings.db_url, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False, future=True)
Base = declarative_base()


def init_db() -> None:
    """Create tables and apply idempotent in-place migrations (including v1→v2)."""
    from app.models import MoodAnalysis, User, UserSettings  # noqa: F401

    inspector = inspect(engine)
    tables = set(inspector.get_table_names())

    # v1 used a table named `analyses`; migrate it to `mood_analysis` first.
    if "analyses" in tables:
        with engine.begin() as conn:
            if "mood_analysis" not in tables:
                conn.execute(text("ALTER TABLE analyses RENAME TO mood_analysis"))
            else:
                conn.execute(text(
                    "INSERT OR IGNORE INTO mood_analysis "
                    "(user_id, input_text, primary_emotion, confidence, feedback, created_at) "
                    "SELECT user_id, input_text, predicted_mood, confidence, feedback, created_at FROM analyses"
                ))
                conn.execute(text("DROP TABLE analyses"))

    # v1 users table had a NOT NULL `theme` column without a Python default.
    # Rebuild it with the v2 schema while preserving existing accounts.
    if "users" in tables:
        user_cols = {c["name"]: c for c in inspector.get_columns("users")}
        if "theme" in user_cols and not user_cols["theme"]["nullable"]:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE users RENAME TO users_legacy"))
                conn.execute(text(
                    "CREATE TABLE users ("
                    "id INTEGER NOT NULL PRIMARY KEY, "
                    "full_name VARCHAR(120) NOT NULL, "
                    "username VARCHAR(40), "
                    "email VARCHAR(255) NOT NULL, "
                    "password_hash VARCHAR(255) NOT NULL, "
                    "password_version INTEGER DEFAULT 0 NOT NULL, "
                    "created_at DATETIME NOT NULL)"
                ))
                conn.execute(text(
                    "INSERT INTO users (id, full_name, username, email, password_hash, password_version, created_at) "
                    "SELECT id, full_name, NULL, email, password_hash, 0, created_at FROM users_legacy"
                ))
                conn.execute(text("DROP TABLE users_legacy"))
            inspector = inspect(engine)

    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)

    def add_column(table: str, column: str, definition: str) -> None:
        if table in inspector.get_table_names():
            existing = {c["name"] for c in inspector.get_columns(table)}
            if column not in existing:
                with engine.begin() as conn:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {definition}"))

    add_column("users", "username", "VARCHAR(40)")
    add_column("users", "password_version", "INTEGER DEFAULT 0 NOT NULL")
    add_column("mood_analysis", "secondary_emotion", "VARCHAR(40)")
    add_column("mood_analysis", "intensity", "VARCHAR(12) DEFAULT 'Medium'")
    add_column("mood_analysis", "emotion_probabilities", "TEXT DEFAULT '{}'")
    add_column("mood_analysis", "explanation", "TEXT DEFAULT ''")
    add_column("mood_analysis", "keywords", "TEXT DEFAULT '[]'")
    add_column("mood_analysis", "suggestions", "TEXT DEFAULT '[]'")
    add_column("mood_analysis", "saved", "BOOLEAN DEFAULT 0 NOT NULL")
    add_column("mood_analysis", "uncertainty_warning", "BOOLEAN DEFAULT 0 NOT NULL")
    add_column("mood_analysis", "model_name", "VARCHAR(120) DEFAULT 'local'")

    with engine.begin() as conn:
        # Backfill legacy primary_emotion from predicted_mood if needed.
        ma_cols = {c["name"] for c in inspect(engine).get_columns("mood_analysis")}
        if "predicted_mood" in ma_cols and "primary_emotion" in ma_cols:
            conn.execute(text(
                "UPDATE mood_analysis SET primary_emotion = predicted_mood "
                "WHERE primary_emotion IS NULL OR primary_emotion = ''"
            ))
        rows = conn.execute(text("SELECT id, email, username FROM users")).fetchall()
        for uid, email, uname in rows:
            if not uname:
                base = (email or f"user{uid}").split("@")[0].lower().replace(".", "_")[:32]
                conn.execute(text("UPDATE users SET username = :u WHERE id = :id"), {"u": f"{base}_{uid}", "id": uid})
        conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_username ON users (username)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS ix_mood_analysis_user_created ON mood_analysis (user_id, created_at)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS ix_mood_analysis_user_emotion ON mood_analysis (user_id, primary_emotion)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS ix_mood_analysis_user_saved ON mood_analysis (user_id, saved)"))
        conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_user_settings_user_id ON user_settings (user_id)"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
