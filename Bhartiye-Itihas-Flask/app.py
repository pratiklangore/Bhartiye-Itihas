"""Bhartiye Itihas - Flask application."""
import json
import os
import re
import secrets
from flask import (
    Flask,
    abort,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
import config
import db as dbm
from db import DatabaseConnectionError, qall, qexec, qone, qval, upsert_progress
from admin_routes import admin_bp
from helpers import (
    art,
    bilingual,
    cpic,
    csrf,
    csrf_ok,
    fdate,
    guest_token,
    hash_password,
    json_for_script,
    media_src,
    mins,
    need_login,
    nl2br,
    parse_id_list,
    parse_sources,
    php_round,
    pic,
    setting,
    split_scenes,
    trim_width,
    user,
    verify_password,
)
from seed_data import ensure_seed_data

app = Flask(__name__, static_folder="assets", static_url_path="/assets")
app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

if config.SECRET_KEY:
    app.secret_key = config.SECRET_KEY
else:
    _key_file = os.path.join(config.BASE_DIR, ".secret_key")
    if not os.path.exists(_key_file):
        with open(_key_file, "w", encoding="utf-8") as f:
            f.write(secrets.token_hex(32))
    with open(_key_file, encoding="utf-8") as f:
        app.secret_key = f.read().strip()

app.register_blueprint(admin_bp)
app.teardown_appcontext(dbm.close_db)
app.jinja_env.filters.update(
    nl2br=nl2br,
    fdate=fdate,
    trimw=trim_width,
    sources=parse_sources,
    msrc=media_src,
)


def _bootstrap_db():
    """Safely initialize/migrate schema and sync env-configured admin on first request."""
    if app.config.get("_BOOTSTRAPPED"):
        return
    try:
        dbm.init_schema()
        with app.app_context():
            ensure_seed_data()
            if config.ADMIN_EMAIL and config.ADMIN_PASSWORD and len(config.ADMIN_PASSWORD.encode("utf-8")) >= 8:
                from init_db import sync_admin_account
                sync_admin_account(config.ADMIN_EMAIL, config.ADMIN_PASSWORD, config.ADMIN_NAME)
        app.config["_BOOTSTRAPPED"] = True
    except DatabaseConnectionError:
        pass
    except Exception:
        pass


_bootstrap_db()


@app.errorhandler(DatabaseConnectionError)
def handle_db_error(exc):
    return render_template(
        "db_error.html",
        title="Database Connection Error",
        adm=False,
        active="",
        err_msg=str(exc),
        db_engine=config.DB_ENGINE,
    ), 503


@app.errorhandler(413)
def handle_too_large(_exc):
    return render_template(
        "notfound.html",
        title="File too large",
        adm=False,
        active="",
        heading="Uploaded file is too large",
        msg="Please upload images under 5 MB and audio clips under 15 MB.",
        back_url=request.referrer or url_for("index"),
        back_text="Go back",
    ), 413


@app.context_processor
def inject():
    return dict(
        art=art,
        pic=pic,
        cpic=cpic,
        mins=mins,
        setting=setting,
        bilingual=bilingual,
        media_src=media_src,
        parse_sources=parse_sources,
        site=setting("site_name", "Bhartiye Itihas"),
        tagline=setting("tagline", "Walk through the stories, heroes and places of Bharat."),
        u=user(),
        token=csrf(),
        lang=session.get("lang", "en"),
        low_motion=session.get("low_motion", False),
    )


def render(tpl, title, adm=False, active="", **kw):
    return render_template(tpl, title=title, adm=adm, active=active, **kw)


def _int(v, d=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return d


def _saved_keys():
    """Return set of 'collection_type:entity_type:entity_id' for the active learner."""
    u = user()
    gt = guest_token()
    if u:
        rows = qall("SELECT collection_type, entity_type, entity_id FROM saved_collections WHERE user_id=%s", [u["id"]])
    else:
        rows = qall("SELECT collection_type, entity_type, entity_id FROM saved_collections WHERE guest_token=%s", [gt])
    return {f"{r['collection_type']}:{r['entity_type']}:{r['entity_id']}" for r in rows}


def _entity_media(entity_type, entity_id, fallback_image=None, fallback_title=""):
    rows = qall(
        "SELECT * FROM media_assets WHERE entity_type=%s AND entity_id=%s ORDER BY is_primary DESC, sort_order, id",
        [entity_type, entity_id],
    )
    if not rows and fallback_image:
        rows = [{
            "id": 0,
            "file_path": fallback_image,
            "external_url": None,
            "title": fallback_title,
            "alt_text": fallback_title,
            "caption_en": fallback_title,
            "caption_hi": "",
            "attribution": "Project archive",
            "source_name": "",
            "source_url": "",
            "license_name": "Verify attribution in Admin Media",
            "license_url": "",
            "usage_notes": "",
        }]
    for r in rows:
        r["src"] = media_src(r.get("file_path") or r.get("external_url"))
    return rows


# ------------------------------------------------------------------ public routes
@app.route("/lang/<code_val>", methods=["POST", "GET"])
def set_lang(code_val):
    session["lang"] = "hi" if code_val == "hi" else "en"
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify({"ok": True, "lang": session["lang"]})
    return redirect(request.referrer or url_for("index"))


@app.route("/motion-toggle", methods=["POST"])
def toggle_motion():
    session["low_motion"] = not bool(session.get("low_motion"))
    return jsonify({"ok": True, "low_motion": session["low_motion"]})


@app.route("/")
def index():
    cats = qall(
        "SELECT c.*, (SELECT COUNT(*) FROM stories s WHERE s.category_id=c.id AND s.is_published=1) n "
        "FROM categories c WHERE c.is_published=1 ORDER BY c.sort_order, c.id"
    )
    feat_id = _int(setting("featured_story_id", "0"))
    featured = None
    if feat_id:
        featured = qone(
            "SELECT s.*, c.name cn, c.slug cslug, p.name period_name FROM stories s "
            "JOIN categories c ON c.id=s.category_id LEFT JOIN periods p ON p.id=s.period_id "
            "WHERE s.id=%s AND s.is_published=1",
            [feat_id],
        )
    if not featured:
        featured = qone(
            "SELECT s.*, c.name cn, c.slug cslug, p.name period_name FROM stories s "
            "JOIN categories c ON c.id=s.category_id LEFT JOIN periods p ON p.id=s.period_id "
            "WHERE s.is_published=1 ORDER BY s.is_featured DESC, s.timeline_order, s.id LIMIT 1"
        )
    fc_id = _int(setting("featured_character_id", "0"))
    featured_char = qone("SELECT ch.*, c.name cn FROM characters ch JOIN categories c ON c.id=ch.category_id WHERE ch.id=%s AND ch.is_published=1", [fc_id]) if fc_id else None
    fp_id = _int(setting("featured_place_id", "0"))
    featured_place = qone("SELECT pl.*, c.name cn FROM places pl JOIN categories c ON c.id=pl.category_id WHERE pl.id=%s AND pl.is_published=1", [fp_id]) if fp_id else None

    latest = qall(
        "SELECT s.*, c.name cn, p.name period_name FROM stories s "
        "JOIN categories c ON c.id=s.category_id LEFT JOIN periods p ON p.id=s.period_id "
        "WHERE s.is_published=1 ORDER BY s.timeline_order, s.id DESC LIMIT 6"
    )
    periods = qall("SELECT * FROM periods WHERE is_published=1 ORDER BY sort_order, id")
    artifacts = qall("SELECT * FROM artifacts WHERE is_published=1 ORDER BY sort_order, id LIMIT 4")
    cnt = {
        "stories": qval("SELECT COUNT(*) FROM stories WHERE is_published=1") or 0,
        "characters": qval("SELECT COUNT(*) FROM characters WHERE is_published=1") or 0,
        "places": qval("SELECT COUNT(*) FROM places WHERE is_published=1") or 0,
        "quiz": qval("SELECT COUNT(*) FROM quiz WHERE is_published=1") or 0,
    }
    return render(
        "index.html", "Home", active="index",
        cats=cats, featured=featured, featured_char=featured_char, featured_place=featured_place,
        latest=latest, periods=periods, artifacts=artifacts, cnt=cnt,
    )


@app.route("/stories")
def stories():
    cats = qall("SELECT * FROM categories WHERE is_published=1 ORDER BY sort_order, id")
    periods = qall("SELECT * FROM periods WHERE is_published=1 ORDER BY sort_order, id")
    slug = request.args.get("c", "").strip()
    period_slug = request.args.get("yug", "").strip()
    where = ["s.is_published=1"]
    args = []
    if slug:
        where.append("c.slug=%s"); args.append(slug)
    if period_slug:
        where.append("p.slug=%s"); args.append(period_slug)
    sql = (
        "SELECT s.*, c.name cn, c.slug cslug, p.name period_name, p.name_hi period_name_hi, p.slug period_slug, "
        "(SELECT COUNT(*) FROM story_chapters sc WHERE sc.story_id=s.id) chapter_count "
        "FROM stories s JOIN categories c ON c.id=s.category_id "
        "LEFT JOIN periods p ON p.id=s.period_id "
        "WHERE " + " AND ".join(where) + " ORDER BY COALESCE(p.sort_order, 99), s.timeline_order, s.id"
    )
    rows = qall(sql, args)
    return render(
        "stories.html", setting("stories_title", "Stories"), active="stories",
        cats=cats, periods=periods, rows=rows, selected_cat=slug, selected_period=period_slug,
        saved=_saved_keys(),
    )


@app.route("/story")
@app.route("/story/<int:story_id>")
def story(story_id=None):
    sid = story_id or _int(request.args.get("id"))
    s = qone(
        "SELECT s.*, c.name cn, c.name_hi cn_hi, c.slug, p.name period_name, p.name_hi period_name_hi, p.slug period_slug "
        "FROM stories s JOIN categories c ON c.id=s.category_id LEFT JOIN periods p ON p.id=s.period_id "
        "WHERE s.id=%s AND s.is_published=1",
        [sid],
    )
    if not s:
        return render(
            "notfound.html", "Not found", heading="Story not found",
            back_url=url_for("stories"), back_text="Back to all stories",
        ), 404

    chapters = qall(
        "SELECT sc.*, pl.name place_name, pl.name_hi place_name_hi, pl.lat, pl.lng "
        "FROM story_chapters sc LEFT JOIN places pl ON pl.id=sc.place_id "
        "WHERE sc.story_id=%s ORDER BY sc.chapter_order, sc.id",
        [s["id"]],
    )
    if not chapters:
        en_parts = split_scenes(s.get("content")) or ["This story has no text yet."]
        hi_parts = split_scenes(s.get("content_hi"))
        chapters = [
            {
                "id": idx + 1,
                "chapter_order": idx + 1,
                "title_en": f"Chapter {idx + 1}",
                "title_hi": f"अध्याय {idx + 1}",
                "content_en": text,
                "content_hi": hi_parts[idx] if idx < len(hi_parts) else "",
                "event_date_label": s.get("year_label") or "",
                "place_id": None,
                "place_name": "",
                "place_name_hi": "",
                "image": None,
                "audio_url_en": s.get("audio_url_en"),
                "audio_url_hi": s.get("audio_url_hi"),
                "uncertainty_note": "",
            }
            for idx, text in enumerate(en_parts)
        ]

    # Build client payload for seamless Reading & Audio Mode + EN/HI switching without reload
    chapters_payload = []
    for ch in chapters:
        a_en = media_src(ch.get("audio_url_en") or s.get("audio_url_en") or "")
        a_hi = media_src(ch.get("audio_url_hi") or s.get("audio_url_hi") or "")
        chapters_payload.append({
            "id": ch["id"],
            "order": ch["chapter_order"],
            "title_en": ch.get("title_en") or f"Chapter {ch['chapter_order']}",
            "title_hi": ch.get("title_hi") or ch.get("title_en") or f"अध्याय {ch['chapter_order']}",
            "content_en": ch.get("content_en") or "",
            "content_hi": ch.get("content_hi") or "",
            "date_label": ch.get("event_date_label") or "",
            "place_id": ch.get("place_id"),
            "place_name": ch.get("place_name") or "",
            "place_name_hi": ch.get("place_name_hi") or "",
            "image": media_src(ch.get("image")) if ch.get("image") else "",
            "audio_en": a_en,
            "audio_hi": a_hi,
            "uncertainty_note": ch.get("uncertainty_note") or "",
        })

    u = user()
    start = 0
    is_completed = False
    if u:
        r = qone("SELECT scene_index, completed FROM progress WHERE user_id=%s AND story_id=%s", [u["id"], s["id"]])
        if r:
            start = min(max(0, int(r["scene_index"])), max(0, len(chapters_payload) - 1))
            is_completed = bool(r.get("completed"))

    ch = qall("SELECT * FROM characters WHERE category_id=%s AND is_published=1 ORDER BY sort_order, id", [s["category_id"]])
    pl = qall("SELECT * FROM places WHERE category_id=%s AND is_published=1 ORDER BY sort_order, id", [s["category_id"]])
    journeys = qall("SELECT * FROM journeys WHERE (story_id=%s OR category_id=%s) AND is_published=1 ORDER BY sort_order, id", [s["id"], s["category_id"]])

    return render(
        "story.html", s.get("heading") or s["title"],
        s=s, chapters=chapters_payload, chapters_json=json_for_script(chapters_payload),
        start=start, is_completed=is_completed, ch=ch, pl=pl, journeys=journeys,
        story_sources=parse_sources(s.get("sources_json")),
        saved=_saved_keys(),
        tts_enabled=(setting("audio_tts_enabled", "1") == "1"),
    )


@app.route("/timeline")
def timeline():
    periods = qall("SELECT * FROM periods WHERE is_published=1 ORDER BY sort_order, id")
    cats = qall("SELECT * FROM categories WHERE is_published=1 ORDER BY sort_order, id")
    events = qall(
        "SELECT te.*, p.name period_name, p.name_hi period_name_hi, p.slug period_slug, p.theme_color, "
        "c.name category_name, s.title story_title, ch.name char_name, pl.name place_name "
        "FROM timeline_events te "
        "LEFT JOIN periods p ON p.id=te.period_id "
        "LEFT JOIN categories c ON c.id=te.category_id "
        "LEFT JOIN stories s ON s.id=te.story_id "
        "LEFT JOIN characters ch ON ch.id=te.character_id "
        "LEFT JOIN places pl ON pl.id=te.place_id "
        "WHERE te.is_published=1 ORDER BY COALESCE(p.sort_order, 99), te.event_order, te.id"
    )
    stories_list = qall(
        "SELECT s.*, p.slug period_slug, c.name cn FROM stories s "
        "LEFT JOIN periods p ON p.id=s.period_id JOIN categories c ON c.id=s.category_id "
        "WHERE s.is_published=1 ORDER BY COALESCE(p.sort_order,99), s.timeline_order, s.id"
    )
    dynasty = qall("SELECT * FROM dynasty_nodes WHERE is_published=1 ORDER BY sort_order, id")
    artifacts = qall("SELECT a.*, p.slug period_slug FROM artifacts a LEFT JOIN periods p ON p.id=a.period_id WHERE a.is_published=1 ORDER BY a.sort_order, a.id")
    journeys = qall("SELECT j.*, p.slug period_slug FROM journeys j LEFT JOIN periods p ON p.id=j.period_id WHERE j.is_published=1 ORDER BY j.sort_order, j.id")

    selected_yug = request.args.get("yug", "")
    return render(
        "timeline.html", setting("timeline_title", "Historical Timeline"), active="timeline",
        periods=periods, cats=cats, events=events, stories=stories_list,
        dynasty=dynasty, artifacts=artifacts, journeys=journeys,
        selected_yug=selected_yug, saved=_saved_keys(),
    )


@app.route("/characters")
def characters():
    cats = qall("SELECT * FROM categories WHERE is_published=1 ORDER BY sort_order, id")
    slug = request.args.get("c", "").strip()
    sql = (
        "SELECT ch.*, c.name cn, c.slug cslug, p.name period_name FROM characters ch "
        "JOIN categories c ON c.id=ch.category_id LEFT JOIN periods p ON p.id=ch.period_id "
        "WHERE ch.is_published=1" + (" AND c.slug=%s" if slug else "") + " ORDER BY ch.sort_order, ch.id"
    )
    rows = qall(sql, [slug] if slug else [])
    return render(
        "characters.html", setting("characters_title", "Characters"), active="characters",
        rows=rows, cats=cats, selected_cat=slug, saved=_saved_keys(),
    )


@app.route("/character")
@app.route("/character/<int:char_id>")
def character(char_id=None):
    cid = char_id or _int(request.args.get("id"))
    c = qone(
        "SELECT ch.*, c.name cn, c.slug, p.name period_name, p.name_hi period_name_hi "
        "FROM characters ch JOIN categories c ON c.id=ch.category_id LEFT JOIN periods p ON p.id=ch.period_id "
        "WHERE ch.id=%s AND ch.is_published=1",
        [cid],
    )
    if not c:
        return render(
            "notfound.html", "Not found", heading="Character not found",
            back_url=url_for("characters"), back_text="Back to characters",
        ), 404
    st = qall("SELECT * FROM stories WHERE category_id=%s AND is_published=1 ORDER BY timeline_order, id", [c["category_id"]])
    all_places = qall("SELECT * FROM places WHERE is_published=1 ORDER BY sort_order, id")
    linked_places = [p for p in all_places if c["id"] in parse_id_list(p.get("related_character_ids"))]
    if not linked_places:
        linked_places = [p for p in all_places if p["category_id"] == c["category_id"]]
    dynasty = qall("SELECT * FROM dynasty_nodes WHERE character_id=%s OR tree_group IN (SELECT tree_group FROM dynasty_nodes WHERE character_id=%s) ORDER BY sort_order, id", [c["id"], c["id"]])
    media = _entity_media("character", c["id"], c.get("image"), c["name"])
    return render(
        "character.html", c.get("heading") or c["name"], active="characters",
        c=c, st=st, places=linked_places, dynasty=dynasty, media=media,
        sources=parse_sources(c.get("sources_json")), saved=_saved_keys(),
    )


@app.route("/places")
def places():
    cats = qall("SELECT * FROM categories WHERE is_published=1 ORDER BY sort_order, id")
    periods = qall("SELECT * FROM periods WHERE is_published=1 ORDER BY sort_order, id")
    types = qall("SELECT * FROM place_types ORDER BY name")
    rows = qall(
        "SELECT pl.*, c.name cn, c.slug cslug, p.name period_name, pt.name type_name "
        "FROM places pl JOIN categories c ON c.id=pl.category_id "
        "LEFT JOIN periods p ON p.id=pl.period_id LEFT JOIN place_types pt ON pt.id=pl.type_id "
        "WHERE pl.is_published=1 ORDER BY pl.sort_order, pl.id"
    )
    return render(
        "places.html", setting("places_title", "Places"), active="places",
        rows=rows, cats=cats, periods=periods, types=types, saved=_saved_keys(),
    )


@app.route("/place")
@app.route("/place/<int:place_id>")
def place(place_id=None):
    pid = place_id or _int(request.args.get("id"))
    p = qone(
        "SELECT pl.*, c.name cn, c.slug cslug, per.name period_name, per.name_hi period_name_hi, pt.name type_name, pt.name_hi type_name_hi "
        "FROM places pl JOIN categories c ON c.id=pl.category_id "
        "LEFT JOIN periods per ON per.id=pl.period_id LEFT JOIN place_types pt ON pt.id=pl.type_id "
        "WHERE pl.id=%s AND pl.is_published=1",
        [pid],
    )
    if not p:
        return render(
            "notfound.html", "Not found", heading="Place not found",
            back_url=url_for("places"), back_text="Back to places",
        ), 404

    media = _entity_media("place", p["id"], p.get("image"), p["name"])
    parts = qall("SELECT * FROM monument_parts WHERE place_id=%s ORDER BY sort_order, id", [p["id"]])

    char_ids = parse_id_list(p.get("related_character_ids"))
    if char_ids:
        ph = ",".join(["%s"] * len(char_ids))
        rel_chars = qall(f"SELECT * FROM characters WHERE id IN ({ph}) AND is_published=1 ORDER BY sort_order, id", char_ids)
    else:
        rel_chars = qall("SELECT * FROM characters WHERE category_id=%s AND is_published=1 ORDER BY sort_order, id", [p["category_id"]])

    story_ids = parse_id_list(p.get("related_story_ids"))
    if story_ids:
        ph = ",".join(["%s"] * len(story_ids))
        rel_stories = qall(f"SELECT * FROM stories WHERE id IN ({ph}) AND is_published=1 ORDER BY timeline_order, id", story_ids)
    else:
        rel_stories = qall("SELECT * FROM stories WHERE category_id=%s AND is_published=1 ORDER BY timeline_order, id", [p["category_id"]])

    journeys = qall(
        "SELECT DISTINCT j.* FROM journeys j JOIN journey_stops js ON js.journey_id=j.id "
        "WHERE js.place_id=%s AND j.is_published=1 ORDER BY j.sort_order, j.id",
        [p["id"]],
    )
    return render(
        "place.html", p.get("heading") or p["name"], active="places",
        p=p, media=media, parts=parts, rel_chars=rel_chars, rel_stories=rel_stories,
        journeys=journeys, sources=parse_sources(p.get("sources_json")), saved=_saved_keys(),
    )


def _build_map_payload():
    cats = qall("SELECT id, name, name_hi, slug FROM categories WHERE is_published=1 ORDER BY sort_order, id")
    periods = qall("SELECT id, name, name_hi, slug, sort_order, theme_color FROM periods WHERE is_published=1 ORDER BY sort_order, id")
    types = qall("SELECT id, name, name_hi, slug FROM place_types ORDER BY name")
    chars = qall("SELECT id, name, name_hi, category_id FROM characters WHERE is_published=1 ORDER BY sort_order, name")
    stories_rows = qall("SELECT id, title, title_hi, category_id FROM stories WHERE is_published=1 ORDER BY timeline_order, id")
    places_rows = qall(
        "SELECT pl.*, c.name cn, c.name_hi cn_hi, c.slug cslug, p.name period_name, p.name_hi period_name_hi, p.slug period_slug, "
        "pt.name type_name, pt.name_hi type_name_hi "
        "FROM places pl JOIN categories c ON c.id=pl.category_id "
        "LEFT JOIN periods p ON p.id=pl.period_id LEFT JOIN place_types pt ON pt.id=pl.type_id "
        "WHERE pl.is_published=1 ORDER BY pl.sort_order, pl.id"
    )
    all_parts = qall("SELECT * FROM monument_parts ORDER BY sort_order, id")
    parts_by_place = {}
    for mp in all_parts:
        parts_by_place.setdefault(mp["place_id"], []).append(mp)

    all_media = qall("SELECT * FROM media_assets WHERE entity_type='place' ORDER BY is_primary DESC, sort_order, id")
    media_by_place = {}
    for m in all_media:
        m["src"] = media_src(m.get("file_path") or m.get("external_url"))
        media_by_place.setdefault(m["entity_id"], []).append(m)

    char_map = {c["id"]: c for c in chars}
    story_map = {s["id"]: s for s in stories_rows}

    places_data = []
    for pl in places_rows:
        cids = parse_id_list(pl.get("related_character_ids")) or [c["id"] for c in chars if c["category_id"] == pl["category_id"]]
        sids = parse_id_list(pl.get("related_story_ids")) or [s["id"] for s in stories_rows if s["category_id"] == pl["category_id"]]
        media = media_by_place.get(pl["id"]) or []
        if not media and pl.get("image"):
            media = [{
                "src": media_src(pl["image"]),
                "alt_text": pl["name"],
                "caption_en": pl["name"],
                "caption_hi": pl.get("name_hi") or pl["name"],
                "attribution": "Project archive",
                "license_name": "Verify attribution in Admin Media",
                "source_url": "",
            }]
        places_data.append({
            "id": pl["id"],
            "name": pl.get("heading") or pl["name"],
            "name_hi": pl.get("name_hi") or pl["name"],
            "location": pl.get("location") or "",
            "location_hi": pl.get("location_hi") or pl.get("location") or "",
            "category_id": pl["category_id"],
            "category_name": pl["cn"],
            "category_name_hi": pl.get("cn_hi") or pl["cn"],
            "category_slug": pl["cslug"],
            "period_id": pl.get("period_id"),
            "period_name": pl.get("period_name") or "",
            "period_name_hi": pl.get("period_name_hi") or pl.get("period_name") or "",
            "period_slug": pl.get("period_slug") or "",
            "type_id": pl.get("type_id"),
            "type_name": pl.get("type_name") or "",
            "type_name_hi": pl.get("type_name_hi") or pl.get("type_name") or "",
            "lat": pl.get("lat"),
            "lng": pl.get("lng"),
            "coord_precision": pl.get("coord_precision") or "exact",
            "description_en": pl.get("description_en") or pl.get("description") or "",
            "description_hi": pl.get("description_hi") or "",
            "uncertainty_note": pl.get("uncertainty_note") or "",
            "sources": parse_sources(pl.get("sources_json")),
            "media": media,
            "parts": parts_by_place.get(pl["id"], []),
            "character_ids": cids,
            "characters": [{"id": char_map[i]["id"], "name": char_map[i]["name"], "name_hi": char_map[i].get("name_hi") or char_map[i]["name"]} for i in cids if i in char_map],
            "story_ids": sids,
            "stories": [{"id": story_map[i]["id"], "title": story_map[i]["title"], "title_hi": story_map[i].get("title_hi") or story_map[i]["title"]} for i in sids if i in story_map],
            "detail_url": url_for("place", place_id=pl["id"]),
        })

    journeys_rows = qall("SELECT * FROM journeys WHERE is_published=1 ORDER BY sort_order, id")
    stops_rows = qall(
        "SELECT js.*, pl.name place_name, pl.name_hi place_name_hi, pl.lat, pl.lng "
        "FROM journey_stops js JOIN places pl ON pl.id=js.place_id "
        "ORDER BY js.journey_id, js.stop_order, js.id"
    )
    stops_by_j = {}
    for st in stops_rows:
        stops_by_j.setdefault(st["journey_id"], []).append(st)

    journeys_data = []
    for j in journeys_rows:
        journeys_data.append({
            "id": j["id"],
            "title_en": j["title_en"],
            "title_hi": j.get("title_hi") or j["title_en"],
            "category_id": j.get("category_id"),
            "period_id": j.get("period_id"),
            "story_id": j.get("story_id"),
            "description_en": j.get("description_en") or "",
            "description_hi": j.get("description_hi") or "",
            "uncertainty_note": j.get("uncertainty_note") or "",
            "sources": parse_sources(j.get("sources_json")),
            "stops": stops_by_j.get(j["id"], []),
        })

    return {
        "categories": cats,
        "periods": periods,
        "types": types,
        "characters": chars,
        "stories": stories_rows,
        "places": places_data,
        "journeys": journeys_data,
    }


@app.route("/map")
def map_view():
    payload = _build_map_payload()
    return render(
        "map.html", setting("map_title", "Historical Map of Bharat"), active="map",
        map_data=payload, map_json=json_for_script(payload),
        focus_place=_int(request.args.get("place")),
        focus_journey=_int(request.args.get("journey")),
        focus_story=_int(request.args.get("story")),
        saved=_saved_keys(),
    )


@app.route("/api/map")
def api_map():
    return jsonify(_build_map_payload())


@app.route("/artifacts")
def artifacts():
    rows = qall(
        "SELECT a.*, p.name period_name, p.name_hi period_name_hi, c.name category_name, "
        "pl.name place_name, ch.name char_name "
        "FROM artifacts a LEFT JOIN periods p ON p.id=a.period_id "
        "LEFT JOIN categories c ON c.id=a.category_id "
        "LEFT JOIN places pl ON pl.id=a.place_id "
        "LEFT JOIN characters ch ON ch.id=a.character_id "
        "WHERE a.is_published=1 ORDER BY a.sort_order, a.id"
    )
    return render("artifacts.html", "Historical Artifacts", active="artifacts", rows=rows, saved=_saved_keys())


@app.route("/quiz", methods=["GET", "POST"])
def quiz():
    cats = qall(
        "SELECT c.*, (SELECT COUNT(*) FROM quiz z WHERE z.category_id=c.id AND z.is_published=1) n "
        "FROM categories c WHERE c.is_published=1 ORDER BY c.sort_order, c.id"
    )
    slug = request.args.get("c", "").strip()
    cat = next((c for c in cats if c["slug"] == slug), None)
    if not cat:
        return render("quiz.html", setting("quiz_title", "Quiz"), active="quiz", cats=cats, cat=None)
    qs = qall("SELECT * FROM quiz WHERE category_id=%s AND is_published=1 ORDER BY id", [cat["id"]])
    done = request.method == "POST"
    score = 0
    for z in qs:
        z["pick"] = request.form.get(f"q{z['id']}", "")
        if done and z["pick"] == z["answer"]:
            score += 1
    if done and qs:
        u = user()
        qexec(
            "INSERT INTO quiz_completions (user_id, guest_token, category_id, score, total) VALUES (%s,%s,%s,%s,%s)",
            [u["id"] if u else None, None if u else guest_token(), cat["id"], score, len(qs)],
        )
    return render("quiz.html", f"Quiz: {cat['name']}", active="quiz", cats=cats, cat=cat, qs=qs, done=done, score=score)


@app.route("/profile")
@app.route("/saved")
def profile():
    u = user()
    gt = guest_token()
    rows = []
    quiz_badges = []
    if u:
        rows = qall(
            "SELECT p.scene_index, p.completed, p.updated_at, s.id, s.title, s.title_hi, s.content, s.category_id, s.image, "
            "(SELECT COUNT(*) FROM story_chapters sc WHERE sc.story_id=s.id) ch_cnt "
            "FROM progress p JOIN stories s ON s.id=p.story_id WHERE p.user_id=%s ORDER BY p.updated_at DESC",
            [u["id"]],
        )
        for x in rows:
            tot = x["ch_cnt"] or len(split_scenes(x["content"]))
            x["pct"] = 100 if x.get("completed") else (min(100, php_round((x["scene_index"] + 1) / tot * 100)) if tot else 0)
        quiz_badges = qall(
            "SELECT qc.*, c.name cat_name, c.slug FROM quiz_completions qc JOIN categories c ON c.id=qc.category_id "
            "WHERE qc.user_id=%s ORDER BY qc.completed_at DESC",
            [u["id"]],
        )
        saved_rows = qall("SELECT * FROM saved_collections WHERE user_id=%s ORDER BY created_at DESC", [u["id"]])
    else:
        quiz_badges = qall(
            "SELECT qc.*, c.name cat_name, c.slug FROM quiz_completions qc JOIN categories c ON c.id=qc.category_id "
            "WHERE qc.guest_token=%s ORDER BY qc.completed_at DESC",
            [gt],
        )
        saved_rows = qall("SELECT * FROM saved_collections WHERE guest_token=%s ORDER BY created_at DESC", [gt])

    # Hydrate saved items for Read Later & Revision
    hydrated = {"read_later": [], "revision": []}
    for sr in saved_rows:
        et, eid = sr["entity_type"], sr["entity_id"]
        item = None
        if et == "story":
            r = qone("SELECT id, title, title_hi, summary FROM stories WHERE id=%s", [eid])
            if r:
                item = {"title": r["title"], "title_hi": r.get("title_hi") or r["title"], "subtitle": r.get("summary") or "", "url": url_for("story", story_id=r["id"])}
        elif et == "character":
            r = qone("SELECT id, name, name_hi, title FROM characters WHERE id=%s", [eid])
            if r:
                item = {"title": r["name"], "title_hi": r.get("name_hi") or r["name"], "subtitle": r.get("title") or "", "url": url_for("character", char_id=r["id"])}
        elif et == "place":
            r = qone("SELECT id, name, name_hi, location FROM places WHERE id=%s", [eid])
            if r:
                item = {"title": r["name"], "title_hi": r.get("name_hi") or r["name"], "subtitle": r.get("location") or "", "url": url_for("place", place_id=r["id"])}
        elif et == "artifact":
            r = qone("SELECT id, title_en, title_hi, dating_label FROM artifacts WHERE id=%s", [eid])
            if r:
                item = {"title": r["title_en"], "title_hi": r.get("title_hi") or r["title_en"], "subtitle": r.get("dating_label") or "", "url": url_for("artifacts") + f"#artifact-{r['id']}"}
        if item:
            item.update({"saved_id": sr["id"], "entity_type": et, "entity_id": eid, "collection_type": sr["collection_type"], "note": sr.get("note") or ""})
            hydrated.setdefault(sr["collection_type"], []).append(item)

    return render(
        "profile.html", "My Progress & Collections", active="profile",
        rows=rows, quiz_badges=quiz_badges, saved_collections=hydrated,
    )


@app.route("/progress", methods=["POST"])
def progress():
    if user() and csrf_ok():
        completed = 1 if request.form.get("completed") in ("1", "true") else 0
        upsert_progress(user()["id"], _int(request.form.get("story")), max(0, _int(request.form.get("scene"))), completed)
        return jsonify({"ok": True})
    return jsonify({"ok": False}), 200


@app.route("/api/saved", methods=["POST"])
def api_saved():
    if not csrf_ok():
        return jsonify({"ok": False, "error": "Session expired. Reload and try again."}), 400
    collection_type = request.form.get("collection_type", "read_later")
    entity_type = request.form.get("entity_type", "")
    entity_id = _int(request.form.get("entity_id"))
    if collection_type not in ("read_later", "revision") or entity_type not in ("story", "character", "place", "artifact") or entity_id <= 0:
        return jsonify({"ok": False, "error": "Invalid collection item."}), 400

    u = user()
    gt = guest_token()
    if u:
        existing = qone(
            "SELECT id FROM saved_collections WHERE user_id=%s AND collection_type=%s AND entity_type=%s AND entity_id=%s",
            [u["id"], collection_type, entity_type, entity_id],
        )
        if existing:
            qexec("DELETE FROM saved_collections WHERE id=%s", [existing["id"]])
            return jsonify({"ok": True, "saved": False})
        qexec(
            "INSERT INTO saved_collections (user_id, collection_type, entity_type, entity_id, note) VALUES (%s,%s,%s,%s,%s)",
            [u["id"], collection_type, entity_type, entity_id, request.form.get("note", "").strip()],
        )
        return jsonify({"ok": True, "saved": True})

    existing = qone(
        "SELECT id FROM saved_collections WHERE guest_token=%s AND collection_type=%s AND entity_type=%s AND entity_id=%s",
        [gt, collection_type, entity_type, entity_id],
    )
    if existing:
        qexec("DELETE FROM saved_collections WHERE id=%s", [existing["id"]])
        return jsonify({"ok": True, "saved": False})
    qexec(
        "INSERT INTO saved_collections (guest_token, collection_type, entity_type, entity_id, note) VALUES (%s,%s,%s,%s,%s)",
        [gt, collection_type, entity_type, entity_id, request.form.get("note", "").strip()],
    )
    return jsonify({"ok": True, "saved": True})


@app.route("/api/feedback", methods=["POST"])
def api_feedback():
    if not csrf_ok():
        return jsonify({"ok": False, "error": "Session expired. Reload the page and try again."}), 400
    issue_type = request.form.get("issue_type", "wrong_detail").strip()
    if issue_type not in ("wrong_detail", "broken_image", "translation", "historical_accuracy", "other"):
        issue_type = "other"
    message = request.form.get("message", "").strip()
    if len(message) < 5:
        return jsonify({"ok": False, "error": "Please describe the issue (at least 5 characters)."}), 400
    u = user()
    qexec(
        "INSERT INTO feedback_reports (user_id, page_url, entity_type, entity_id, issue_type, message, reporter_name, reporter_email) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
        [
            u["id"] if u else None,
            trim_width(request.form.get("page_url", ""), 290),
            trim_width(request.form.get("entity_type", ""), 38) or None,
            _int(request.form.get("entity_id")) or None,
            issue_type,
            message,
            trim_width(request.form.get("reporter_name", u["name"] if u else ""), 115),
            trim_width(request.form.get("reporter_email", ""), 155),
        ],
    )
    return jsonify({"ok": True, "message": "Thank you! Your report has been recorded for admin review."})


# ------------------------------------------------------------------ accounts
@app.route("/admin")
def admin_slash_redirect():
    return redirect(url_for("admin.index"))


@app.route("/admin/login")
def admin_login_redirect():
    return redirect(url_for("login", admin=1))


@app.route("/login", methods=["GET", "POST"])
def login():
    err = ""
    next_url = request.args.get("next", "")
    if request.method == "POST":
        if not csrf_ok():
            err = "Session expired. Reload and try again."
        else:
            u = qone("SELECT * FROM users WHERE email=%s", [request.form.get("email", "").strip().lower()])
            if not u or not verify_password(request.form.get("password", ""), u["password"]):
                err = "Email or password is wrong."
            elif u["blocked"]:
                err = "This account is blocked. Contact the admin."
            else:
                t = session.get("t")
                lang = session.get("lang", "en")
                gt = session.get("guest_tok")
                session.clear()
                if t:
                    session["t"] = t
                session["lang"] = lang
                if gt:
                    # Migrate any guest saved items to logged-in user
                    qexec("UPDATE saved_collections SET user_id=%s, guest_token=NULL WHERE guest_token=%s AND user_id IS NULL", [u["id"], gt])
                    qexec("UPDATE quiz_completions SET user_id=%s, guest_token=NULL WHERE guest_token=%s AND user_id IS NULL", [u["id"], gt])
                session["u"] = {"id": u["id"], "name": u["name"], "role": u["role"]}
                if next_url and next_url.startswith("/") and not next_url.startswith("//"):
                    return redirect(next_url)
                return redirect(url_for("admin.index") if u["role"] == "admin" else url_for("index"))
    return render("login.html", "Login", err=err, show_admin_msg=("admin" in request.args))


EMAIL_RE = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$"
)


@app.route("/register", methods=["GET", "POST"])
def register():
    err = ""
    if request.method == "POST":
        n = request.form.get("name", "").strip()
        m = request.form.get("email", "").strip().lower()
        p = request.form.get("password", "")
        if not csrf_ok():
            err = "Session expired. Reload and try again."
        elif n == "" or not EMAIL_RE.match(m):
            err = "Enter your name and a valid email."
        elif len(p.encode("utf-8")) < 8:
            err = "Password needs at least 8 characters."
        elif qone("SELECT id FROM users WHERE email=%s", [m]):
            err = "This email is already registered. Try logging in."
        else:
            uid = qexec("INSERT INTO users (name,email,password,role) VALUES (%s,%s,%s,%s)", [n, m, hash_password(p), "user"])
            t = session.get("t")
            lang = session.get("lang", "en")
            gt = session.get("guest_tok")
            session.clear()
            if t:
                session["t"] = t
            session["lang"] = lang
            if gt:
                qexec("UPDATE saved_collections SET user_id=%s, guest_token=NULL WHERE guest_token=%s AND user_id IS NULL", [uid, gt])
            session["u"] = {"id": uid, "name": n, "role": "user"}
            return redirect(url_for("index"))
    return render("register.html", "Join", err=err, form=request.form)


@app.route("/logout")
def logout():
    lang = session.get("lang", "en")
    session.clear()
    session["lang"] = lang
    return redirect(url_for("index"))


@app.route("/uploads/<path:filename>")
def uploads(filename):
    if filename.startswith(".") or os.path.basename(filename).startswith("."):
        abort(404)
    return send_from_directory(config.UPLOAD_DIR, filename)


if __name__ == "__main__":
    app.run(debug=config.FLASK_DEBUG, host=config.FLASK_HOST, port=config.FLASK_PORT)
