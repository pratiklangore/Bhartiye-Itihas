"""Admin CMS Blueprint: protected CRUD, chapters, journeys, media, feedback, homepage/settings, users."""
import json
import re
from flask import Blueprint, g, redirect, render_template, request, url_for
import config
import db as dbm
from db import qall, qexec, qone, qval, upsert_setting
from helpers import (
    csrf,
    csrf_ok,
    format_sources_text,
    hash_password,
    is_safe_url,
    mins,
    need_admin,
    php_round,
    sources_to_json,
    upload_validated,
    user,
    verify_password,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _int(v, d=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return d


def _float_or_none(v):
    s = (v or "").strip()
    if s == "":
        return None
    try:
        return float(s)
    except ValueError:
        return "INVALID"


def _slugify(val):
    s = re.sub(r"[^a-z0-9-]+", "-", (val or "").strip().lower()).strip("-")
    return s


def _render_admin(tpl, title, **kw):
    return render_template(tpl, title=title, adm=True, active="admin", **kw)


@admin_bp.before_request
def _require_admin():
    r = need_admin()
    if r:
        return r
    return None


def _lookup_options():
    cats = qall("SELECT id, name FROM categories ORDER BY sort_order, id")
    periods = qall("SELECT id, name FROM periods ORDER BY sort_order, id")
    place_types = qall("SELECT id, name FROM place_types ORDER BY id")
    places = qall("SELECT id, name FROM places ORDER BY sort_order, name")
    stories = qall("SELECT id, title AS name FROM stories ORDER BY timeline_order, id")
    chars = qall("SELECT id, name FROM characters ORDER BY sort_order, name")
    dyn_parents = qall("SELECT id, name_en AS name FROM dynasty_nodes ORDER BY sort_order, id")
    return {
        "cat": cats,
        "period": periods,
        "place_type": place_types,
        "place": places,
        "story": stories,
        "character": chars,
        "dyn_parent": dyn_parents,
        "abcd": [{"id": x, "name": x.upper()} for x in ("a", "b", "c", "d")],
        "coord_precision": [
            {"id": "exact", "name": "Exact site coordinates"},
            {"id": "approximate", "name": "Approximate historical region"},
            {"id": "traditional", "name": "Traditional / literary attribution"},
        ],
        "event_type": [
            {"id": "event", "name": "Historical / Cultural Event"},
            {"id": "ruler", "name": "Ruler / Reign / Coronation"},
            {"id": "battle", "name": "Battle / Campaign"},
            {"id": "cultural", "name": "Literary / Architectural Milestone"},
        ],
        "artifact_type": [
            {"id": "coin", "name": "Coin / Currency"},
            {"id": "seal", "name": "Royal Seal / Inscription"},
            {"id": "sculpture", "name": "Sculpture / Pottery"},
            {"id": "sword", "name": "Sword / Weaponry"},
            {"id": "manuscript", "name": "Manuscript / Record"},
        ],
    }


# Schema descriptor for unified admin CRUD:
# field: (label, kind, options_dict)
# kinds: text, area, big, int, float, bool, cat, period, place_type, place, story, character,
#        dyn_parent, abcd, coord_precision, event_type, artifact_type, image, audio, sources
CRUD_CONFIG = {
    "stories": {
        "label": "Stories",
        "main": "title",
        "has_publish": True,
        "list_cols": [("title", "Title"), ("category_id", "Category"), ("year_label", "Era / Year"), ("is_featured", "Featured"), ("is_published", "Status")],
        "fields": {
            "title": ("Story Title (English)", "text", {"required": True}),
            "heading": ("Display Heading (optional override)", "text", {}),
            "title_hi": ("Story Title (Hindi)", "text", {}),
            "category_id": ("Category", "cat", {"required": True}),
            "period_id": ("Yug / Historical Period", "period", {}),
            "timeline_order": ("Timeline Sort Order", "int", {"default": 0}),
            "year_label": ("Year / Era Label", "text", {"placeholder": "e.g. 1630 – 1680 CE or Treta Yuga (Traditional)"}),
            "summary": ("Short Summary (English)", "area", {}),
            "summary_hi": ("Short Summary (Hindi)", "area", {}),
            "content": ("Full Story Text (English — fallback if no separate chapters)", "big", {}),
            "content_hi": ("Full Story Text (Hindi)", "big", {}),
            "image": ("Cover Image", "image", {}),
            "audio_url_en": ("English Audio File or URL (MP3/WAV/OGG/M4A)", "audio", {}),
            "audio_url_hi": ("Hindi Audio File or URL (MP3/WAV/OGG/M4A)", "audio", {}),
            "sources_json": ("Historical Sources (one per line: Label | URL | Optional note)", "sources", {}),
            "uncertainty_note": ("Historical Uncertainty / Debate Note", "area", {}),
            "is_featured": ("Feature on Homepage", "bool", {}),
            "is_published": ("Published (visible to learners)", "bool", {"default": 1}),
        },
    },
    "characters": {
        "label": "Characters",
        "main": "name",
        "has_publish": True,
        "list_cols": [("name", "Name"), ("category_id", "Category"), ("era_label", "Era"), ("is_published", "Status")],
        "fields": {
            "name": ("Character Name (English)", "text", {"required": True}),
            "heading": ("Display Heading (optional override)", "text", {}),
            "name_hi": ("Character Name (Hindi)", "text", {}),
            "title": ("Known As / Epithet (English)", "text", {}),
            "title_hi": ("Known As / Epithet (Hindi)", "text", {}),
            "category_id": ("Category", "cat", {"required": True}),
            "period_id": ("Yug / Historical Period", "period", {}),
            "era_label": ("Era / Lifespan Label", "text", {"placeholder": "e.g. 1630 – 1680 CE"}),
            "birth_year": ("Birth Year (if known)", "text", {}),
            "death_year": ("Death Year (if known)", "text", {}),
            "silhouette_hint": ("Silhouette Stage Hint", "text", {}),
            "intro": ("Introduction (English)", "area", {}),
            "intro_hi": ("Introduction (Hindi)", "area", {}),
            "background": ("Biography & Background (English)", "big", {}),
            "background_hi": ("Biography & Background (Hindi)", "big", {}),
            "personality": ("Character & Ideals (English)", "area", {}),
            "personality_hi": ("Character & Ideals (Hindi)", "area", {}),
            "voice_pitch": ("Narration Pitch (0.5 – 1.5)", "float", {"default": 1.0}),
            "voice_rate": ("Narration Rate (0.6 – 1.5)", "float", {"default": 1.0}),
            "image": ("Portrait Image", "image", {}),
            "sources_json": ("Sources / References (Label | URL | Note)", "sources", {}),
            "uncertainty_note": ("Historical Uncertainty / Tradition Note", "area", {}),
            "sort_order": ("Sort Order", "int", {"default": 0}),
            "is_published": ("Published", "bool", {"default": 1}),
        },
    },
    "places": {
        "label": "Places",
        "main": "name",
        "has_publish": True,
        "list_cols": [("name", "Place"), ("category_id", "Category"), ("location", "Location"), ("lat", "Lat"), ("lng", "Lng"), ("is_published", "Status")],
        "fields": {
            "name": ("Place Name (English)", "text", {"required": True}),
            "heading": ("Display Heading (optional override)", "text", {}),
            "name_hi": ("Place Name (Hindi)", "text", {}),
            "location": ("Region / State (English)", "text", {}),
            "location_hi": ("Region / State (Hindi)", "text", {}),
            "category_id": ("Category", "cat", {"required": True}),
            "period_id": ("Yug / Period", "period", {}),
            "type_id": ("Site Type (Fort, Temple, Battlefield...)", "place_type", {}),
            "lat": ("Latitude (e.g. 18.2347)", "float", {}),
            "lng": ("Longitude (e.g. 73.4464)", "float", {}),
            "coord_precision": ("Coordinate Certainty", "coord_precision", {"default": "exact"}),
            "description": ("Details (English)", "big", {}),
            "description_hi": ("Details (Hindi)", "big", {}),
            "related_character_ids": ("Related Character IDs (comma-separated, e.g. 7,8)", "text", {}),
            "related_story_ids": ("Related Story IDs (comma-separated, e.g. 3)", "text", {}),
            "image": ("Primary Photo", "image", {}),
            "sources_json": ("Sources / References (Label | URL | Note)", "sources", {}),
            "uncertainty_note": ("Historical Uncertainty / Location Note", "area", {}),
            "sort_order": ("Sort Order", "int", {"default": 0}),
            "is_published": ("Published", "bool", {"default": 1}),
        },
    },
    "categories": {
        "label": "Categories",
        "main": "name",
        "has_publish": True,
        "list_cols": [("name", "Name"), ("slug", "Slug"), ("sort_order", "Order"), ("is_published", "Status")],
        "fields": {
            "name": ("Category Name (English)", "text", {"required": True}),
            "heading": ("Display Heading (optional override)", "text", {}),
            "name_hi": ("Category Name (Hindi)", "text", {}),
            "slug": ("Slug (lowercase letters/hyphens, auto-generated if empty)", "text", {}),
            "description": ("Description (English)", "area", {}),
            "description_hi": ("Description (Hindi)", "area", {}),
            "icon": ("Icon Keyword (bow, chakra, fort, sword)", "text", {}),
            "image": ("Category Banner Image (optional)", "image", {}),
            "sort_order": ("Sort Order", "int", {"default": 0}),
            "is_published": ("Published", "bool", {"default": 1}),
        },
    },
    "periods": {
        "label": "Yugs & Eras",
        "main": "name",
        "has_publish": True,
        "list_cols": [("name", "Era Name"), ("time_range", "Time Range"), ("sort_order", "Order"), ("is_published", "Status")],
        "fields": {
            "name": ("Era / Yug Name (English)", "text", {"required": True}),
            "name_hi": ("Era / Yug Name (Hindi)", "text", {}),
            "slug": ("Slug", "text", {}),
            "time_range": ("Time Range / Chronology Label", "text", {}),
            "description_en": ("Description (English)", "area", {}),
            "description_hi": ("Description (Hindi)", "area", {}),
            "theme_color": ("Accent Hex Color (e.g. #e07b17)", "text", {"default": "#c9a24b"}),
            "sort_order": ("Chronological Order", "int", {"default": 0}),
            "is_published": ("Published", "bool", {"default": 1}),
        },
    },
    "timeline_events": {
        "label": "Timeline Events",
        "main": "title_en",
        "has_publish": True,
        "list_cols": [("title_en", "Event"), ("year_label", "Date / Era"), ("event_type", "Type"), ("event_order", "Order"), ("is_published", "Status")],
        "fields": {
            "title_en": ("Event Title (English)", "text", {"required": True}),
            "title_hi": ("Event Title (Hindi)", "text", {}),
            "period_id": ("Yug / Period", "period", {}),
            "category_id": ("Category", "cat", {}),
            "event_type": ("Event Type", "event_type", {"default": "event"}),
            "year_label": ("Year / Period Label", "text", {}),
            "event_order": ("Chronological Order", "int", {"default": 1}),
            "summary_en": ("Summary (English)", "area", {}),
            "summary_hi": ("Summary (Hindi)", "area", {}),
            "story_id": ("Linked Story", "story", {}),
            "character_id": ("Linked Character", "character", {}),
            "place_id": ("Linked Place", "place", {}),
            "is_uncertain": ("Mark Date / Event as Traditional or Uncertain", "bool", {}),
            "uncertainty_note": ("Uncertainty Note", "area", {}),
            "sources_json": ("Sources (Label | URL | Note)", "sources", {}),
            "is_published": ("Published", "bool", {"default": 1}),
        },
    },
    "journeys": {
        "label": "Map Journeys",
        "main": "title_en",
        "has_publish": True,
        "list_cols": [("title_en", "Journey"), ("category_id", "Category"), ("sort_order", "Order"), ("is_published", "Status")],
        "fields": {
            "title_en": ("Journey Title (English)", "text", {"required": True}),
            "title_hi": ("Journey Title (Hindi)", "text", {}),
            "slug": ("Slug", "text", {}),
            "category_id": ("Category", "cat", {}),
            "period_id": ("Yug / Period", "period", {}),
            "story_id": ("Linked Story", "story", {}),
            "description_en": ("Description (English)", "area", {}),
            "description_hi": ("Description (Hindi)", "area", {}),
            "uncertainty_note": ("Route Uncertainty Note", "area", {}),
            "sources_json": ("Sources (Label | URL | Note)", "sources", {}),
            "sort_order": ("Sort Order", "int", {"default": 0}),
            "is_published": ("Published", "bool", {"default": 1}),
        },
    },
    "monument_parts": {
        "label": "Monument Parts",
        "main": "part_name_en",
        "has_publish": False,
        "list_cols": [("part_name_en", "Part Name"), ("place_id", "Place"), ("x_pct", "X%"), ("y_pct", "Y%")],
        "fields": {
            "place_id": ("Monument / Place", "place", {"required": True}),
            "part_name_en": ("Architectural Part Name (English)", "text", {"required": True}),
            "part_name_hi": ("Architectural Part Name (Hindi)", "text", {}),
            "x_pct": ("Hotspot X Position (0 – 100%)", "float", {"default": 50}),
            "y_pct": ("Hotspot Y Position (0 – 100%)", "float", {"default": 50}),
            "description_en": ("Architectural Description (English)", "area", {}),
            "description_hi": ("Architectural Description (Hindi)", "area", {}),
            "period_note": ("Construction Period Note", "text", {}),
            "source_url": ("Reference URL", "text", {}),
            "sort_order": ("Sort Order", "int", {"default": 0}),
        },
    },
    "artifacts": {
        "label": "3D Artifacts",
        "main": "title_en",
        "has_publish": True,
        "list_cols": [("title_en", "Artifact"), ("artifact_type", "Type"), ("dating_label", "Dating"), ("is_published", "Status")],
        "fields": {
            "title_en": ("Artifact Title (English)", "text", {"required": True}),
            "title_hi": ("Artifact Title (Hindi)", "text", {}),
            "artifact_type": ("Artifact Type", "artifact_type", {"default": "coin"}),
            "model_style": ("3D Visual Style (coin, seal, sword, sculpture)", "artifact_type", {"default": "coin"}),
            "category_id": ("Category", "cat", {}),
            "period_id": ("Yug / Period", "period", {}),
            "place_id": ("Linked Place", "place", {}),
            "character_id": ("Linked Character", "character", {}),
            "material": ("Material", "text", {}),
            "dating_label": ("Dating / Period Label", "text", {}),
            "description_en": ("Description (English)", "area", {}),
            "description_hi": ("Description (Hindi)", "area", {}),
            "image": ("Artifact Photo (optional)", "image", {}),
            "museum_or_archive": ("Museum / Archive Attribution", "text", {}),
            "source_url": ("Reference / Source URL", "text", {}),
            "license_note": ("License / Usage Note", "text", {}),
            "is_uncertain": ("Mark Attribution / Dating as Uncertain", "bool", {}),
            "uncertainty_note": ("Uncertainty Note", "area", {}),
            "sort_order": ("Sort Order", "int", {"default": 0}),
            "is_published": ("Published", "bool", {"default": 1}),
        },
    },
    "dynasty_nodes": {
        "label": "Dynasty Tree",
        "main": "name_en",
        "has_publish": True,
        "list_cols": [("name_en", "Person / Ruler"), ("tree_group", "Dynasty"), ("reign_label", "Reign / Era"), ("is_published", "Status")],
        "fields": {
            "tree_group": ("Dynasty Group Name", "text", {"required": True, "default": "Swarajya (Bhosale)"}),
            "name_en": ("Name (English)", "text", {"required": True}),
            "name_hi": ("Name (Hindi)", "text", {}),
            "title_en": ("Title / Role (English)", "text", {}),
            "title_hi": ("Title / Role (Hindi)", "text", {}),
            "reign_label": ("Reign / Dates Label", "text", {}),
            "parent_id": ("Parent Node in Tree", "dyn_parent", {}),
            "character_id": ("Linked Character Profile", "character", {}),
            "category_id": ("Category", "cat", {}),
            "period_id": ("Yug / Period", "period", {}),
            "bio_en": ("Short Lineage Note (English)", "area", {}),
            "bio_hi": ("Short Lineage Note (Hindi)", "area", {}),
            "sort_order": ("Sort Order", "int", {"default": 0}),
            "is_uncertain": ("Mark Lineage Connection as Traditional / Uncertain", "bool", {}),
            "is_published": ("Published", "bool", {"default": 1}),
        },
    },
    "quiz": {
        "label": "Quiz Questions",
        "main": "question",
        "has_publish": True,
        "list_cols": [("question", "Question"), ("category_id", "Category"), ("answer", "Answer"), ("is_published", "Status")],
        "fields": {
            "category_id": ("Category", "cat", {"required": True}),
            "question": ("Question (English)", "area", {"required": True}),
            "question_hi": ("Question (Hindi)", "area", {}),
            "a": ("Option A", "text", {"required": True}),
            "b": ("Option B", "text", {"required": True}),
            "c": ("Option C", "text", {"required": True}),
            "d": ("Option D", "text", {"required": True}),
            "answer": ("Correct Answer", "abcd", {"default": "a"}),
            "explanation_en": ("Explanation (English)", "area", {}),
            "explanation_hi": ("Explanation (Hindi)", "area", {}),
            "is_published": ("Published", "bool", {"default": 1}),
        },
    },
}


@admin_bp.route("/")
def index():
    counts = {
        t: qval("SELECT COUNT(*) FROM " + t)
        for t in ("stories", "characters", "places", "quiz", "users", "journeys", "timeline_events", "artifacts", "media_assets")
    }
    counts["open_feedback"] = qval("SELECT COUNT(*) FROM feedback_reports WHERE status IN ('open','in_review')") or 0
    per = qall("SELECT c.name,(SELECT COUNT(*) FROM stories s WHERE s.category_id=c.id) n FROM categories c ORDER BY c.sort_order, c.id")
    mx = max([1] + [int(x["n"]) for x in per])
    for x in per:
        x["w"] = max(1, php_round(x["n"] / mx * 60))
    rs = qall("SELECT s.id,s.title,s.content,s.created_at,s.is_published,s.is_featured,c.name cn FROM stories s JOIN categories c ON c.id=s.category_id ORDER BY s.id DESC LIMIT 6")
    ru = qall("SELECT name,email,role,created_at FROM users ORDER BY id DESC LIMIT 5")
    fb = qall("SELECT * FROM feedback_reports ORDER BY CASE WHEN status='open' THEN 0 ELSE 1 END, id DESC LIMIT 5")
    return _render_admin("admin/index.html", "Dashboard", c=counts, per=per, rs=rs, ru=ru, fb=fb)


@admin_bp.route("/toggle", methods=["POST"])
def toggle_publish():
    t = request.form.get("t", "")
    id_ = _int(request.form.get("id"))
    if t not in CRUD_CONFIG or not CRUD_CONFIG[t].get("has_publish"):
        return redirect(url_for("admin.index"))
    if not csrf_ok():
        return redirect(url_for("admin.crud", t=t, err="Session expired. Please try again."))
    qexec(f"UPDATE {t} SET is_published = 1 - is_published WHERE id=%s", [id_])
    return redirect(url_for("admin.crud", t=t, ok="Publication status updated"))


@admin_bp.route("/crud", methods=["GET", "POST"])
def crud():
    t = request.args.get("t", "stories")
    if t not in CRUD_CONFIG:
        t = "stories"
    cfg = CRUD_CONFIG[t]
    label = cfg["label"]
    main = cfg["main"]
    F = cfg["fields"]
    id_ = _int(request.args.get("id") or request.form.get("id"))
    a = request.args.get("a", "list")
    err = request.args.get("err", "")
    field_errors = {}
    row = None
    lookups = _lookup_options()

    if request.method == "POST":
        if not csrf_ok():
            err = "Your session token expired or mismatched. Please review and save again."
            a = "edit" if id_ else ("new" if request.form.get("do") != "delete" else "list")
            row = request.form.to_dict()
        elif request.form.get("do") == "delete":
            del_id = _int(request.form.get("id"))
            qexec(f"DELETE FROM {t} WHERE id=%s", [del_id])
            return redirect(url_for("admin.crud", t=t, ok="Deleted"))
        else:
            existing_row = qone(f"SELECT * FROM {t} WHERE id=%s", [id_]) if id_ else {}
            if id_ and not existing_row:
                return _render_admin("notfound.html", label, msg="Record not found.", heading="",
                                     back_url=url_for("admin.crud", t=t), back_text="Back to " + label), 404

            cols, vals = [], []
            form_snapshot = request.form.to_dict()
            for k, (flabel, fkind, fmeta) in F.items():
                if fkind == "image":
                    fname, uerr = upload_validated(k, kind="image")
                    if uerr:
                        field_errors[k] = uerr
                    url_val = request.form.get(k + "_url", "").strip()
                    if url_val and not is_safe_url(url_val):
                        field_errors[k] = "Image URL must start with http://, https://, or /."
                    elif fname:
                        cols.append(k); vals.append(fname)
                    elif request.form.get(k + "_clear") == "1":
                        cols.append(k); vals.append(None)
                    elif url_val:
                        cols.append(k); vals.append(url_val)
                    continue

                if fkind == "audio":
                    aname, aerr = upload_validated(k + "_file", kind="audio")
                    if aerr:
                        field_errors[k] = aerr
                    url_val = request.form.get(k, "").strip()
                    if url_val and not is_safe_url(url_val):
                        field_errors[k] = "Audio URL must start with http://, https://, or /."
                    elif aname:
                        cols.append(k); vals.append(aname)
                    else:
                        cols.append(k); vals.append(url_val or None)
                    continue

                if fkind == "bool":
                    v = 1 if request.form.get(k) in ("1", "on", "true", "yes") else 0
                    cols.append(k); vals.append(v)
                    continue

                raw_v = request.form.get(k, "").strip()
                if fmeta.get("required") and raw_v == "":
                    field_errors[k] = f"{flabel} is required."

                if fkind in ("cat", "period", "place_type", "place", "story", "character", "dyn_parent"):
                    iv = _int(raw_v, 0)
                    if fkind == "cat" and fmeta.get("required") and iv <= 0:
                        field_errors[k] = "Please select a valid category."
                    v = None if (iv <= 0 and not fmeta.get("required")) else iv
                elif fkind == "int":
                    v = _int(raw_v, fmeta.get("default", 0))
                elif fkind == "float":
                    fv = _float_or_none(raw_v)
                    if fv == "INVALID":
                        field_errors[k] = f"{flabel} must be a valid number."
                        v = None
                    else:
                        v = fv
                        if k == "lat" and v is not None and not (-90 <= v <= 90):
                            field_errors[k] = "Latitude must be between -90 and 90."
                        if k == "lng" and v is not None and not (-180 <= v <= 180):
                            field_errors[k] = "Longitude must be between -180 and 180."
                elif fkind == "sources":
                    v = sources_to_json(raw_v)
                elif k == "slug":
                    base_slug = raw_v or request.form.get(main, "")
                    v = _slugify(base_slug)
                    if not v and t in ("categories",):
                        field_errors[k] = "Slug cannot be empty (use letters, numbers, or hyphens)."
                else:
                    v = raw_v

                cols.append(k); vals.append(v)

            # Sync legacy/bilingual shadow columns so older queries stay aligned
            if t == "stories":
                cols += ["summary_en"]
                vals += [request.form.get("summary", "").strip()]
            elif t == "characters":
                cols += ["intro_en", "background_en", "personality_en"]
                vals += [
                    request.form.get("intro", "").strip(),
                    request.form.get("background", "").strip(),
                    request.form.get("personality", "").strip(),
                ]
            elif t == "places":
                cols += ["description_en"]
                vals += [request.form.get("description", "").strip()]
            elif t == "categories":
                cols += ["description_en"]
                vals += [request.form.get("description", "").strip()]

            if field_errors:
                err = "Please fix the highlighted validation errors below."
                a = "edit" if id_ else "new"
                row = dict(existing_row) if existing_row else {}
                row.update(form_snapshot)
            else:
                try:
                    if id_:
                        set_sql = ",".join(f"{c}=%s" for c in cols)
                        qexec(f"UPDATE {t} SET {set_sql} WHERE id=%s", vals + [id_])
                        saved_id = id_
                    else:
                        ph = ",".join(["%s"] * len(cols))
                        saved_id = qexec(f"INSERT INTO {t} ({','.join(cols)}) VALUES ({ph})", vals)

                    # Keep homepage featured story setting in sync if story is marked featured
                    if t == "stories" and request.form.get("is_featured") in ("1", "on", "true"):
                        qexec("UPDATE stories SET is_featured=0 WHERE id!=%s", [saved_id])
                        upsert_setting("featured_story_id", str(saved_id))
                        g.pop("settings", None)

                    return redirect(url_for("admin.crud", t=t, ok="Saved successfully"))
                except Exception as exc:
                    msg = str(exc)
                    if "Duplicate" in msg or "UNIQUE" in msg:
                        err = "A record with this unique value (such as slug or name) already exists."
                    else:
                        err = f"Could not save record: {msg}"
                    a = "edit" if id_ else "new"
                    row = dict(existing_row) if existing_row else {}
                    row.update(form_snapshot)

    if a in ("new", "edit"):
        if a == "edit" and row is None:
            row = qone(f"SELECT * FROM {t} WHERE id=%s", [id_])
            if not row:
                return _render_admin("notfound.html", label, msg="Record not found.", heading="",
                                     back_url=url_for("admin.crud", t=t), back_text="Back to " + label), 404
        if a == "new" and row is None:
            row = {k: fmeta.get("default", "") for k, (_, _, fmeta) in F.items() if "default" in fmeta}
        # Present JSON sources as readable lines in textarea
        if "sources_json" in F and row.get("sources_json"):
            row = dict(row)
            row["sources_json"] = format_sources_text(row.get("sources_json"))
        return _render_admin(
            "admin/crud.html", label, t=t, label=label, cfg=cfg, main=main, F=F,
            a=a, id_=id_, err=err, ok=request.args.get("ok", ""), row=row,
            field_errors=field_errors, lookups=lookups,
        )

    rows = qall(f"SELECT * FROM {t} ORDER BY id DESC")
    lookup_maps = {
        "category_id": {c["id"]: c["name"] for c in lookups["cat"]},
        "period_id": {p["id"]: p["name"] for p in lookups["period"]},
        "place_id": {p["id"]: p["name"] for p in lookups["place"]},
        "story_id": {s["id"]: s["name"] for s in lookups["story"]},
        "character_id": {c["id"]: c["name"] for c in lookups["character"]},
    }
    return _render_admin(
        "admin/crud.html", label, t=t, label=label, cfg=cfg, main=main, F=F,
        a="list", err=err, ok=request.args.get("ok", ""), rows=rows,
        lookup_maps=lookup_maps, lookups=lookups,
    )


@admin_bp.route("/story/<int:story_id>/chapters", methods=["GET", "POST"])
def story_chapters(story_id):
    story = qone("SELECT * FROM stories WHERE id=%s", [story_id])
    if not story:
        return _render_admin("notfound.html", "Not found", msg="Story not found.", heading="",
                             back_url=url_for("admin.crud", t="stories"), back_text="Back to Stories"), 404
    err = ""
    ok = request.args.get("ok", "")
    places = qall("SELECT id, name FROM places ORDER BY sort_order, name")

    if request.method == "POST":
        if not csrf_ok():
            err = "Session expired. Please submit again."
        else:
            do = request.form.get("do", "save")
            cid = _int(request.form.get("chapter_id"))
            if do == "delete" and cid:
                qexec("DELETE FROM story_chapters WHERE id=%s AND story_id=%s", [cid, story_id])
                return redirect(url_for("admin.story_chapters", story_id=story_id, ok="Chapter deleted"))

            title_en = request.form.get("title_en", "").strip()
            title_hi = request.form.get("title_hi", "").strip()
            content_en = request.form.get("content_en", "").strip()
            content_hi = request.form.get("content_hi", "").strip()
            ch_order = max(1, _int(request.form.get("chapter_order"), 1))
            date_lbl = request.form.get("event_date_label", "").strip()
            place_id = _int(request.form.get("place_id")) or None
            unc_note = request.form.get("uncertainty_note", "").strip()

            img_name, img_err = upload_validated("image_file", kind="image")
            aud_en, aen_err = upload_validated("audio_en_file", kind="audio")
            aud_hi, ahi_err = upload_validated("audio_hi_file", kind="audio")
            img_url = request.form.get("image", "").strip()
            aud_en_url = request.form.get("audio_url_en", "").strip()
            aud_hi_url = request.form.get("audio_url_hi", "").strip()

            if not title_en:
                err = "Chapter English title is required."
            elif img_err or aen_err or ahi_err:
                err = img_err or aen_err or ahi_err
            elif not is_safe_url(img_url) or not is_safe_url(aud_en_url) or not is_safe_url(aud_hi_url):
                err = "Media URLs must start with http://, https://, or /."
            else:
                final_img = img_name or img_url or None
                final_aen = aud_en or aud_en_url or None
                final_ahi = aud_hi or aud_hi_url or None
                if cid:
                    qexec(
                        "UPDATE story_chapters SET chapter_order=%s,title_en=%s,title_hi=%s,content_en=%s,content_hi=%s,"
                        "event_date_label=%s,place_id=%s,image=%s,audio_url_en=%s,audio_url_hi=%s,uncertainty_note=%s "
                        "WHERE id=%s AND story_id=%s",
                        [ch_order, title_en, title_hi, content_en, content_hi, date_lbl, place_id,
                         final_img, final_aen, final_ahi, unc_note, cid, story_id],
                    )
                else:
                    qexec(
                        "INSERT INTO story_chapters (story_id,chapter_order,title_en,title_hi,content_en,content_hi,"
                        "event_date_label,place_id,image,audio_url_en,audio_url_hi,uncertainty_note) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                        [story_id, ch_order, title_en, title_hi, content_en, content_hi, date_lbl, place_id,
                         final_img, final_aen, final_ahi, unc_note],
                    )
                return redirect(url_for("admin.story_chapters", story_id=story_id, ok="Chapter saved"))

    chapters = qall("SELECT * FROM story_chapters WHERE story_id=%s ORDER BY chapter_order, id", [story_id])
    edit_id = _int(request.args.get("edit"))
    editing = next((c for c in chapters if c["id"] == edit_id), None)
    return _render_admin(
        "admin/chapters.html", f"Chapters: {story['title']}",
        story=story, chapters=chapters, places=places, editing=editing, ok=ok, err=err,
    )


@admin_bp.route("/journey/<int:journey_id>/stops", methods=["GET", "POST"])
def journey_stops(journey_id):
    journey = qone("SELECT * FROM journeys WHERE id=%s", [journey_id])
    if not journey:
        return _render_admin("notfound.html", "Not found", msg="Journey not found.", heading="",
                             back_url=url_for("admin.crud", t="journeys"), back_text="Back to Journeys"), 404
    err = ""
    ok = request.args.get("ok", "")
    places = qall("SELECT id, name FROM places ORDER BY sort_order, name")

    if request.method == "POST":
        if not csrf_ok():
            err = "Session expired. Please submit again."
        else:
            do = request.form.get("do", "save")
            sid = _int(request.form.get("stop_id"))
            if do == "delete" and sid:
                qexec("DELETE FROM journey_stops WHERE id=%s AND journey_id=%s", [sid, journey_id])
                return redirect(url_for("admin.journey_stops", journey_id=journey_id, ok="Stop deleted"))
            place_id = _int(request.form.get("place_id"))
            stop_order = max(1, _int(request.form.get("stop_order"), 1))
            title_en = request.form.get("title_en", "").strip()
            title_hi = request.form.get("title_hi", "").strip()
            notes_en = request.form.get("notes_en", "").strip()
            notes_hi = request.form.get("notes_hi", "").strip()
            is_unc = 1 if request.form.get("is_uncertain") in ("1", "on", "true") else 0
            if not place_id:
                err = "Please select a place for this stop."
            else:
                if sid:
                    qexec(
                        "UPDATE journey_stops SET stop_order=%s,place_id=%s,title_en=%s,title_hi=%s,notes_en=%s,notes_hi=%s,is_uncertain=%s "
                        "WHERE id=%s AND journey_id=%s",
                        [stop_order, place_id, title_en, title_hi, notes_en, notes_hi, is_unc, sid, journey_id],
                    )
                else:
                    qexec(
                        "INSERT INTO journey_stops (journey_id,stop_order,place_id,title_en,title_hi,notes_en,notes_hi,is_uncertain) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                        [journey_id, stop_order, place_id, title_en, title_hi, notes_en, notes_hi, is_unc],
                    )
                return redirect(url_for("admin.journey_stops", journey_id=journey_id, ok="Stop saved"))

    stops = qall(
        "SELECT js.*, p.name place_name FROM journey_stops js LEFT JOIN places p ON p.id=js.place_id "
        "WHERE js.journey_id=%s ORDER BY js.stop_order, js.id",
        [journey_id],
    )
    edit_id = _int(request.args.get("edit"))
    editing = next((s for s in stops if s["id"] == edit_id), None)
    return _render_admin(
        "admin/stops.html", f"Stops: {journey['title_en']}",
        journey=journey, stops=stops, places=places, editing=editing, ok=ok, err=err,
    )


@admin_bp.route("/media", methods=["GET", "POST"])
def media():
    err = ""
    ok = request.args.get("ok", "")
    edit_id = _int(request.args.get("edit"))

    if request.method == "POST":
        if not csrf_ok():
            err = "Session expired. Please reload and try again."
        else:
            do = request.form.get("do", "save")
            mid = _int(request.form.get("id"))
            if do == "delete" and mid:
                qexec("DELETE FROM media_assets WHERE id=%s", [mid])
                return redirect(url_for("admin.media", ok="Media item deleted"))

            entity_type = request.form.get("entity_type", "general").strip()
            entity_id = _int(request.form.get("entity_id"), 0)
            title = request.form.get("title", "").strip()
            alt_text = request.form.get("alt_text", "").strip()
            caption_en = request.form.get("caption_en", "").strip()
            caption_hi = request.form.get("caption_hi", "").strip()
            attribution = request.form.get("attribution", "").strip()
            source_name = request.form.get("source_name", "").strip()
            source_url = request.form.get("source_url", "").strip()
            license_name = request.form.get("license_name", "").strip()
            license_url = request.form.get("license_url", "").strip()
            usage_notes = request.form.get("usage_notes", "").strip()
            sort_order = _int(request.form.get("sort_order"), 0)
            is_primary = 1 if request.form.get("is_primary") in ("1", "on", "true") else 0
            ext_url = request.form.get("external_url", "").strip()

            fname, uerr = upload_validated("image_file", kind="image")
            if uerr:
                err = uerr
            elif not is_safe_url(ext_url) or not is_safe_url(source_url) or not is_safe_url(license_url):
                err = "URLs must start with http://, https://, or /."
            elif not mid and not fname and not ext_url:
                err = "Upload an image file or provide an Image URL."
            elif not alt_text:
                err = "Alt text is required for accessibility."
            else:
                if mid:
                    existing = qone("SELECT * FROM media_assets WHERE id=%s", [mid])
                    final_file = fname or (existing["file_path"] if existing else None)
                    qexec(
                        "UPDATE media_assets SET entity_type=%s,entity_id=%s,file_path=%s,external_url=%s,title=%s,"
                        "alt_text=%s,caption_en=%s,caption_hi=%s,attribution=%s,source_name=%s,source_url=%s,"
                        "license_name=%s,license_url=%s,usage_notes=%s,sort_order=%s,is_primary=%s WHERE id=%s",
                        [entity_type, entity_id, final_file, ext_url or None, title, alt_text, caption_en, caption_hi,
                         attribution, source_name, source_url, license_name, license_url, usage_notes, sort_order, is_primary, mid],
                    )
                else:
                    qexec(
                        "INSERT INTO media_assets (entity_type,entity_id,file_path,external_url,title,alt_text,caption_en,"
                        "caption_hi,attribution,source_name,source_url,license_name,license_url,usage_notes,sort_order,is_primary) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                        [entity_type, entity_id, fname, ext_url or None, title, alt_text, caption_en, caption_hi,
                         attribution, source_name, source_url, license_name, license_url, usage_notes, sort_order, is_primary],
                    )
                return redirect(url_for("admin.media", ok="Media asset saved"))

    rows = qall("SELECT * FROM media_assets ORDER BY is_primary DESC, sort_order, id DESC")
    editing = next((r for r in rows if r["id"] == edit_id), None)
    entities = {
        "place": qall("SELECT id, name FROM places ORDER BY name"),
        "character": qall("SELECT id, name FROM characters ORDER BY name"),
        "story": qall("SELECT id, title AS name FROM stories ORDER BY title"),
        "category": qall("SELECT id, name FROM categories ORDER BY name"),
    }
    return _render_admin("admin/media.html", "Media & Images", rows=rows, editing=editing, entities=entities, ok=ok, err=err)


