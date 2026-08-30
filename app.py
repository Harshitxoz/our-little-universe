import os
import secrets
import string
from datetime import datetime
from functools import wraps
from io import BytesIO

from bson import ObjectId
from dotenv import load_dotenv
from flask import (
    Flask, abort, flash, jsonify, redirect, render_template,
    request, send_file, session, url_for
)
from gridfs import GridFS
from pymongo import MongoClient, ASCENDING, DESCENDING
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-in-production")
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

MONGO_URI = os.getenv("MONGO_URI", "")
DB_NAME = os.getenv("MONGO_DB_NAME", "our_little_universe")

if not MONGO_URI:
    raise RuntimeError("MONGO_URI is missing. Copy .env.example to .env and configure it.")

client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=10000)
db = client[DB_NAME]

users = db.users
photos = db.photos
invites = db.invites
settings = db.settings
favorites_col = db.favorites
fs = GridFS(db)

users.create_index([("username", ASCENDING)], unique=True)
users.create_index([("role", ASCENDING)])
photos.create_index([("category", ASCENDING), ("year", DESCENDING), ("photo_date", DESCENDING)])
photos.create_index([("created_at", DESCENDING)])
invites.create_index([("code", ASCENDING)], unique=True)
invites.create_index([("created_at", DESCENDING)])
favorites_col.create_index([("user_id", ASCENDING), ("photo_id", ASCENDING)])

CATEGORIES = {
    "together": {"name": "Together", "icon": "♡", "accent": "rose"},
    "funny": {"name": "Funny", "icon": "☻", "accent": "sun"},
    "special": {"name": "Special Moments", "icon": "✦", "accent": "lavender"},
    "cute": {"name": "Cute & Random", "icon": "✿", "accent": "sage"},
    "trips": {"name": "Trips & Places", "icon": "⌂", "accent": "sky"},
}

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp", "heic", "heif"}
ALLOWED_MIMETYPES = {
    "image/jpeg", "image/png", "image/gif", "image/webp",
    "image/heic", "image/heif"
}
MAX_USERS = 3


def now():
    return datetime.utcnow()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def owner_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login", next=request.path))
        if session.get("role") != "owner":
            flash("Only the owner can manage invitations and the cover photo.", "error")
            return redirect(url_for("index"))
        return view(*args, **kwargs)
    return wrapped


def valid_object_id(value):
    try:
        return ObjectId(value)
    except Exception:
        abort(404)


def allowed_file(upload):
    if not upload or not upload.filename:
        return False
    extension = upload.filename.rsplit(".", 1)[-1].lower() if "." in upload.filename else ""
    return extension in ALLOWED_EXTENSIONS and (
        not upload.mimetype or upload.mimetype in ALLOWED_MIMETYPES
    )


def get_photo_year(photo):
    """Safely determine the year a memory belongs to.

    Prefers the explicit ``year`` field, then falls back to ``photo_date``
    and finally ``created_at`` so older documents without a ``year`` field
    still appear on the correct timeline year.
    """
    year = photo.get("year")
    if year is not None:
        try:
            return int(year)
        except (TypeError, ValueError):
            pass

    for field in ("photo_date", "created_at"):
        value = photo.get(field)
        if value:
            try:
                return value.year
            except AttributeError:
                pass
    return None


def seed_owner():
    username = os.getenv("OWNER_USERNAME", "").strip()
    password = os.getenv("OWNER_PASSWORD", "")

    if not username or not password:
        raise RuntimeError("OWNER_USERNAME and OWNER_PASSWORD are required in .env")

    owner = users.find_one({"role": "owner"})
    if owner:
        return

    users.insert_one({
        "username": username,
        "password_hash": generate_password_hash(password),
        "role": "owner",
        "display_name": os.getenv("OWNER_DISPLAY_NAME", username),
        "created_at": now(),
    })


def ensure_settings():
    if not settings.find_one({"_id": "site"}):
        settings.insert_one({
            "_id": "site",
            "cover_file_id": None,
            "cover_filename": "default-cover.png",
            "cover_type": "image/png",
            "site_title": "Our Little Universe",
            "updated_at": now(),
        })


seed_owner()
ensure_settings()


def get_cover():
    site = settings.find_one({"_id": "site"}) or {}
    return site


def get_counts():
    return {
        key: photos.count_documents({"category": key})
        for key in CATEGORIES
    }


def get_favorite_ids(user_id):
    return {
        fav["photo_id"]
        for fav in favorites_col.find({"user_id": user_id}, {"photo_id": 1})
    }


