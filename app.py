"""Flask routes only.  All AI / business logic lives in ai/, SQL helper in database/."""
import json
import os
import re
import uuid
from datetime import date

from flask import (Flask, abort, flash, g, jsonify, redirect, render_template, request,
                   send_from_directory, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import i18n
from ai import chatbot, demand_model, disease_model, price_model, profit_calc
from ai.disease_info import get_info
from config import Config
from database.db import query

app = Flask(__name__)
app.config.from_object(Config)
os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

CROPS = ["Tomato", "Onion", "Potato", "Brinjal", "Soybean", "Wheat"]
MARKETS = ["Nagpur", "Pune", "Nashik", "Mumbai"]
SEASONS = ["kharif", "rabi", "summer"]
ALLOWED_EXT = {"jpg", "jpeg", "png", "webp"}
MODULES = [
    {"endpoint": "disease", "icon": "bi-upc-scan", "key": "m1", "desc": "m1_desc"},
    {"endpoint": "price", "icon": "bi-graph-up-arrow", "key": "m2", "desc": "m2_desc"},
    {"endpoint": "demand", "icon": "bi-bar-chart-line", "key": "m3", "desc": "m3_desc"},
    {"endpoint": "chatbot_page", "icon": "bi-chat-dots", "key": "m4", "desc": "m4_desc"},
    {"endpoint": "profit", "icon": "bi-calculator", "key": "m5", "desc": "m5_desc"},
]
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ----------------------------------------------------------------- helpers
def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = uuid.uuid4().hex
    return session["_csrf"]


def num(value, min_=0.0, max_=1e9):
    try:
        v = float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None
    if v != v or v < min_ or v > max_:
        return None
    return v


def login_required(f):
    from functools import wraps

    @wraps(f)
    def wrapper(*a, **kw):
        if not g.user:
            return redirect(url_for("login"))
        return f(*a, **kw)
    return wrapper


def admin_required(f):
    from functools import wraps

    @wraps(f)
    def wrapper(*a, **kw):
        if not g.user:
            return redirect(url_for("login"))
        if g.user["role"] != "admin":
            flash("err_forbidden", "danger")
            return redirect(url_for("dashboard"))
        return f(*a, **kw)
    return wrapper


@app.before_request
def load_context():
    if request.endpoint == "static":
        return
    g.user = None
    uid = session.get("farmer_id")
    if uid:
        g.user = query("SELECT * FROM farmers WHERE id=%s", (uid,), one=True)
        if not g.user:
            session.pop("farmer_id", None)
    lang = session.get("lang") or (g.user["language"] if g.user else "en")
    g.lang = lang if lang in i18n.LANGS else "en"
    if request.method == "POST":
        token = request.form.get("_csrf") or request.headers.get("X-CSRF-Token")
        if not token or token != session.get("_csrf"):
            abort(400)


@app.context_processor
def inject():
    lang = getattr(g, "lang", "en")
    return {
        "_": lambda key: i18n.tr(key, lang),
        "lang": lang,
        "user": getattr(g, "user", None),
        "csrf_token": csrf_token,
        "modules": MODULES,
        "CROPS": CROPS, "MARKETS": MARKETS, "SEASONS": SEASONS,
        "js_t": i18n.all_for(lang),
    }


@app.template_filter("money")
def money(v):
    try:
        return "₹{:,.2f}".format(float(v))
    except (TypeError, ValueError):
        return "-"


@app.template_filter("dt")
def fmt_dt(v):
    try:
        return v.strftime("%d-%m-%Y")
    except AttributeError:
        return str(v)


# ----------------------------------------------------------------- language
@app.route("/set-language/<code>")
def set_language(code):
    if code in i18n.LANGS:
        session["lang"] = code
        if g.user:
            query("UPDATE farmers SET language=%s WHERE id=%s", (code, g.user["id"]), commit=True)
    ref = request.referrer
    if ref and ref.startswith(request.host_url):
        return redirect(ref)
    return redirect(url_for("dashboard"))


# ----------------------------------------------------------------- auth
@app.route("/")
def index():
    return redirect(url_for("dashboard" if g.user else "login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = {k: request.form.get(k, "").strip() for k in
             ("full_name", "email", "phone", "village", "district", "state")}
        pw, pw2 = request.form.get("password", ""), request.form.get("confirm_password", "")
        error = None
        if not f["full_name"] or not f["email"] or not pw:
            error = "err_required"
        elif not EMAIL_RE.match(f["email"]):
            error = "err_invalid_email"
        elif f["phone"] and not re.fullmatch(r"\d{10}", f["phone"]):
            error = "err_invalid_phone"
        elif len(pw) < 8:
            error = "err_password_short"
        elif pw != pw2:
            error = "err_password_mismatch"
        elif query("SELECT id FROM farmers WHERE email=%s", (f["email"].lower(),), one=True):
            error = "err_email_exists"
        if error:
            flash(error, "danger")
            return render_template("register.html", form=f)
        query("INSERT INTO farmers (full_name,email,phone,password_hash,village,district,state,language) "
              "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
              (f["full_name"], f["email"].lower(), f["phone"], generate_password_hash(pw),
               f["village"], f["district"], f["state"] or "Maharashtra", g.lang), commit=True)
        flash("ok_registered", "success")
        return redirect(url_for("login"))
    return render_template("register.html", form={"state": "Maharashtra"})


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        row = query("SELECT * FROM farmers WHERE email=%s", (email,), one=True)
        if row and check_password_hash(row["password_hash"], request.form.get("password", "")):
            lang = session.get("lang")
            session.clear()
            session["farmer_id"] = row["id"]
            session["lang"] = lang or row["language"]
            return redirect(url_for("dashboard"))
        flash("err_login", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    lang = session.get("lang")
    session.clear()
    if lang:
        session["lang"] = lang
    return redirect(url_for("login"))


# ----------------------------------------------------------------- dashboard
@app.route("/dashboard")
@login_required
def dashboard():
    fid = g.user["id"]
    default_market = g.user["district"] if g.user["district"] in MARKETS else "Nagpur"
    ctx = {
        "diseases": query("SELECT * FROM crop_disease_history WHERE farmer_id=%s ORDER BY id DESC LIMIT 5", (fid,)),
        "prices": query(
            "SELECT m.crop, m.market, m.price_per_kg, m.price_date, m.is_sample, "
            "(SELECT p.price_per_kg FROM market_prices p WHERE p.crop=m.crop AND p.market=m.market "
            " AND p.price_date < m.price_date ORDER BY p.price_date DESC LIMIT 1) AS prev_price "
            "FROM market_prices m WHERE m.market=%s AND m.price_date="
            "(SELECT MAX(price_date) FROM market_prices WHERE crop=m.crop AND market=m.market) "
            "ORDER BY m.crop", (default_market,)),
        "demands": query("SELECT * FROM demand_predictions WHERE farmer_id=%s ORDER BY id DESC LIMIT 5", (fid,)),
        "profits": query("SELECT * FROM profit_calculations WHERE farmer_id=%s ORDER BY id DESC LIMIT 5", (fid,)),
        "default_market": default_market,
    }
    return render_template("dashboard.html", **ctx)


# ----------------------------------------------------------------- 1. disease
@app.route("/disease", methods=["GET", "POST"])
@login_required
def disease():
    result = None
    if request.method == "POST":
        file = request.files.get("image")
        crop = request.form.get("crop", "")
        ext = file.filename.rsplit(".", 1)[-1].lower() if file and "." in file.filename else ""
        if not file or ext not in ALLOWED_EXT:
            flash("err_file", "danger")
        else:
            name = f"{uuid.uuid4().hex}.{ext}"
            path = os.path.join(Config.UPLOAD_FOLDER, name)
            file.save(path)
            try:
                res = disease_model.predict(path)
            except Exception:
                os.remove(path)
                flash("err_image", "danger")
            else:
                query("INSERT INTO crop_disease_history (farmer_id,crop_name,image_path,predicted_label,"
                      "confidence,is_uncertain,is_demo) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                      (g.user["id"], crop if crop in CROPS else None, name, res["label"],
                       res["confidence"], int(res["is_uncertain"]), int(res["is_demo"])), commit=True)
                result = dict(res, image=name, info=get_info(res["label"], g.lang),
                              top_named=[dict(t, name=get_info(t["label"], g.lang)["name"]) for t in res["top"]])
    recent = query("SELECT * FROM crop_disease_history WHERE farmer_id=%s ORDER BY id DESC LIMIT 5", (g.user["id"],))
    return render_template("disease.html", result=result, recent=recent,
                           real_model=disease_model.is_real_model_available(), names=lambda l: get_info(l, g.lang)["name"])


@app.route("/uploads/<name>")
@login_required
def uploads(name):
    row = query("SELECT farmer_id FROM crop_disease_history WHERE image_path=%s", (name,), one=True)
    if not row or (row["farmer_id"] != g.user["id"] and g.user["role"] != "admin"):
        abort(404)
    return send_from_directory(Config.UPLOAD_FOLDER, name)


# ----------------------------------------------------------------- 2. price
@app.route("/price", methods=["GET", "POST"])
@login_required
def price():
    result, form = None, {"crop": "Tomato", "market": "Nagpur", "current_price": ""}
    if request.method == "POST":
        form = {k: request.form.get(k, "").strip() for k in ("crop", "market", "current_price")}
        current = num(form["current_price"], 0.1, 100000) if form["current_price"] else None
        if form["crop"] not in CROPS or form["market"] not in MARKETS or (form["current_price"] and current is None):
            flash("err_invalid_input", "danger")
        else:
            rows = query("SELECT price_date, price_per_kg, is_sample FROM market_prices "
                         "WHERE crop=%s AND market=%s ORDER BY price_date", (form["crop"], form["market"]))
            try:
                fc = price_model.forecast([r["price_date"] for r in rows], [r["price_per_kg"] for r in rows],
                                          7, current, date.today())
            except ValueError:
                flash("err_not_enough_data", "warning")
            else:
                is_sample = any(r["is_sample"] for r in rows)
                query("INSERT INTO price_predictions (farmer_id,crop,market,current_price,predicted_json,trend,"
                      "change_pct,recommendation,is_sample_data) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                      (g.user["id"], form["crop"], form["market"], current,
                       json.dumps({"dates": fc["pred_dates"], "prices": fc["pred_prices"]}),
                       fc["trend"], fc["change_pct"], fc["recommendation"], int(is_sample)), commit=True)
                n = 30
                result = dict(fc, is_sample=is_sample)
                result["chart"] = {
                    "labels": fc["hist_dates"][-n:] + fc["pred_dates"],
                    "history": fc["hist_prices"][-n:] + [None] * 7,
                    "forecast": [None] * (n - 1) + [fc["hist_prices"][-1]] + fc["pred_prices"],
                    "lower": [None] * n + fc["lower"],
                    "upper": [None] * n + fc["upper"],
                }
    return render_template("price.html", result=result, form=form)


# ----------------------------------------------------------------- 3. demand
@app.route("/demand", methods=["GET", "POST"])
@login_required
def demand():
    result, form = None, {"crop": "Tomato", "season": "rabi", "location": "Nagpur", "history": ""}
    if request.method == "POST":
        form = {k: request.form.get(k, "").strip() for k in ("crop", "season", "location", "history")}
        parts = [p for p in re.split(r"[,\s;]+", form["history"]) if p]
        values = [num(p, 0, 1e9) for p in parts]
        if (form["crop"] not in CROPS or form["season"] not in SEASONS or not form["location"]
                or len(form["location"]) > 100 or any(v is None for v in values)
                or not (demand_model.MIN_PERIODS <= len(values) <= demand_model.MAX_PERIODS)):
            flash("err_invalid_input", "danger")
        else:
            res = demand_model.predict(form["crop"], form["season"], values)
            batch = uuid.uuid4().hex
            for i, v in enumerate(values, 1):
                query("INSERT INTO demand_history (farmer_id,batch_id,crop,season,location,period_no,quantity_kg) "
                      "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                      (g.user["id"], batch, form["crop"], form["season"], form["location"], i, v), commit=True)
            query("INSERT INTO demand_predictions (farmer_id,batch_id,crop,season,location,predicted_demand_kg,"
                  "demand_level,suggested_production_kg) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                  (g.user["id"], batch, form["crop"], form["season"], form["location"],
                   res["predicted_total"], res["level"], res["suggested_production"]), commit=True)
            result = res
    return render_template("demand.html", result=result, form=form)


# ----------------------------------------------------------------- 4. chatbot
@app.route("/chatbot")
@login_required
def chatbot_page():
    rows = query("SELECT * FROM chatbot_history WHERE farmer_id=%s ORDER BY id DESC LIMIT 30", (g.user["id"],))
    return render_template("chatbot.html", history=list(reversed(rows)), season=chatbot.current_season(g.lang))


@app.route("/api/chat", methods=["POST"])
@login_required
def api_chat():
    data = request.get_json(silent=True) or {}
    msg = str(data.get("message", "")).strip()
    lang = data.get("lang") if data.get("lang") in chatbot.LANGS else g.lang
    if not msg or len(msg) > 1000:
        return jsonify(error=i18n.tr("err_invalid_input", g.lang)), 400
    hist = list(reversed(query("SELECT user_message, bot_reply FROM chatbot_history "
                               "WHERE farmer_id=%s ORDER BY id DESC LIMIT 6", (g.user["id"],))))
    reply, source = chatbot.answer(msg, lang, hist)
    query("INSERT INTO chatbot_history (farmer_id,language,user_message,bot_reply,source) VALUES (%s,%s,%s,%s,%s)",
          (g.user["id"], lang, msg, reply, source), commit=True)
    return jsonify(reply=reply, source=source)


# ----------------------------------------------------------------- 5. profit
PROFIT_FIELDS = ["land_acres", "seed", "fertilizer", "pesticide", "labour", "irrigation", "transport",
                 "production_kg", "selling_price"]


@app.route("/profit", methods=["GET", "POST"])
@login_required
def profit():
    result, form = None, {"crop": "Tomato"}
    if request.method == "POST":
        form = {k: request.form.get(k, "").strip() for k in ["crop"] + PROFIT_FIELDS}
        vals = {k: num(form[k]) for k in PROFIT_FIELDS}
        if (form["crop"] not in CROPS or any(v is None for v in vals.values())
                or vals["land_acres"] <= 0 or vals["production_kg"] <= 0 or vals["selling_price"] <= 0):
            flash("err_invalid_input", "danger")
        else:
            res = profit_calc.calculate(vals)
            query("INSERT INTO profit_calculations (farmer_id,crop,land_acres,seed_cost,fertilizer_cost,"
                  "pesticide_cost,labour_cost,irrigation_cost,transport_cost,production_kg,selling_price,"
                  "total_investment,revenue,net_profit,profit_pct,cost_per_kg,breakeven_price) "
                  "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                  (g.user["id"], form["crop"], vals["land_acres"], vals["seed"], vals["fertilizer"],
                   vals["pesticide"], vals["labour"], vals["irrigation"], vals["transport"],
                   vals["production_kg"], vals["selling_price"], res["total_investment"], res["revenue"],
                   res["net_profit"], res["profit_pct"], res["cost_per_kg"], res["breakeven_price"]), commit=True)
            result = dict(res, costs={k: vals[k] for k in ("seed", "fertilizer", "pesticide", "labour", "irrigation", "transport")})
    recent = query("SELECT * FROM profit_calculations WHERE farmer_id=%s ORDER BY id DESC LIMIT 5", (g.user["id"],))
    return render_template("profit.html", result=result, form=form, recent=recent)


