"""Create the database/tables and load DEMONSTRATION data.

Run once:  python -m database.init_db

IMPORTANT: the market prices inserted here are SYNTHETIC SAMPLE DATA generated
by a random-number script (is_sample = 1). They are NOT real mandi prices.
"""
import math
import os
import random
from datetime import date, timedelta

from werkzeug.security import generate_password_hash

from database.db import get_conn, execute_many

SCHEMA = os.path.join(os.path.dirname(__file__), "schema.sql")

CROP_BASE = {"Tomato": 22, "Onion": 18, "Potato": 20, "Brinjal": 25, "Soybean": 48, "Wheat": 28}
MARKET_FACTOR = {"Nagpur": 1.00, "Pune": 1.08, "Nashik": 0.95, "Mumbai": 1.15}
DAYS = 150


def run_schema():
    conn = get_conn(with_db=False)
    cur = conn.cursor()
    with open(SCHEMA, encoding="utf-8") as f:
        statements = [s.strip() for s in f.read().split(";") if s.strip()]
    for stmt in statements:
        cur.execute(stmt)
    conn.commit()
    conn.close()


def seed_users():
    conn = get_conn()
    cur = conn.cursor()
    users = [
        ("Admin", "admin@farmer.local", "9000000000", "Admin@123", "Nagpur", "Nagpur", "admin"),
        ("Demo Farmer", "demo@farmer.local", "9000000001", "Demo@1234", "Kalmeshwar", "Nagpur", "farmer"),
    ]
    for name, email, phone, pw, village, district, role in users:
        cur.execute("SELECT id FROM farmers WHERE email=%s", (email,))
        if cur.fetchone():
            continue
        cur.execute(
            "INSERT INTO farmers (full_name,email,phone,password_hash,village,district,state,role) "
            "VALUES (%s,%s,%s,%s,%s,%s,'Maharashtra',%s)",
            (name, email, phone, generate_password_hash(pw), village, district, role),
        )
    conn.commit()
    conn.close()


def seed_prices():
    rng = random.Random(42)  # fixed seed -> reproducible sample data
    today = date.today()
    rows = []
    for crop, base in CROP_BASE.items():
        phase = rng.uniform(0, 6.28)
        drift = rng.uniform(-0.0008, 0.0012)
        for market, factor in MARKET_FACTOR.items():
            level = base * factor
            for d in range(DAYS, 0, -1):
                day = today - timedelta(days=d)
                seasonal = 0.14 * math.sin(2 * math.pi * d / 45 + phase)
                trend = drift * (DAYS - d)
                noise = rng.gauss(0, 0.018)
                price = max(level * (1 + seasonal + trend + noise), 2)
                rows.append((crop, market, day, round(price, 2), 1))
    execute_many(
        "INSERT IGNORE INTO market_prices (crop,market,price_date,price_per_kg,is_sample) "
        "VALUES (%s,%s,%s,%s,%s)",
        rows,
    )
    return len(rows)


if __name__ == "__main__":
    run_schema()
    seed_users()
    n = seed_prices()
    print("Database ready.")
    print(f"Inserted up to {n} SAMPLE price rows (synthetic - not real market data).")
    print("Admin login : admin@farmer.local / Admin@123")
    print("Demo farmer : demo@farmer.local / Demo@1234")