@app.context_processor
def inject_globals():
    site = get_cover()
    total_users = users.count_documents({})
    favorite_ids = (
        get_favorite_ids(session["user_id"])
        if "user_id" in session else set()
    )
    return {
        "categories": CATEGORIES,
        "current_user": session.get("username"),
        "current_display_name": session.get("display_name"),
        "current_role": session.get("role"),
        "years": list(range(2021, max(datetime.now().year, 2026) + 1)),
        "site": site,
        "user_count": total_users,
        "max_users": MAX_USERS,
        "favorite_ids": favorite_ids,
    }


@app.route("/")
def index():
    if "user_id" not in session:
        return redirect(url_for("login"))

    latest = list(
        photos.find().sort("created_at", DESCENDING).limit(12)
    )

    # Data-driven journey: group every photo by its real year. The year comes
    # from the ``year`` field, or is safely derived from photo_date/created_at
    # for older documents that predate that field.
    years = list(range(2021, max(datetime.now().year, 2026) + 1))

    per_year = {}
    for photo in photos.find().sort([("photo_date", DESCENDING), ("created_at", DESCENDING)]):
        photo_year = get_photo_year(photo)
        if photo_year and photo_year in years:
            entry = per_year.setdefault(photo_year, {"photo": photo, "count": 0})
            entry["count"] += 1

    journey = [
        {"year": year, "photo": per_year[year]["photo"], "count": per_year[year]["count"]}
        for year in years
        if year in per_year
    ]

    counts = get_counts()

    return render_template(
        "index.html",
        latest=latest,
        counts=counts,
        journey=journey,
        years=years,
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = users.find_one({"username": username})

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = str(user["_id"])
            session["username"] = user["username"]
            session["display_name"] = user.get("display_name", user["username"])
            session["role"] = user.get("role", "member")
            flash("Welcome back to your little universe ✨", "success")

            next_url = request.args.get("next")
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            return redirect(url_for("index"))

        flash("Username or password is incorrect.", "error")

    return render_template("login.html")


@app.route("/invite/<code>", methods=["GET", "POST"])
def join(code):
    code = code.strip().upper()
    invite = invites.find_one({"code": code, "used": False})

    if not invite:
        return render_template("join.html", invalid=True, code=code)

    if users.count_documents({}) >= MAX_USERS:
        return render_template("join.html", full=True, code=code)

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        display_name = request.form.get("display_name", "").strip() or username
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if len(username) < 3 or len(username) > 30:
            flash("Username must be between 3 and 30 characters.", "error")
            return redirect(url_for("join", code=code))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("join", code=code))

        if password != confirm:
            flash("Passwords do not match.", "error")
            return redirect(url_for("join", code=code))

        if users.find_one({"username": username}):
            flash("That username is already taken.", "error")
            return redirect(url_for("join", code=code))

        user_doc = {
            "username": username,
            "display_name": display_name,
            "password_hash": generate_password_hash(password),
            "role": "member",
            "created_at": now(),
            "invited_by": invite.get("created_by"),
        }
        result = users.insert_one(user_doc)

        invites.update_one(
            {"_id": invite["_id"], "used": False},
            {"$set": {
                "used": True,
                "used_by": result.inserted_id,
                "used_at": now(),
            }}
        )

        session.clear()
        session["user_id"] = str(result.inserted_id)
        session["username"] = username
        session["display_name"] = display_name
        session["role"] = "member"

        flash("You're officially part of Our Little Universe 🌻", "success")
        return redirect(url_for("index"))

    return render_template("join.html", invalid=False, full=False, code=code)


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/gallery")
@login_required
def gallery_all():
    year = request.args.get("year", "").strip()
    items = list(
        photos.find().sort([("photo_date", DESCENDING), ("created_at", DESCENDING)])
    )
    if year.isdigit():
        target = int(year)
        items = [item for item in items if get_photo_year(item) == target]
    return render_template(
        "gallery.html",
        items=items,
        category=None,
        title="All Photos",
        selected_year=year,
    )


@app.route("/gallery/<category>")
@login_required
def gallery(category):
    if category not in CATEGORIES:
        abort(404)

    year = request.args.get("year", "").strip()
    items = list(
        photos.find({"category": category}).sort(
            [("photo_date", DESCENDING), ("created_at", DESCENDING)]
        )
    )

    if year.isdigit():
        target = int(year)
        items = [item for item in items if get_photo_year(item) == target]

    return render_template(
        "gallery.html",
        items=items,
        category=category,
        title=CATEGORIES[category]["name"],
        selected_year=year,
    )


