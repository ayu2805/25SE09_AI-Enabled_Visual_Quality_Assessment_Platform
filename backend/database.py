import logging
import psycopg2
import psycopg2.errors
from contextlib import contextmanager
from config import DB_CONFIG

logger = logging.getLogger(__name__)

def get_db(**overrides):
    config = {**DB_CONFIG, **overrides}
    return psycopg2.connect(**config)

@contextmanager
def db_connection(**overrides):
    conn = get_db(**overrides)
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    try:
        with db_connection(dbname="postgres") as conn:
            conn.autocommit = True
            cur = conn.cursor()
            cur.execute(f"CREATE DATABASE \"{DB_CONFIG['dbname']}\"")
            cur.close()
    except psycopg2.errors.DuplicateDatabase:
        logger.info("Database already exists")
    except psycopg2.Error as e:
        logger.warning("Database creation skipped: %s", e)

    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS maestro_flows (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS screenshots (
                id SERIAL PRIMARY KEY,
                package TEXT,
                version TEXT,
                image_hash TEXT,
                image_data BYTEA,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS comparison_reports (
                id SERIAL PRIMARY KEY,
                package TEXT,
                v1 TEXT,
                v2 TEXT,
                report_text TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS comparison_artifacts (
                id SERIAL PRIMARY KEY,
                report_id INTEGER REFERENCES comparison_reports(id),
                image_name TEXT,
                image_data BYTEA
            );
            CREATE TABLE IF NOT EXISTS change_labels (
                id SERIAL PRIMARY KEY,
                report_id INTEGER NOT NULL REFERENCES comparison_reports(id) ON DELETE CASCADE,
                screen_number INTEGER NOT NULL,
                change_number INTEGER NOT NULL,
                change_text TEXT NOT NULL,
                label VARCHAR(20) NOT NULL DEFAULT 'needs_review',
                created_at TIMESTAMP DEFAULT NOW(),
                UNIQUE(report_id, screen_number, change_number)
            );
        """)
        conn.commit()