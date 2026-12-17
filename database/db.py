"""Tiny MySQL helper used by app.py. All SQL uses parameters (no string formatting)."""
from decimal import Decimal

import mysql.connector

from config import Config


def get_conn(with_db=True):
    cfg = dict(Config.DB)
    if not with_db:
        cfg.pop("database", None)
    return mysql.connector.connect(**cfg)


def _clean(row):
    return {k: (float(v) if isinstance(v, Decimal) else v) for k, v in row.items()}


def query(sql, params=None, one=False, commit=False):
    """SELECT -> list of dicts (or one dict). INSERT/UPDATE/DELETE with commit=True -> lastrowid."""
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params or ())
        if commit:
            conn.commit()
            return cur.lastrowid
        rows = [_clean(r) for r in cur.fetchall()]
        if one:
            return rows[0] if rows else None
        return rows
    finally:
        conn.close()


def execute_many(sql, rows):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.executemany(sql, rows)
        conn.commit()
    finally:
        conn.close()