@app.route("/timeline")
@login_required
def timeline():
    grouped = {}
    items = list(
        photos.find().sort([("photo_date", ASCENDING), ("created_at", ASCENDING)])
    )
    for item in items:
        photo_year = get_photo_year(item)
        if photo_year:
            grouped.setdefault(photo_year, []).append(item)

    grouped = {year: grouped[year] for year in sorted(grouped)}
    return render_template("timeline.html", grouped=grouped)


@app.route("/timeline/<int:year>")
@login_required
def timeline_year(year):
    items = [
        item for item in photos.find().sort(
            [("photo_date", ASCENDING), ("created_at", ASCENDING)]
        )
        if get_photo_year(item) == year
    ]
    return render_template(
        "timeline_year.html",
        year=year,
        items=items,
    )


@app.route("/about")
@login_required
def about():
    return render_template("about.html")


@app.route("/settings", endpoint="settings")
@login_required
def settings_page():
    user = users.find_one({"_id": valid_object_id(session["user_id"])})
    fav_count = favorites_col.count_documents({"user_id": session["user_id"]})
    photo_total = photos.count_documents({})
    return render_template(
        "settings.html",
        user=user,
        fav_count=fav_count,
        photo_total=photo_total,
    )


@app.route("/favorites")
@login_required
def favorites():
    fav_docs = list(favorites_col.find({"user_id": session["user_id"]}))
    photo_ids = [
        ObjectId(fav["photo_id"])
        for fav in fav_docs
        if ObjectId.is_valid(fav["photo_id"])
    ]
    items = []
    if photo_ids:
        items = list(
            photos.find({"_id": {"$in": photo_ids}}).sort(
                [("photo_date", DESCENDING), ("created_at", DESCENDING)]
            )
        )
    return render_template("favorites.html", items=items)


@app.post("/favorite/<photo_id>")
@login_required
def toggle_favorite(photo_id):
    oid = valid_object_id(photo_id)
    if not photos.find_one({"_id": oid}):
        return jsonify({"error": "not found"}), 404

    user_id = session["user_id"]
    existing = favorites_col.find_one({"user_id": user_id, "photo_id": str(oid)})
    if existing:
        favorites_col.delete_one({"_id": existing["_id"]})
        return jsonify({"favorite": False})
    favorites_col.insert_one({
        "user_id": user_id,
        "photo_id": str(oid),
        "created_at": now(),
    })
    return jsonify({"favorite": True})


@app.route("/search")
@login_required
def search():
    q = request.args.get("q", "").strip()
    items = []
    if q:
        items = list(photos.find({
            "$or": [
                {"title": {"$regex": q, "$options": "i"}},
                {"caption": {"$regex": q, "$options": "i"}},
                {"category": {"$regex": q, "$options": "i"}},
            ]
        }).sort("created_at", DESCENDING).limit(60))
    return render_template("search.html", q=q, items=items)


@app.route("/add", methods=["GET", "POST"])
@login_required
def add_photo():
    if request.method == "POST":
        upload = request.files.get("photo")
        category = request.form.get("category", "")
        title = request.form.get("title", "").strip()
        caption = request.form.get("caption", "").strip()
        year_raw = request.form.get("year", "")
        photo_date = request.form.get("photo_date", "")

        if not allowed_file(upload):
            flash("Choose a valid image: JPG, PNG, GIF, WEBP or HEIC.", "error")
            return redirect(url_for("add_photo"))

        if category not in CATEGORIES:
            flash("Choose a valid memory category.", "error")
            return redirect(url_for("add_photo"))

        try:
            year = int(year_raw)
            if year < 2021 or year > datetime.now().year:
                raise ValueError
        except ValueError:
            flash("Choose a valid year.", "error")
            return redirect(url_for("add_photo"))

        try:
            parsed_date = datetime.strptime(photo_date, "%Y-%m-%d") if photo_date else datetime(year, 1, 1)
        except ValueError:
            flash("Choose a valid date.", "error")
            return redirect(url_for("add_photo"))

        filename = secure_filename(upload.filename) or "memory"
        file_id = fs.put(
            upload.stream,
            filename=filename,
            content_type=upload.mimetype or "image/jpeg",
            metadata={
                "uploaded_by": session["username"],
                "category": category,
                "year": year,
            },
        )

        photos.insert_one({
            "file_id": file_id,
            "filename": filename,
            "title": title or "A little memory",
            "caption": caption,
            "category": category,
            "year": year,
            "photo_date": parsed_date,
            "uploaded_by": session["username"],
            "created_at": now(),
        })

        flash("Memory added 🌻", "success")
        return redirect(url_for("gallery", category=category))

    return render_template("add_photo.html")


