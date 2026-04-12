import os

OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "ministral-3:14b-cloud")
DIFF_THRESHOLD = 30
MORPH_KERNEL_SIZE = 7
DILATE_ITERATIONS = 3
CLOSE_ITERATIONS = 3
IGNORE_TOP_PX = 100

DB_CONFIG = {
    "database": os.environ.get("DB_NAME", "25SE09"),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASS", ""),
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", "3306"))
}