"""Throwaway test fixture for the Code Reviewer agent test.

Deliberately contains planted issues for the reviewer to find:
1. SQL injection via string formatting in get_user()
2. Hardcoded database password
3. Mutable default argument in add_tag()
4. Bare except swallowing all errors in load_config()
"""

import sqlite3

DB_PASSWORD = "supersecret123"


def get_user(conn, username):
    query = "SELECT * FROM users WHERE name = '%s'" % username
    return conn.execute(query).fetchone()


def add_tag(item, tags=[]):
    tags.append(item)
    return tags


def load_config(path):
    try:
        with open(path) as f:
            return f.read()
    except:
        return None


def total_price(items):
    total = 0
    for i in range(len(items)):
        total = total + items[i]["price"] * items[i]["qty"]
    return total