@app.route("/photo/<photo_id>")
@login_required
def media(photo_id):
    photo = photos.find_one({"_id": valid_object_id(photo_id)})
    if not photo:
        abort(404)

    try:
        grid_file = fs.get(photo["file_id"])
    except Exception:
        abort(404)

    return send_file(
        BytesIO(grid_file.read()),
        mimetype=grid_file.content_type or "image/jpeg",
        download_name=photo.get("filename", "memory.jpg"),
    )


@app.post("/delete/<photo_id>")
@login_required
def delete_photo(photo_id):
    oid = valid_object_id(photo_id)
    photo = photos.find_one({"_id": oid})

    if not photo:
        flash("That memory no longer exists.", "error")
        return redirect(request.referrer or url_for("index"))

    try:
        fs.delete(photo["file_id"])
    except Exception:
        pass

    photos.delete_one({"_id": oid})
    flash("Memory deleted permanently.", "success")
    return redirect(request.referrer or url_for("index"))


def make_invite_code():
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = "-".join(
            "".join(secrets.choice(alphabet) for _ in range(4))
            for _ in range(3)
        )
        if not invites.find_one({"code": code}):
            return code


@app.route("/owner/invites", methods=["GET", "POST"])
@owner_required
def owner_invites():
    if request.method == "POST":
        if users.count_documents({}) >= MAX_USERS:
            flash("All 3 user slots are already occupied.", "error")
            return redirect(url_for("owner_invites"))

        code = make_invite_code()
        invites.insert_one({
            "code": code,
            "created_by": session["username"],
            "created_at": now(),
            "used": False,
        })
        flash(f"New private invite generated: {code}", "success")
        return redirect(url_for("owner_invites"))

    active = list(invites.find({"used": False}).sort("created_at", DESCENDING))
    used = list(invites.find({"used": True}).sort("used_at", DESCENDING).limit(10))
    members = list(users.find().sort("created_at", ASCENDING))
    return render_template(
        "owner_invites.html",
        active=active,
        used=used,
        members=members,
    )


@app.post("/owner/invites/<invite_id>/revoke")
@owner_required
def revoke_invite(invite_id):
    oid = valid_object_id(invite_id)
    invites.delete_one({"_id": oid, "used": False})
    flash("Invite revoked.", "success")
    return redirect(url_for("owner_invites"))


@app.route("/owner/cover", methods=["GET", "POST"])
@owner_required
def owner_cover():
    if request.method == "POST":
        upload = request.files.get("cover")

        if not allowed_file(upload):
            flash("Choose a valid image for the cover.", "error")
            return redirect(url_for("owner_cover"))

        site = get_cover()
        old_file_id = site.get("cover_file_id")

        filename = secure_filename(upload.filename) or "cover"
        file_id = fs.put(
            upload.stream,
            filename=filename,
            content_type=upload.mimetype or "image/jpeg",
            metadata={"type": "site_cover", "updated_by": session["username"]},
        )

        settings.update_one(
            {"_id": "site"},
            {"$set": {
                "cover_file_id": file_id,
                "cover_filename": filename,
                "cover_type": upload.mimetype or "image/jpeg",
                "updated_at": now(),
            }}
        )

        if old_file_id:
            try:
                fs.delete(old_file_id)
            except Exception:
                pass

        flash("Cover photo changed ✨", "success")
        return redirect(url_for("owner_cover"))

    return render_template("owner_cover.html")


@app.route("/cover")
@login_required
def cover():
    site = get_cover()
    file_id = site.get("cover_file_id")

    if file_id:
        try:
            grid_file = fs.get(file_id)
            return send_file(
                BytesIO(grid_file.read()),
                mimetype=grid_file.content_type or "image/jpeg",
                download_name=site.get("cover_filename", "cover.jpg"),
            )
        except Exception:
            pass

    return send_file(
        str(app.root_path / "static" / "images" / "default-cover.png"),
        mimetype="image/png",
    )


@app.errorhandler(404)
def not_found(_):
    return render_template("404.html"), 404


@app.errorhandler(413)
def too_large(_):
    flash("That image is larger than 20 MB.", "error")
    return redirect(url_for("add_photo"))


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )
