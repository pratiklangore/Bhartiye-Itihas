"""Helper functions, validation, artwork fallbacks, and bilingual/media utilities."""
import json
import math
import os
import re
import secrets
from datetime import datetime
from flask import g, redirect, request, session, url_for
from markupsafe import Markup, escape
import config
from db import qall


# ---------- session / login / guest ----------
def user():
    return session.get("u")


def guest_token():
    tok = session.get("guest_tok")
    if not tok:
        tok = secrets.token_hex(16)
        session["guest_tok"] = tok
    return tok


def csrf():
    if not session.get("t"):
        session["t"] = secrets.token_hex(16)
    return session["t"]


def csrf_ok():
    t = request.form.get("_t") or request.headers.get("X-CSRF-Token")
    return bool(t) and secrets.compare_digest(str(t), str(session.get("t", "")))


def need_login():
    if not user():
        return redirect(url_for("login", next=request.full_path.rstrip("?")))
    return None


def need_admin():
    u = user()
    if not u or u.get("role") != "admin":
        return redirect(url_for("login", admin=1, next=request.full_path.rstrip("?")))
    return None


# ---------- passwords ----------
def hash_password(p):
    try:
        import bcrypt
        return bcrypt.hashpw(p.encode("utf-8"), bcrypt.gensalt(10)).decode("utf-8").replace("$2b$", "$2y$", 1)
    except ImportError:
        from werkzeug.security import generate_password_hash
        return generate_password_hash(p)


def verify_password(p, h):
    if not h:
        return False
    if h.startswith("$2"):
        import bcrypt
        return bcrypt.checkpw(p.encode("utf-8"), h.replace("$2y$", "$2b$", 1).encode("utf-8"))
    from werkzeug.security import check_password_hash
    return check_password_hash(h, p)


# ---------- text & formatting helpers ----------
def wc(t):
    return len((t or "").split())


def mins(t):
    return max(1, math.ceil(wc(t) / 200))


def split_scenes(content):
    text = (content or "").replace("\r", "")
    parts = re.split(r"[\n\x0b\x0c\x85\u2028\u2029]-{3,}[\n\x0b\x0c\x85\u2028\u2029]", text)
    return [x.strip() for x in parts if x.strip() != ""]


def nl2br(s):
    return Markup(re.sub(r"(\r\n|\n\r|\n|\r)", r"<br />\1", str(escape(s if s is not None else ""))))


def fdate(v, fmt="%d %b %Y"):
    if v is None or v == "":
        return ""
    if isinstance(v, str):
        try:
            v = datetime.fromisoformat(v.replace("T", " ")[:19])
        except ValueError:
            return v[:10]
    return v.strftime(fmt)


def php_round(x):
    return int(math.floor(x + 0.5))


def trim_width(s, n):
    s = "" if s is None else str(s)
    return s if len(s) <= n else s[: max(0, n - 3)] + "..."


