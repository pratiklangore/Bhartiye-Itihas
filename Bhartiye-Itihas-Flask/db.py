"""Database layer supporting MySQL (XAMPP/MariaDB) and SQLite with safe migrations."""
import os
import config


class DatabaseConnectionError(RuntimeError):
    """Raised when the configured database cannot be reached."""


def _connect():
    if config.DB_ENGINE == "sqlite":
        import sqlite3
        db_dir = os.path.dirname(config.SQLITE_PATH)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        con = sqlite3.connect(config.SQLITE_PATH)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys=ON")
        return con
    try:
        import pymysql
        return pymysql.connect(
            host=config.DB_HOST,
            port=config.DB_PORT,
            user=config.DB_USER,
            password=config.DB_PASS,
            database=config.DB_NAME,
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True,
            connect_timeout=5,
        )
    except Exception as exc:
        raise DatabaseConnectionError(
            f"Could not connect to MySQL at {config.DB_HOST}:{config.DB_PORT}/{config.DB_NAME}: {exc}"
        ) from exc


def db():
    from flask import g
    if "db" not in g:
        g.db = _connect()
    return g.db


def close_db(_exc=None):
    from flask import g
    con = g.pop("db", None)
    if con is not None:
        con.close()


def _run(sql, args=()):
    con = db()
    if config.DB_ENGINE == "sqlite":
        cur = con.execute(sql.replace("%s", "?"), tuple(args))
        con.commit()
        return cur
    cur = con.cursor()
    cur.execute(sql, tuple(args))
    return cur


def _row(r):
    return dict(r) if r is not None else None


def qall(sql, args=()):
    cur = _run(sql, args)
    return [_row(r) for r in cur.fetchall()]


def qone(sql, args=()):
    cur = _run(sql, args)
    return _row(cur.fetchone())


def qval(sql, args=()):
    r = qone(sql, args)
    return list(r.values())[0] if r else None


def qexec(sql, args=()):
    """INSERT / UPDATE / DELETE. Returns the last inserted id."""
    cur = _run(sql, args)
    return cur.lastrowid


def upsert_setting(k, v):
    if config.DB_ENGINE == "sqlite":
        qexec("INSERT OR REPLACE INTO settings (k,v) VALUES (%s,%s)", [k, v])
    else:
        qexec("INSERT INTO settings (k,v) VALUES (%s,%s) ON DUPLICATE KEY UPDATE v=VALUES(v)", [k, v])


def upsert_progress(user_id, story_id, scene_index, completed=0):
    if config.DB_ENGINE == "sqlite":
        qexec(
            "INSERT INTO progress (user_id,story_id,scene_index,completed,updated_at) "
            "VALUES (%s,%s,%s,%s,CURRENT_TIMESTAMP) "
            "ON CONFLICT(user_id,story_id) DO UPDATE SET scene_index=excluded.scene_index, "
            "completed=MAX(progress.completed, excluded.completed), updated_at=CURRENT_TIMESTAMP",
            [user_id, story_id, scene_index, completed],
        )
    else:
        qexec(
            "INSERT INTO progress (user_id,story_id,scene_index,completed) VALUES (%s,%s,%s,%s) "
            "ON DUPLICATE KEY UPDATE scene_index=VALUES(scene_index), "
            "completed=GREATEST(completed, VALUES(completed)), updated_at=CURRENT_TIMESTAMP",
            [user_id, story_id, scene_index, completed],
        )