# ----------------------------------------------------------------- history / profile
@app.route("/history")
@login_required
def history():
    fid = g.user["id"]
    q = lambda t: query(f"SELECT * FROM {t} WHERE farmer_id=%s ORDER BY id DESC LIMIT 50", (fid,))
    return render_template("history.html", diseases=q("crop_disease_history"), prices=q("price_predictions"),
                           demands=q("demand_predictions"), chats=q("chatbot_history"),
                           profits=q("profit_calculations"), names=lambda l: get_info(l, g.lang)["name"])


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "profile":
            f = {k: request.form.get(k, "").strip() for k in ("full_name", "phone", "village", "district", "state")}
            lang = request.form.get("language")
            if not f["full_name"]:
                flash("err_required", "danger")
            elif f["phone"] and not re.fullmatch(r"\d{10}", f["phone"]):
                flash("err_invalid_phone", "danger")
            else:
                lang = lang if lang in i18n.LANGS else g.lang
                query("UPDATE farmers SET full_name=%s, phone=%s, village=%s, district=%s, state=%s, language=%s "
                      "WHERE id=%s", (f["full_name"], f["phone"], f["village"], f["district"], f["state"],
                                      lang, g.user["id"]), commit=True)
                session["lang"] = lang
                flash("ok_saved", "success")
        elif action == "password":
            old, new = request.form.get("current_password", ""), request.form.get("new_password", "")
            if not check_password_hash(g.user["password_hash"], old):
                flash("err_password_wrong", "danger")
            elif len(new) < 8:
                flash("err_password_short", "danger")
            else:
                query("UPDATE farmers SET password_hash=%s WHERE id=%s",
                      (generate_password_hash(new), g.user["id"]), commit=True)
                flash("ok_saved", "success")
        return redirect(url_for("profile"))
    return render_template("profile.html")


