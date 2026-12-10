from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

SQLALCHEMY_DATABASE_URL = "sqlite:///./sql_app.db"
# SQLALCHEMY_DATABASE_URL = "postgresql://user:password@postgresserver/db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def migrate_sqlite():
    """Serialize startup upgrades, including for pre-manual-task SQLite files."""
    with engine.begin() as conn:
        conn.exec_driver_sql("BEGIN IMMEDIATE")
        Base.metadata.create_all(conn)
        columns = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(issue_assignments)")}
        if "is_manual" not in columns:
            conn.exec_driver_sql("ALTER TABLE issue_assignments ADD COLUMN is_manual BOOLEAN DEFAULT 0")
        if "parent_issue_id" not in columns:
            conn.exec_driver_sql("ALTER TABLE issue_assignments ADD COLUMN parent_issue_id INTEGER")
