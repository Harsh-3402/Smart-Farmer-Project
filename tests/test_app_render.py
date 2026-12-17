"""Offline smoke test: runs every page with a FAKE in-memory database layer
(no MySQL needed) to catch template / route / translation errors.
Run:  python -m tests.test_app_render
"""
import io
import sys
import types
from datetime import date, datetime, timedelta

# stub mysql.connector so the test runs without it
sys.modules.setdefault("mysql", types.ModuleType("mysql"))
mc = types.ModuleType("mysql.connector"); sys.modules["mysql.connector"] = mc

import database.db as db  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402

NOW = datetime.now()
USER = dict(id=1, full_name="Demo Farmer", email="demo@farmer.local", phone="9000000001",
            password_hash=generate_password_hash("Demo@1234"), village="Kalmeshwar", district="Nagpur",
            state="Maharashtra", language="en", role="admin", created_at=NOW)
PRICES = [dict(price_date=date.today() - timedelta(days=60 - i), price_per_kg=20 + (i % 7) * .4 + i * .05, is_sample=1)
          for i in range(60)]


def fake_query(sql, params=None, one=False, commit=False):
    s = " ".join(sql.split()).lower()
    if commit:
        return 1
    if "from farmers where id" in s or "from farmers where email" in s:
        rows = [USER]
    elif "from market_prices m" in s:
        rows = [dict(crop="Tomato", market="Nagpur", price_per_kg=22.5, price_date=date.today(), is_sample=1, prev_price=22.0)]
    elif "from market_prices where crop" in s:
        rows = PRICES
    elif "select count" in s or "select (select" in s:
        rows = [dict(c=3)]
    elif "from farmers order" in s:
        rows = [USER]
    elif "union all" in s:
        rows = [dict(module="disease", full_name="Demo", created_at=NOW)]
    elif "from crop_disease_history" in s:
        rows = [dict(predicted_label="Tomato___Late_blight", confidence=40.0, is_demo=1, is_uncertain=1,
                     created_at=NOW, crop_name="Tomato", image_path="x.jpg", farmer_id=1)]
    elif "from price_predictions" in s:
        rows = [dict(created_at=NOW, crop="Tomato", market="Nagpur", trend="up", change_pct=4.2, is_sample_data=1)]
    elif "from demand_predictions" in s:
        rows = [dict(created_at=NOW, crop="Tomato", season="rabi", location="Nagpur", demand_level="high",
                     predicted_demand_kg=800.0, suggested_production_kg=880.0)]
    elif "from chatbot_history" in s:
        rows = [dict(created_at=NOW, user_message="hi", bot_reply="Namaste", source="knowledge_base")]
    elif "from profit_calculations" in s:
        rows = [dict(created_at=NOW, crop="Tomato", total_investment=1000.0, revenue=2000.0, net_profit=1000.0, profit_pct=100.0)]
    else:
        rows = []
    return (rows[0] if rows else None) if one else rows


db.query = fake_query
import app as appmod  # noqa: E402
appmod.query = fake_query

c = appmod.app.test_client()


def csrf():
    c.get("/login")
    with c.session_transaction() as s:
        return s["_csrf"]


def check(resp, label, text=None):
    ok = resp.status_code == 200 and (text is None or text in resp.get_data(as_text=True))
    print(("PASS " if ok else "FAIL ") + label, resp.status_code)
    if not ok:
        sys.exit(1)


t = csrf()
r = c.post("/login", data={"email": "demo@farmer.local", "password": "Demo@1234", "_csrf": t}, follow_redirects=True)
check(r, "login -> dashboard", "Welcome")
check(c.get("/set-language/mr", follow_redirects=True), "switch to Marathi", "स्वागत आहे")
check(c.get("/dashboard"), "dashboard in Marathi", "पीक रोग निदान")
check(c.get("/set-language/en", follow_redirects=True), "switch to English", "Crop Disease Detection")
for path in ["/disease", "/price", "/demand", "/chatbot", "/profit", "/history", "/profile", "/admin"]:
    check(c.get(path), "GET " + path)
    c.get("/set-language/mr")
    check(c.get(path), "GET " + path + " (mr)")
    c.get("/set-language/en")
t = csrf()
check(c.post("/price", data={"crop": "Tomato", "market": "Nagpur", "current_price": "24", "_csrf": t}), "POST /price", "chart")
check(c.post("/demand", data={"crop": "Tomato", "season": "rabi", "location": "Nagpur", "history": "120,135,128,150,160", "_csrf": t}), "POST /demand", "chart")
check(c.post("/profit", data={"crop": "Tomato", "land_acres": 2, "seed": 1000, "fertilizer": 2000, "pesticide": 500, "labour": 3000,
                              "irrigation": 800, "transport": 700, "production_kg": 5000, "selling_price": 20, "_csrf": t}), "POST /profit", "c1")
# disease upload with a generated image
from PIL import Image  # noqa: E402
buf = io.BytesIO(); Image.new("RGB", (64, 64), (40, 160, 50)).save(buf, "PNG"); buf.seek(0)
check(c.post("/disease", data={"image": (buf, "leaf.png"), "crop": "Tomato", "_csrf": t}, content_type="multipart/form-data"), "POST /disease", "DEMO")
r = c.post("/api/chat", json={"message": "fertilizer?", "lang": "mr"}, headers={"X-CSRF-Token": t})
print("PASS chat api" if r.status_code == 200 and "सुरक्षितता" in r.get_json()["reply"] else "FAIL chat api"); 
print("ALL OK")