# ----------------------------------------------------------------- admin
@app.route("/admin")
@admin_required
def admin():
    c = lambda sql: query(sql, one=True)["c"]
    stats = {
        "farmers": c("SELECT COUNT(*) c FROM farmers WHERE role='farmer'"),
        "diseases": c("SELECT COUNT(*) c FROM crop_disease_history"),
        "predictions": c("SELECT (SELECT COUNT(*) FROM price_predictions)+(SELECT COUNT(*) FROM demand_predictions) c"),
        "chats": c("SELECT COUNT(*) c FROM chatbot_history"),
        "profits": c("SELECT COUNT(*) c FROM profit_calculations"),
    }
    farmers = query("SELECT * FROM farmers ORDER BY id DESC")
    activity = query(
        "SELECT * FROM ("
        " SELECT 'disease' module, f.full_name, h.created_at FROM crop_disease_history h JOIN farmers f ON f.id=h.farmer_id"
        " UNION ALL SELECT 'price', f.full_name, h.created_at FROM price_predictions h JOIN farmers f ON f.id=h.farmer_id"
        " UNION ALL SELECT 'demand', f.full_name, h.created_at FROM demand_predictions h JOIN farmers f ON f.id=h.farmer_id"
        " UNION ALL SELECT 'chat', f.full_name, h.created_at FROM chatbot_history h JOIN farmers f ON f.id=h.farmer_id"
        " UNION ALL SELECT 'profit', f.full_name, h.created_at FROM profit_calculations h JOIN farmers f ON f.id=h.farmer_id"
        ") a ORDER BY created_at DESC LIMIT 15")
    return render_template("admin.html", stats=stats, farmers=farmers, activity=activity)


@app.route("/admin/delete/<int:fid>", methods=["POST"])
@admin_required
def admin_delete(fid):
    target = query("SELECT role FROM farmers WHERE id=%s", (fid,), one=True)
    if target and target["role"] == "farmer":
        query("DELETE FROM farmers WHERE id=%s", (fid,), commit=True)  # child rows cascade
        flash("ok_deleted", "success")
    return redirect(url_for("admin"))


# ----------------------------------------------------------------- errors
def _error(code, key):
    return render_template("error.html", code=code, message=key), code


@app.errorhandler(400)
def e400(e): return _error(400, "err_invalid_input")


@app.errorhandler(404)
def e404(e): return _error(404, "err_not_found")


@app.errorhandler(413)
def e413(e): return _error(413, "err_file")


@app.errorhandler(500)
def e500(e): return _error(500, "err_server")


if __name__ == "__main__":
    app.run(debug=True)
