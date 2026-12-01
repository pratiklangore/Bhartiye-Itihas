"""Application configuration loaded from environment variables and optional .env file."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BASE_DIR, ".env"))
except ImportError:
    pass


def _int_env(name, default):
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


SECRET_KEY = os.environ.get("SECRET_KEY", "").strip()

DB_ENGINE = os.environ.get("DB_ENGINE", "mysql").strip().lower()  # "mysql" or "sqlite"
DB_HOST = os.environ.get("DB_HOST", "127.0.0.1").strip()
DB_NAME = os.environ.get("DB_NAME", "bhartiye_itihas_v2").strip()
DB_USER = os.environ.get("DB_USER", "root").strip()
DB_PASS = os.environ.get("DB_PASS", "")
DB_PORT = _int_env("DB_PORT", 3306)

_raw_sqlite = os.environ.get("SQLITE_PATH", "").strip()
if _raw_sqlite:
    SQLITE_PATH = _raw_sqlite if os.path.isabs(_raw_sqlite) else os.path.join(BASE_DIR, _raw_sqlite)
else:
    SQLITE_PATH = os.path.join(BASE_DIR, "bhartiye.sqlite3")

UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
AUDIO_UPLOAD_DIR = os.path.join(UPLOAD_DIR, "audio")

MAX_CONTENT_LENGTH = 20 * 1024 * 1024  # 20 MB request ceiling
MAX_IMAGE_BYTES = 5 * 1024 * 1024      # 5 MB per image
MAX_AUDIO_BYTES = 15 * 1024 * 1024     # 15 MB per audio clip

ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "").strip().lower()
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
ADMIN_NAME = os.environ.get("ADMIN_NAME", "Admin").strip() or "Admin"

FLASK_HOST = os.environ.get("FLASK_HOST", "127.0.0.1").strip()
FLASK_PORT = _int_env("FLASK_PORT", 5000)
FLASK_DEBUG = os.environ.get("FLASK_DEBUG", "1").strip().lower() in ("1", "true", "yes", "on")