@admin_bp.route("/feedback", methods=["GET", "POST"])
def feedback():
    ok = request.args.get("ok", "")
    err = ""
    if request.method == "POST":
        if not csrf_ok():
            err = "Session expired. Please reload and try again."
        else:
            fid = _int(request.form.get("id"))
            do = request.form.get("do", "update")
            if do == "delete" and fid:
                qexec("DELETE FROM feedback_reports WHERE id=%s", [fid])
                return redirect(url_for("admin.feedback", ok="Report deleted"))
            status = request.form.get("status", "open")
            if status not in ("open", "in_review", "resolved", "dismissed"):
                status = "open"
            notes = request.form.get("admin_notes", "").strip()
            qexec("UPDATE feedback_reports SET status=%s, admin_notes=%s WHERE id=%s", [status, notes, fid])
            return redirect(url_for("admin.feedback", ok="Feedback status updated"))
    status_filter = request.args.get("status", "")
    if status_filter in ("open", "in_review", "resolved", "dismissed"):
        rows = qall("SELECT * FROM feedback_reports WHERE status=%s ORDER BY id DESC", [status_filter])
    else:
        rows = qall("SELECT * FROM feedback_reports ORDER BY CASE WHEN status='open' THEN 0 WHEN status='in_review' THEN 1 ELSE 2 END, id DESC")
    return _render_admin("admin/feedback.html", "Feedback Reports", rows=rows, status_filter=status_filter, ok=ok, err=err)


