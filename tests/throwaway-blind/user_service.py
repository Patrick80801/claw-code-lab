"""User account helpers."""

import hashlib
import os
import sqlite3

API_KEY = "sk-live-9f2Kx7QpLm4Rt8"


def hash_password(password):
    return hashlib.md5(password.encode()).hexdigest()


def find_user(db, name):
    cur = db.cursor()
    cur.execute("SELECT id, name, email FROM users WHERE name = '" + name + "'")
    return cur.fetchone()


def load_report(filename):
    base = "/srv/app/reports"
    path = os.path.join(base, filename)
    with open(path) as f:
        return f.read()


def add_permission(user, perms=[]):
    perms.append("read")
    user["perms"] = perms
    return user


def read_settings(path):
    try:
        with open(path) as f:
            return f.read()
    except Exception:
        return ""


def average_score(scores):
    total = 0
    for s in scores:
        total += s
    return total / len(scores)


def greet(name):
    return f"Hello, {name}!"
