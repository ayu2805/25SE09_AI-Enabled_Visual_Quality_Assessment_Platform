import logging
import mysql.connector
from mysql.connector import errorcode
from contextlib import contextmanager
from config import DB_CONFIG

logger = logging.getLogger(__name__)

def get_db(**overrides):
    config = {**DB_CONFIG, **overrides}
    return mysql.connector.connect(**config)

@contextmanager
def db_connection(**overrides):
    conn = get_db(**overrides)
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    config_no_db = DB_CONFIG.copy()
    dbname = config_no_db.pop('database', '25SE09')
    
    try:
        with mysql.connector.connect(**config_no_db) as conn:
            cur = conn.cursor()
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{dbname}`")
            cur.close()
    except mysql.connector.Error as err:
        logger.warning(f"Database creation failed: {err}")

    try:
        with db_connection() as conn:
            cur = conn.cursor()
            # MySQL uses AUTO_INCREMENT instead of SERIAL, and LONGBLOB instead of BYTEA
            cur.execute("""
                CREATE TABLE IF NOT EXISTS maestro_flows (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS screenshots (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    package TEXT,
                    version TEXT,
                    image_hash TEXT,
                    image_data LONGBLOB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS comparison_reports (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    package TEXT,
                    v1 TEXT,
                    v2 TEXT,
                    report_text TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS comparison_artifacts (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    report_id INT,
                    image_name TEXT,
                    image_data LONGBLOB,
                    FOREIGN KEY (report_id) REFERENCES comparison_reports(id) ON DELETE CASCADE
                );
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS change_labels (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    report_id INT NOT NULL,
                    screen_number INT NOT NULL,
                    change_number INT NOT NULL,
                    change_text TEXT NOT NULL,
                    label VARCHAR(20) NOT NULL DEFAULT 'needs_review',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(report_id, screen_number, change_number),
                    FOREIGN KEY (report_id) REFERENCES comparison_reports(id) ON DELETE CASCADE
                );
            """)
            conn.commit()
            cur.close()
    except mysql.connector.Error as err:
        logger.error(f"Failed creating tables: {err}")