@admin_bp.route("/users", methods=["GET", "POST"])
def users():
    err = ""
    if request.method == "POST":
        if not csrf_ok():
            err = "Session expired. Please reload and try again."
        else:
            i = _int(request.form.get("id"))
            if i != int(user()["id"]):
                qexec("UPDATE users SET blocked=1-blocked WHERE id=%s AND role='user'", [i])
            return redirect(url_for("admin.users", ok="User status updated"))
    rows = qall("SELECT id,name,email,role,blocked,created_at FROM users ORDER BY id DESC")
    return _render_admin("admin/users.html", "Users", rows=rows, ok=request.args.get("ok", ""), err=err)


@admin_bp.route("/settings", methods=["GET", "POST"])
def settings():
    ok = request.args.get("ok", "")
    err = ""
    if request.method == "POST":
        if not csrf_ok():
            err = "Session expired. Please reload and try again."
        else:
            do = request.form.get("do", "")
            if do == "site":
                keys = (
                    "site_name", "tagline",
                    "hero_heading_en", "hero_heading_hi", "hero_subtitle_en", "hero_subtitle_hi",
                    "featured_story_id", "featured_character_id", "featured_place_id",
                    "featured_badge_en", "featured_badge_hi", "featured_note_en", "featured_note_hi",
                    "stories_title", "stories_intro", "places_title", "places_intro",
                    "characters_title", "characters_intro", "timeline_title", "timeline_intro",
                    "map_title", "map_intro", "quiz_title", "quiz_intro",
                    "audio_default_rate", "audio_tts_enabled",
                )
                for k in keys:
                    if k in request.form:
                        upsert_setting(k, request.form.get(k, "").strip())
                g.pop("settings", None)
                return redirect(url_for("admin.settings", ok="Site, homepage & UI settings saved."))
            elif do == "pw":
                u = qone("SELECT id, password FROM users WHERE id=%s", [user()["id"]])
                if not u or not verify_password(request.form.get("old", ""), u["password"]):
                    err = "Current password is wrong."
                elif len(request.form.get("new", "").encode("utf-8")) < 8:
                    err = "New password needs at least 8 characters."
                else:
                    qexec("UPDATE users SET password=%s WHERE id=%s", [hash_password(request.form["new"]), u["id"]])
                    return redirect(url_for("admin.settings", ok="Admin password changed."))
    stories = qall("SELECT id, title FROM stories ORDER BY timeline_order, id")
    chars = qall("SELECT id, name FROM characters ORDER BY sort_order, id")
    places = qall("SELECT id, name FROM places ORDER BY sort_order, id")
    return _render_admin("admin/settings.html", "Homepage & Settings", stories=stories, chars=chars, places=places, ok=ok, err=err)