_SQLITE_SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,email TEXT NOT NULL UNIQUE,password TEXT NOT NULL,role TEXT NOT NULL DEFAULT 'user',blocked INTEGER NOT NULL DEFAULT 0,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,slug TEXT NOT NULL UNIQUE,description TEXT,heading TEXT,name_hi TEXT,description_en TEXT,description_hi TEXT,image TEXT,icon TEXT,sort_order INTEGER NOT NULL DEFAULT 0,is_published INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS periods(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL UNIQUE,sort_order INTEGER NOT NULL DEFAULT 0,slug TEXT,name_hi TEXT,time_range TEXT,description_en TEXT,description_hi TEXT,theme_color TEXT,is_published INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS place_types(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL UNIQUE,slug TEXT,name_hi TEXT,icon TEXT);
CREATE TABLE IF NOT EXISTS stories(id INTEGER PRIMARY KEY AUTOINCREMENT,category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,title TEXT NOT NULL,summary TEXT,content TEXT,image TEXT DEFAULT NULL,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,heading TEXT,title_hi TEXT,summary_en TEXT,summary_hi TEXT,content_hi TEXT,period_id INTEGER,timeline_order INTEGER NOT NULL DEFAULT 0,year_label TEXT,audio_url_en TEXT,audio_url_hi TEXT,audio_settings_json TEXT,sources_json TEXT,uncertainty_note TEXT,is_featured INTEGER NOT NULL DEFAULT 0,is_published INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS story_chapters(id INTEGER PRIMARY KEY AUTOINCREMENT,story_id INTEGER NOT NULL REFERENCES stories(id) ON DELETE CASCADE,chapter_order INTEGER NOT NULL DEFAULT 1,title_en TEXT NOT NULL,title_hi TEXT,content_en TEXT,content_hi TEXT,event_date_label TEXT,place_id INTEGER,image TEXT,audio_url_en TEXT,audio_url_hi TEXT,duration_sec INTEGER NOT NULL DEFAULT 0,cues_json TEXT,sources_json TEXT,uncertainty_note TEXT);
CREATE TABLE IF NOT EXISTS characters(id INTEGER PRIMARY KEY AUTOINCREMENT,category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,name TEXT NOT NULL,title TEXT,intro TEXT,background TEXT,personality TEXT,image TEXT DEFAULT NULL,persona_prompt TEXT,voice_pitch REAL NOT NULL DEFAULT 1.0,voice_rate REAL NOT NULL DEFAULT 1.0,heading TEXT,name_hi TEXT,title_hi TEXT,intro_en TEXT,intro_hi TEXT,background_en TEXT,background_hi TEXT,personality_en TEXT,personality_hi TEXT,period_id INTEGER,era_label TEXT,birth_year TEXT,death_year TEXT,silhouette_hint TEXT,sources_json TEXT,uncertainty_note TEXT,is_published INTEGER NOT NULL DEFAULT 1,sort_order INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS places(id INTEGER PRIMARY KEY AUTOINCREMENT,category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,name TEXT NOT NULL,location TEXT,description TEXT,image TEXT DEFAULT NULL,period_id INTEGER,type_id INTEGER,heading TEXT,name_hi TEXT,location_hi TEXT,description_en TEXT,description_hi TEXT,lat REAL,lng REAL,coord_precision TEXT NOT NULL DEFAULT 'exact',sources_json TEXT,uncertainty_note TEXT,related_character_ids TEXT,related_story_ids TEXT,is_published INTEGER NOT NULL DEFAULT 1,sort_order INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS media_assets(id INTEGER PRIMARY KEY AUTOINCREMENT,entity_type TEXT NOT NULL DEFAULT 'general',entity_id INTEGER DEFAULT 0,file_path TEXT,external_url TEXT,title TEXT,alt_text TEXT,caption_en TEXT,caption_hi TEXT,attribution TEXT,source_name TEXT,source_url TEXT,license_name TEXT,license_url TEXT,usage_notes TEXT,sort_order INTEGER NOT NULL DEFAULT 0,is_primary INTEGER NOT NULL DEFAULT 0,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS journeys(id INTEGER PRIMARY KEY AUTOINCREMENT,title_en TEXT NOT NULL,title_hi TEXT,slug TEXT,category_id INTEGER,period_id INTEGER,story_id INTEGER,description_en TEXT,description_hi TEXT,uncertainty_note TEXT,sources_json TEXT,is_published INTEGER NOT NULL DEFAULT 1,sort_order INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS journey_stops(id INTEGER PRIMARY KEY AUTOINCREMENT,journey_id INTEGER NOT NULL REFERENCES journeys(id) ON DELETE CASCADE,stop_order INTEGER NOT NULL DEFAULT 1,place_id INTEGER NOT NULL,title_en TEXT,title_hi TEXT,notes_en TEXT,notes_hi TEXT,character_ids TEXT,is_uncertain INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS timeline_events(id INTEGER PRIMARY KEY AUTOINCREMENT,period_id INTEGER,category_id INTEGER,event_order INTEGER NOT NULL DEFAULT 1,year_label TEXT,title_en TEXT NOT NULL,title_hi TEXT,event_type TEXT NOT NULL DEFAULT 'event',summary_en TEXT,summary_hi TEXT,story_id INTEGER,character_id INTEGER,place_id INTEGER,is_uncertain INTEGER NOT NULL DEFAULT 0,uncertainty_note TEXT,sources_json TEXT,is_published INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS monument_parts(id INTEGER PRIMARY KEY AUTOINCREMENT,place_id INTEGER NOT NULL REFERENCES places(id) ON DELETE CASCADE,media_id INTEGER,part_name_en TEXT NOT NULL,part_name_hi TEXT,x_pct REAL NOT NULL DEFAULT 50,y_pct REAL NOT NULL DEFAULT 50,description_en TEXT,description_hi TEXT,period_note TEXT,source_url TEXT,sort_order INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS artifacts(id INTEGER PRIMARY KEY AUTOINCREMENT,title_en TEXT NOT NULL,title_hi TEXT,artifact_type TEXT NOT NULL DEFAULT 'coin',period_id INTEGER,category_id INTEGER,place_id INTEGER,character_id INTEGER,material TEXT,dating_label TEXT,description_en TEXT,description_hi TEXT,image TEXT,model_style TEXT DEFAULT 'coin',museum_or_archive TEXT,source_url TEXT,license_note TEXT,is_uncertain INTEGER NOT NULL DEFAULT 0,uncertainty_note TEXT,is_published INTEGER NOT NULL DEFAULT 1,sort_order INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS dynasty_nodes(id INTEGER PRIMARY KEY AUTOINCREMENT,tree_group TEXT NOT NULL DEFAULT 'Swarajya (Bhosale)',name_en TEXT NOT NULL,name_hi TEXT,title_en TEXT,title_hi TEXT,reign_label TEXT,parent_id INTEGER,character_id INTEGER,category_id INTEGER,period_id INTEGER,bio_en TEXT,bio_hi TEXT,sort_order INTEGER NOT NULL DEFAULT 0,is_uncertain INTEGER NOT NULL DEFAULT 0,is_published INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS quiz(id INTEGER PRIMARY KEY AUTOINCREMENT,category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,question TEXT NOT NULL,a TEXT NOT NULL,b TEXT NOT NULL,c TEXT NOT NULL,d TEXT NOT NULL,answer TEXT NOT NULL,question_hi TEXT,explanation_en TEXT,explanation_hi TEXT,is_published INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS progress(user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,story_id INTEGER NOT NULL REFERENCES stories(id) ON DELETE CASCADE,scene_index INTEGER NOT NULL DEFAULT 0,completed INTEGER NOT NULL DEFAULT 0,updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(user_id,story_id));
CREATE TABLE IF NOT EXISTS quiz_completions(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,guest_token TEXT,category_id INTEGER NOT NULL,score INTEGER NOT NULL DEFAULT 0,total INTEGER NOT NULL DEFAULT 0,completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS saved_collections(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,guest_token TEXT,collection_type TEXT NOT NULL DEFAULT 'read_later',entity_type TEXT NOT NULL,entity_id INTEGER NOT NULL,note TEXT,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS feedback_reports(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,page_url TEXT,entity_type TEXT,entity_id INTEGER,issue_type TEXT NOT NULL DEFAULT 'wrong_detail',message TEXT NOT NULL,reporter_name TEXT,reporter_email TEXT,status TEXT NOT NULL DEFAULT 'open',admin_notes TEXT,created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT);
"""

# Column migrations applied idempotently to both existing MySQL and SQLite databases.
_COLUMN_MIGRATIONS = {
    "categories": [
        ("heading", "VARCHAR(180) DEFAULT NULL", "TEXT"),
        ("name_hi", "VARCHAR(160) DEFAULT NULL", "TEXT"),
        ("description_en", "TEXT", "TEXT"),
        ("description_hi", "TEXT", "TEXT"),
        ("image", "VARCHAR(255) DEFAULT NULL", "TEXT"),
        ("icon", "VARCHAR(60) DEFAULT NULL", "TEXT"),
        ("sort_order", "INT NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
        ("is_published", "TINYINT(1) NOT NULL DEFAULT 1", "INTEGER NOT NULL DEFAULT 1"),
    ],
    "periods": [
        ("slug", "VARCHAR(100) DEFAULT NULL", "TEXT"),
        ("name_hi", "VARCHAR(160) DEFAULT NULL", "TEXT"),
        ("time_range", "VARCHAR(120) DEFAULT NULL", "TEXT"),
        ("description_en", "TEXT", "TEXT"),
        ("description_hi", "TEXT", "TEXT"),
        ("theme_color", "VARCHAR(32) DEFAULT NULL", "TEXT"),
        ("is_published", "TINYINT(1) NOT NULL DEFAULT 1", "INTEGER NOT NULL DEFAULT 1"),
    ],
    "place_types": [
        ("slug", "VARCHAR(80) DEFAULT NULL", "TEXT"),
        ("name_hi", "VARCHAR(120) DEFAULT NULL", "TEXT"),
        ("icon", "VARCHAR(40) DEFAULT NULL", "TEXT"),
    ],
    "stories": [
        ("heading", "VARCHAR(220) DEFAULT NULL", "TEXT"),
        ("title_hi", "VARCHAR(220) DEFAULT NULL", "TEXT"),
        ("summary_en", "TEXT", "TEXT"),
        ("summary_hi", "TEXT", "TEXT"),
        ("content_hi", "MEDIUMTEXT", "TEXT"),
        ("period_id", "INT DEFAULT NULL", "INTEGER"),
        ("timeline_order", "INT NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
        ("year_label", "VARCHAR(120) DEFAULT NULL", "TEXT"),
        ("audio_url_en", "VARCHAR(255) DEFAULT NULL", "TEXT"),
        ("audio_url_hi", "VARCHAR(255) DEFAULT NULL", "TEXT"),
        ("audio_settings_json", "TEXT", "TEXT"),
        ("sources_json", "MEDIUMTEXT", "TEXT"),
        ("uncertainty_note", "TEXT", "TEXT"),
        ("is_featured", "TINYINT(1) NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
        ("is_published", "TINYINT(1) NOT NULL DEFAULT 1", "INTEGER NOT NULL DEFAULT 1"),
    ],
    "characters": [
        ("persona_prompt", "TEXT", "TEXT"),
        ("voice_pitch", "DECIMAL(3,2) NOT NULL DEFAULT 1.00", "REAL NOT NULL DEFAULT 1.0"),
        ("voice_rate", "DECIMAL(3,2) NOT NULL DEFAULT 1.00", "REAL NOT NULL DEFAULT 1.0"),
        ("heading", "VARCHAR(200) DEFAULT NULL", "TEXT"),
        ("name_hi", "VARCHAR(180) DEFAULT NULL", "TEXT"),
        ("title_hi", "VARCHAR(220) DEFAULT NULL", "TEXT"),
        ("intro_en", "TEXT", "TEXT"),
        ("intro_hi", "TEXT", "TEXT"),
        ("background_en", "MEDIUMTEXT", "TEXT"),
        ("background_hi", "MEDIUMTEXT", "TEXT"),
        ("personality_en", "TEXT", "TEXT"),
        ("personality_hi", "TEXT", "TEXT"),
        ("period_id", "INT DEFAULT NULL", "INTEGER"),
        ("era_label", "VARCHAR(120) DEFAULT NULL", "TEXT"),
        ("birth_year", "VARCHAR(80) DEFAULT NULL", "TEXT"),
        ("death_year", "VARCHAR(80) DEFAULT NULL", "TEXT"),
        ("silhouette_hint", "VARCHAR(200) DEFAULT NULL", "TEXT"),
        ("sources_json", "MEDIUMTEXT", "TEXT"),
        ("uncertainty_note", "TEXT", "TEXT"),
        ("is_published", "TINYINT(1) NOT NULL DEFAULT 1", "INTEGER NOT NULL DEFAULT 1"),
        ("sort_order", "INT NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
    ],
    "places": [
        ("period_id", "INT DEFAULT NULL", "INTEGER"),
        ("type_id", "INT DEFAULT NULL", "INTEGER"),
        ("heading", "VARCHAR(200) DEFAULT NULL", "TEXT"),
        ("name_hi", "VARCHAR(180) DEFAULT NULL", "TEXT"),
        ("location_hi", "VARCHAR(200) DEFAULT NULL", "TEXT"),
        ("description_en", "MEDIUMTEXT", "TEXT"),
        ("description_hi", "MEDIUMTEXT", "TEXT"),
        ("lat", "DOUBLE DEFAULT NULL", "REAL"),
        ("lng", "DOUBLE DEFAULT NULL", "REAL"),
        ("coord_precision", "VARCHAR(40) NOT NULL DEFAULT 'exact'", "TEXT NOT NULL DEFAULT 'exact'"),
        ("sources_json", "MEDIUMTEXT", "TEXT"),
        ("uncertainty_note", "TEXT", "TEXT"),
        ("related_character_ids", "VARCHAR(255) DEFAULT NULL", "TEXT"),
        ("related_story_ids", "VARCHAR(255) DEFAULT NULL", "TEXT"),
        ("is_published", "TINYINT(1) NOT NULL DEFAULT 1", "INTEGER NOT NULL DEFAULT 1"),
        ("sort_order", "INT NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
    ],
    "quiz": [
        ("question_hi", "TEXT", "TEXT"),
        ("explanation_en", "TEXT", "TEXT"),
        ("explanation_hi", "TEXT", "TEXT"),
        ("is_published", "TINYINT(1) NOT NULL DEFAULT 1", "INTEGER NOT NULL DEFAULT 1"),
    ],
    "progress": [
        ("completed", "TINYINT(1) NOT NULL DEFAULT 0", "INTEGER NOT NULL DEFAULT 0"),
    ],
}


def init_schema():
    """Create all tables and safely migrate existing columns without losing data."""
    if config.DB_ENGINE == "sqlite":
        import sqlite3
        db_dir = os.path.dirname(config.SQLITE_PATH)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        con = sqlite3.connect(config.SQLITE_PATH)
        con.executescript(_SQLITE_SCHEMA)
        for table, cols in _COLUMN_MIGRATIONS.items():
            existing = {r[1] for r in con.execute(f"PRAGMA table_info({table})").fetchall()}
            for col_name, _mysql_def, sqlite_def in cols:
                if col_name not in existing:
                    con.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {sqlite_def}")
        con.commit()
        con.close()
        return

    import pymysql
    con = pymysql.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        user=config.DB_USER,
        password=config.DB_PASS,
        charset="utf8mb4",
        autocommit=True,
        connect_timeout=5,
    )
    cur = con.cursor()
    cur.execute("CREATE DATABASE IF NOT EXISTS `%s` CHARACTER SET utf8mb4" % config.DB_NAME)
    cur.execute("USE `%s`" % config.DB_NAME)
    with open(os.path.join(config.BASE_DIR, "db_schema.sql"), encoding="utf8") as f:
        for stmt in f.read().split(";"):
            if stmt.strip():
                cur.execute(stmt)

    # Also ensure legacy column widths are adequate and missing columns are added.
    for table, cols in _COLUMN_MIGRATIONS.items():
        cur.execute(
            "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s",
            (config.DB_NAME, table),
        )
        existing = {r[0] for r in cur.fetchall()}
        for col_name, mysql_def, _sqlite_def in cols:
            if col_name not in existing:
                cur.execute(f"ALTER TABLE `{table}` ADD COLUMN `{col_name}` {mysql_def}")
    con.close()