def json_for_script(obj):
    # Database drivers can return native datetime/date objects. They are not
    # JSON values, so convert them to ISO 8601 strings before embedding data in
    # a template (for example, the map payload's media.created_at field).
    def json_default(value):
        if isinstance(value, datetime):
            return value.isoformat()
        raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")

    s = json.dumps(obj, ensure_ascii=False, default=json_default)
    return Markup(
        s.replace("<", "\\u003C")
        .replace(">", "\\u003E")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def setting(k, d=""):
    if "settings" not in g:
        try:
            g.settings = {r["k"]: r["v"] for r in qall("SELECT k,v FROM settings")}
        except Exception:
            g.settings = {}
    v = g.settings.get(k)
    return d if v is None or v == "" else v


def bilingual(row, base, lang="en"):
    if not row:
        return ""
    if lang == "hi":
        v = row.get(f"{base}_hi")
        if v:
            return v
    return row.get(f"{base}_en") or row.get(base) or ""


def parse_sources(raw):
    """Parse sources from JSON string or 'Label | URL' lines."""
    if not raw:
        return []
    if isinstance(raw, list):
        return raw
    txt = str(raw).strip()
    if not txt:
        return []
    if txt.startswith("["):
        try:
            data = json.loads(txt)
            if isinstance(data, list):
                out = []
                for item in data:
                    if isinstance(item, dict):
                        out.append({
                            "label": str(item.get("label") or item.get("title") or item.get("url") or "").strip(),
                            "url": str(item.get("url") or "").strip(),
                            "note": str(item.get("note") or "").strip(),
                        })
                    elif isinstance(item, str) and item.strip():
                        out.append({"label": item.strip(), "url": "", "note": ""})
                return [x for x in out if x["label"] or x["url"]]
        except Exception:
            pass
    out = []
    for line in txt.splitlines():
        line = line.strip()
        if not line:
            continue
        if "|" in line:
            parts = [p.strip() for p in line.split("|", 2)]
            out.append({
                "label": parts[0],
                "url": parts[1] if len(parts) > 1 else "",
                "note": parts[2] if len(parts) > 2 else "",
            })
        elif line.startswith("http://") or line.startswith("https://"):
            out.append({"label": line, "url": line, "note": ""})
        else:
            out.append({"label": line, "url": "", "note": ""})
    return out


def format_sources_text(raw):
    items = parse_sources(raw)
    lines = []
    for it in items:
        if it.get("url") and it.get("note"):
            lines.append(f"{it['label']} | {it['url']} | {it['note']}")
        elif it.get("url"):
            lines.append(f"{it['label']} | {it['url']}")
        else:
            lines.append(it.get("label", ""))
    return "\n".join(lines)


def sources_to_json(text):
    return json.dumps(parse_sources(text), ensure_ascii=False)


def parse_id_list(raw):
    if not raw:
        return []
    out = []
    for part in str(raw).split(","):
        part = part.strip()
        if part.isdigit():
            out.append(int(part))
    return out


# ---------- uploads & validation ----------
def _is_image(head, ext):
    if head[:3] == b"\xff\xd8\xff":
        return ext in ("jpg", "jpeg")
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return ext == "png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return ext == "webp"
    return False


def _is_audio(head, ext):
    if ext == "mp3":
        return head[:3] == b"ID3" or (len(head) >= 2 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0)
    if ext == "wav":
        return head[:4] == b"RIFF" and head[8:12] == b"WAVE"
    if ext == "ogg":
        return head[:4] == b"OggS"
    if ext == "m4a":
        return head[4:8] == b"ftyp"
    return False


def upload_validated(key, kind="image"):
    """Validate and save an uploaded image or audio file.

    Returns (relative_name_or_None, error_message_or_None).
    """
    f = request.files.get(key)
    if not f or not f.filename:
        return None, None
    ext = f.filename.rsplit(".", 1)[-1].lower() if "." in f.filename else ""
    data = f.read()
    if not data:
        return None, "Uploaded file is empty."

    if kind == "image":
        if ext not in ("jpg", "jpeg", "png", "webp"):
            return None, "Image must be JPG, JPEG, PNG, or WEBP."
        if len(data) > config.MAX_IMAGE_BYTES:
            return None, f"Image exceeds {config.MAX_IMAGE_BYTES // (1024 * 1024)} MB limit."
        if not _is_image(data[:16], ext):
            return None, "Uploaded file content does not match a valid JPG/PNG/WEBP image."
        os.makedirs(config.UPLOAD_DIR, exist_ok=True)
        name = secrets.token_hex(8) + "." + ext
        with open(os.path.join(config.UPLOAD_DIR, name), "wb") as out:
            out.write(data)
        return name, None

    if kind == "audio":
        if ext not in ("mp3", "wav", "ogg", "m4a"):
            return None, "Audio must be MP3, WAV, OGG, or M4A."
        if len(data) > config.MAX_AUDIO_BYTES:
            return None, f"Audio exceeds {config.MAX_AUDIO_BYTES // (1024 * 1024)} MB limit."
        if not _is_audio(data[:16], ext):
            return None, "Uploaded audio file header is invalid or unsupported."
        os.makedirs(config.AUDIO_UPLOAD_DIR, exist_ok=True)
        name = secrets.token_hex(8) + "." + ext
        with open(os.path.join(config.AUDIO_UPLOAD_DIR, name), "wb") as out:
            out.write(data)
        return "audio/" + name, None

    return None, "Unsupported upload type."


def upload(key):
    """Backward-compatible wrapper returning filename or None."""
    name, _err = upload_validated(key, kind="image")
    return name


def media_src(path_or_url):
    if not path_or_url:
        return ""
    s = str(path_or_url).strip()
    if s.startswith(("http://", "https://", "/")):
        return s
    return "/uploads/" + s.lstrip("/")


def is_safe_url(val):
    if not val:
        return True
    s = str(val).strip()
    return s.startswith(("http://", "https://", "/"))


# ---------- artwork (SVG fallbacks preserved) ----------
def art(cid):
    P = [
        ["#5a1a12", "#e07b17", "#2a0f0a"],
        ["#1b2a4a", "#c9a24b", "#0b1226"],
        ["#7a2a0a", "#f0a030", "#2a0d04"],
        ["#3a0f2a", "#d9572b", "#14050f"],
    ]
    i = int(cid or 1)
    k = (i - 1 + 400) % 4
    p = P[k]
    if k == 0:
        f = '<path d="M110 340V262l22-16 8-34 8 34 22 16v78zM60 340v-60l14-10 8-26 8 26 14 10v60z" fill="#000" opacity=".8"/><path d="M300 250q60-60 120 0" stroke="#000" stroke-width="4" fill="none" opacity=".7"/><path d="M300 250h120" stroke="#000" stroke-width="2" opacity=".7"/>'
    elif k == 1:
        f = '<g transform="translate(150 272)" stroke="#000" stroke-width="5" fill="none" opacity=".85"><circle r="50"/><circle r="9"/><path d="M-50 0H50M0-50V50M-35-35L35 35M35-35L-35 35"/></g><path d="M230 300h200l-20-30h-160z" fill="#000" opacity=".8"/>'
    else:
        f = '<path d="M40 340V236h26v-14h18v14h26v-14h18v14h26v-14h18v14h26v100zM260 340V268h110v72z" fill="#000" opacity=".82"/><path d="M118 236v-34l12-10 12 10v34z" fill="#000" opacity=".85"/>'
    return Markup(
        '<svg viewBox="0 0 600 340" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Illustration"><defs><linearGradient id="g'
        + str(i)
        + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="'
        + p[0]
        + '"/><stop offset="1" stop-color="'
        + p[1]
        + '"/></linearGradient></defs><rect width="600" height="340" fill="url(#g'
        + str(i)
        + ')"/><circle cx="450" cy="120" r="52" fill="#ffe3a3" opacity=".92"/><circle cx="450" cy="120" r="82" fill="none" stroke="#ffe3a3" stroke-opacity=".28"/><path d="M0 260l90-70 70 50 90-90 100 100 80-60 170 90v60H0z" fill="'
        + p[2]
        + '" opacity=".7"/>'
        + f
        + "</svg>"
    )


def charart(id_, cid):
    i = int(id_ or 1)
    k = (int(cid or 1) - 1 + 400) % 4
    robe = ["#8e1b2c", "#1f5a73", "#2f6b3a", "#6b2a7a", "#a65a12", "#14456b"][i % 6]
    skin = ["#c98e5e", "#b97d4f", "#d49a68"][i % 3]
    if k < 2:
        top = '<path d="M150 118l12-40 22 22 16-34 16 34 22-22 12 40z" fill="#e0b343" stroke="#7a5412" stroke-width="2"/><circle cx="200" cy="96" r="7" fill="#c0282d"/>'
    else:
        top = '<ellipse cx="200" cy="108" rx="62" ry="38" fill="#e07b17" stroke="#7a3a08" stroke-width="2"/><path d="M146 116q54 22 108 0" fill="none" stroke="#a24a0a" stroke-width="3"/><path d="M200 70l8 24-8 8-8-8z" fill="#e0b343"/><circle cx="200" cy="96" r="5" fill="#c0282d"/>'
    mu = '<path d="M172 176q28 14 56 0" fill="none" stroke="#1a0f08" stroke-width="5" stroke-linecap="round"/>' if k >= 2 else ""
    s = (
        '<svg viewBox="0 0 400 480" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Portrait"><defs><linearGradient id="b'
        + str(i)
        + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a1b0b"/><stop offset="1" stop-color="#150a05"/></linearGradient><radialGradient id="h'
        + str(i)
        + '"><stop offset="0" stop-color="#ffe9a8" stop-opacity=".95"/><stop offset=".6" stop-color="#e0b343" stop-opacity=".45"/><stop offset="1" stop-color="#e0b343" stop-opacity="0"/></radialGradient></defs>'
        + '<rect width="400" height="480" fill="url(#b'
        + str(i)
        + ')"/><path d="M40 480V190q0-150 160-150t160 150v290z" fill="#22110a" stroke="#c9a24b" stroke-width="3"/><path d="M62 480V196q0-130 138-130t138 130v284z" fill="none" stroke="#c9a24b" stroke-opacity=".4"/>'
        + '<circle cx="200" cy="150" r="118" fill="url(#h'
        + str(i)
        + ')"/>'
        + '<path d="M70 480q0-120 130-130t130 130z" fill="'
        + robe
        + '"/><path d="M200 350v130M150 372q-30 40-34 108M250 372q30 40 34 108" stroke="#000" stroke-opacity=".28" stroke-width="3" fill="none"/><path d="M200 352l-40 18q-6 14 0 30" fill="none" stroke="#e0b343" stroke-width="5"/>'
        + '<path d="M146 358q54 54 108 0" fill="none" stroke="#e0b343" stroke-width="7"/><circle cx="200" cy="396" r="9" fill="#c0282d" stroke="#e0b343" stroke-width="3"/><rect x="182" y="260" width="36" height="92" rx="14" fill="'
        + skin
        + '"/>'
        + '<ellipse cx="200" cy="190" rx="52" ry="68" fill="'
        + skin
        + '"/><ellipse cx="148" cy="196" rx="8" ry="16" fill="'
        + skin
        + '"/><ellipse cx="252" cy="196" rx="8" ry="16" fill="'
        + skin
        + '"/>'
        + top
        + '<path d="M170 168q14-8 26 0M204 168q14-8 26 0" stroke="#1a0f08" stroke-width="4" fill="none" stroke-linecap="round"/><path d="M172 184q12-7 24 0q-12 7-24 0zM204 184q12-7 24 0q-12 7-24 0z" fill="#fff4dc" stroke="#1a0f08" stroke-width="2"/><circle cx="184" cy="184" r="3.4" fill="#1a0f08"/><circle cx="216" cy="184" r="3.4" fill="#1a0f08"/>'
        + '<path d="M200 190v22q-6 4 0 6" stroke="#7a4a2a" stroke-width="3" fill="none"/>'
        + mu
        + '<path d="M184 226q16 9 32 0" stroke="#8e2a2a" stroke-width="4" fill="none" stroke-linecap="round"/><rect x="196" y="146" width="8" height="18" rx="4" fill="#c0282d"/></svg>'
    )
    return Markup(s)


def pic(r, cid, alt=""):
    if r and r.get("image"):
        src = media_src(r["image"])
        return Markup('<img src="%s" alt="%s" loading="lazy">' % (escape(src), escape(alt)))
    return art(cid or 1)


def cpic(c):
    if c and c.get("image"):
        src = media_src(c["image"])
        return Markup('<img src="%s" alt="%s" loading="lazy">' % (escape(src), escape(c.get("name", "Character"))))
    return charart(c.get("id", 1), c.get("category_id", 1))
