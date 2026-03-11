import os

OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "gemma3:27b")
DIFF_THRESHOLD = 30
MORPH_KERNEL_SIZE = 7
DILATE_ITERATIONS = 3
CLOSE_ITERATIONS = 3
IGNORE_TOP_PX = 100

DB_CONFIG = {
    "dbname": os.environ.get("DB_NAME", "25SE09"),
    "user": os.environ.get("DB_USER", "postgres"),
    "password": os.environ.get("DB_PASS"),
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": os.environ.get("DB_PORT", "5432")
}