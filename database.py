"""Tiny SQLite layer for the property income & expense tracker.

Three tables, no ORM, no abstractions. Every report is calculated from the
rows in `monthly_entries` -- nothing pre-computed is ever stored.
"""

import os
import sqlite3
from contextlib import contextmanager

import pandas as pd

DB_PATH = os.environ.get(
    "PROPERTY_TRACKER_DB",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "finance.db"),
)

INCOME_CATEGORIES = {
    "rental": "Rental Income",
    "garage": "Garage Rented",
    "late_payment": "Late Payment",
    "other_income": "Other Income",
}

EXPENSE_CATEGORIES = {
    "mortgage": "Mortgage",
    "insurance": "Insurance",
    "property_tax": "Property Tax",
    "electric": "Electric",
    "water": "Water",
    "other_expense": "Other Expense",
    "maintenance": "Maintenance",
}

CATEGORY_LABELS = dict(INCOME_CATEGORIES, **EXPENSE_CATEGORIES)

MONTHS = ["January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November", "December"]


def set_db_path(path):
    """Point the module at a different database file (used by the tests)."""
    global DB_PATH
    DB_PATH = path


@contextmanager
def connect():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS properties (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                name       TEXT NOT NULL,
                unit_count INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS units (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                property_id  INTEGER NOT NULL REFERENCES properties(id),
                name         TEXT NOT NULL,
                monthly_rent REAL NOT NULL DEFAULT 0,
                active       INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS monthly_entries (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                property_id INTEGER NOT NULL REFERENCES properties(id),
                unit_id     INTEGER REFERENCES units(id),
                year        INTEGER NOT NULL,
                month       INTEGER NOT NULL,
                type        TEXT NOT NULL,
                category    TEXT NOT NULL,
                amount      REAL NOT NULL DEFAULT 0,
                description TEXT,
                date        TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_entries_lookup
                ON monthly_entries (property_id, year, month);
            """
        )


# ---------------------------------------------------------------- properties

def add_property(name, unit_count):
    unit_count = max(0, int(unit_count))
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO properties (name, unit_count) VALUES (?, ?)", (name.strip(), unit_count)
        )
        pid = cur.lastrowid
        for i in range(1, unit_count + 1):
            conn.execute(
                "INSERT INTO units (property_id, name, monthly_rent) VALUES (?, ?, 0)",
                (pid, "Unit %d" % i),
            )
    return pid


def list_properties():
    with connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM properties ORDER BY id")]


def get_property(property_id):
    with connect() as conn:
        row = conn.execute("SELECT * FROM properties WHERE id = ?", (property_id,)).fetchone()
    return dict(row) if row else None


def update_property_name(property_id, name):
    with connect() as conn:
        conn.execute("UPDATE properties SET name = ? WHERE id = ?", (name.strip(), property_id))


def delete_property(property_id):
    """Removes the property with all of its units and financial history."""
    with connect() as conn:
        conn.execute("DELETE FROM monthly_entries WHERE property_id = ?", (property_id,))
        conn.execute("DELETE FROM units WHERE property_id = ?", (property_id,))
        conn.execute("DELETE FROM properties WHERE id = ?", (property_id,))


# --------------------------------------------------------------------- units

def list_units(property_id, include_inactive=False):
    sql = "SELECT * FROM units WHERE property_id = ?"
    if not include_inactive:
        sql += " AND active = 1"
    sql += " ORDER BY id"
    with connect() as conn:
        return [dict(r) for r in conn.execute(sql, (property_id,))]


def update_unit(unit_id, name, monthly_rent):
    with connect() as conn:
        conn.execute(
            "UPDATE units SET name = ?, monthly_rent = ? WHERE id = ?",
            (name.strip(), float(monthly_rent), unit_id),
        )


def set_unit_count(property_id, new_count):
    """Grow or shrink a property.

    Extra units are never deleted -- they are only marked inactive so their
    historical entries stay intact and keep showing up in old reports.
    """
    new_count = max(0, int(new_count))
    units = list_units(property_id)                       # currently active
    all_units = list_units(property_id, include_inactive=True)
    with connect() as conn:
        if new_count < len(units):
            for u in units[new_count:]:
                conn.execute("UPDATE units SET active = 0 WHERE id = ?", (u["id"],))
        else:
            next_number = len(all_units) + 1
            for _ in range(new_count - len(units)):
                conn.execute(
                    "INSERT INTO units (property_id, name, monthly_rent) VALUES (?, ?, 0)",
                    (property_id, "Unit %d" % next_number),
                )
                next_number += 1
        conn.execute("UPDATE properties SET unit_count = ? WHERE id = ?", (new_count, property_id))


# ------------------------------------------------------------------- entries

def add_entry(property_id, unit_id, year, month, type_, category, amount,
              description="", date=None):
    date = date or "%04d-%02d-01" % (year, month)
    with connect() as conn:
        cur = conn.execute(
            """INSERT INTO monthly_entries
               (property_id, unit_id, year, month, type, category, amount, description, date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (property_id, unit_id, int(year), int(month), type_, category,
             float(amount), description or "", date),
        )
        return cur.lastrowid


def update_entry(entry_id, unit_id, year, month, category, amount, description, date):
    type_ = "income" if category in INCOME_CATEGORIES else "expense"
    with connect() as conn:
        conn.execute(
            """UPDATE monthly_entries
               SET unit_id = ?, year = ?, month = ?, type = ?, category = ?,
                   amount = ?, description = ?, date = ?
               WHERE id = ?""",
            (unit_id, int(year), int(month), type_, category, float(amount),
             description or "", date, entry_id),
        )


def delete_entry(entry_id):
    with connect() as conn:
        conn.execute("DELETE FROM monthly_entries WHERE id = ?", (entry_id,))


def get_entry(entry_id):
    with connect() as conn:
        row = conn.execute("SELECT * FROM monthly_entries WHERE id = ?", (entry_id,)).fetchone()
    return dict(row) if row else None


def get_entries(property_id=None, year=None, month=None, unit_id="any", type_=None,
                category=None):
    """Returns a DataFrame of entries. `unit_id=None` means property-level only."""
    sql = ("SELECT e.*, u.name AS unit_name FROM monthly_entries e "
           "LEFT JOIN units u ON u.id = e.unit_id WHERE 1 = 1")
    args = []
    if property_id is not None:
        sql += " AND e.property_id = ?"; args.append(property_id)
    if year is not None:
        sql += " AND e.year = ?"; args.append(year)
    if month is not None:
        sql += " AND e.month = ?"; args.append(month)
    if unit_id != "any":
        if unit_id is None:
            sql += " AND e.unit_id IS NULL"
        else:
            sql += " AND e.unit_id = ?"; args.append(unit_id)
    if type_:
        sql += " AND e.type = ?"; args.append(type_)
    if category:
        sql += " AND e.category = ?"; args.append(category)
    sql += " ORDER BY e.date, e.id"
    with connect() as conn:
        df = pd.read_sql_query(sql, conn, params=args)
    df["unit_name"] = df["unit_name"].fillna("Property")
    return df


# ------------------------------------------------------------------- reports

def expected_units(property_id, year, month):
    """Units to bill for a month: the active ones plus any inactive unit that
    already has a rent entry that month (so history keeps making sense).
    `property_id=None` covers every property."""
    sql = """SELECT DISTINCT u.* FROM units u
             LEFT JOIN monthly_entries e
                    ON e.unit_id = u.id AND e.year = ? AND e.month = ?
                       AND e.category = 'rental'
             WHERE (u.active = 1 OR e.id IS NOT NULL)"""
    args = [year, month]
    if property_id is not None:
        sql += " AND u.property_id = ?"
        args.append(property_id)
    with connect() as conn:
        return [dict(r) for r in conn.execute(sql + " ORDER BY u.property_id, u.id", args)]


def month_summary(property_id, year, month):
    """Every number the monthly report and dashboard need.
    `property_id=None` totals every property."""
    df = get_entries(property_id, year, month)
    income = {c: 0.0 for c in INCOME_CATEGORIES}
    expenses = {c: 0.0 for c in EXPENSE_CATEGORIES}
    for _, r in df.iterrows():
        bucket = income if r["type"] == "income" else expenses
        if r["category"] in bucket:
            bucket[r["category"]] += r["amount"]

    expected = sum(u["monthly_rent"] for u in expected_units(property_id, year, month))
    collected = income["rental"]
    total_income = sum(income.values())
    total_expenses = sum(expenses.values())
    return {
        "income": income,
        "expenses": expenses,
        "total_income": total_income,
        "total_expenses": total_expenses,
        "net": total_income - total_expenses,
        "expected_rent": expected,
        "collected_rent": collected,
        "outstanding_rent": expected - collected,
        "collection_pct": (collected / expected * 100) if expected else 0.0,
    }


def unit_summary(property_id, year, month):
    """Per-unit breakdown plus a property-level row. Property expenses are
    never spread across units."""
    df = get_entries(property_id, year, month)
    rows = []
    for u in expected_units(property_id, year, month):
        mine = df[df["unit_id"] == u["id"]]
        collected = mine[mine["category"] == "rental"]["amount"].sum()
        other_income = mine[(mine["type"] == "income") & (mine["category"] != "rental")]["amount"].sum()
        expenses = mine[mine["type"] == "expense"]["amount"].sum()
        rows.append({
            "Unit": u["name"],
            "Expected Rent": u["monthly_rent"],
            "Collected": collected,
            "Other Income": other_income,
            "Expenses": expenses,
            "Net": collected + other_income - expenses,
        })
    prop = df[df["unit_id"].isna()]
    property_level = {
        "Income": prop[prop["type"] == "income"]["amount"].sum(),
        "Expenses": prop[prop["type"] == "expense"]["amount"].sum(),
    }
    property_level["Net"] = property_level["Income"] - property_level["Expenses"]
    return pd.DataFrame(rows), property_level


def year_summary(property_id, year):
    """Month-by-month totals, category totals and yearly rent collection.
    `property_id=None` totals every property."""
    df = get_entries(property_id, year)
    months = []
    expected_total = 0.0
    for m in range(1, 13):
        sub = df[df["month"] == m]
        income = sub[sub["type"] == "income"]["amount"].sum()
        expense = sub[sub["type"] == "expense"]["amount"].sum()
        expected_total += sum(u["monthly_rent"] for u in expected_units(property_id, year, m))
        months.append({"Month": MONTHS[m - 1], "Income": income,
                       "Expenses": expense, "Net": income - expense})
    months_df = pd.DataFrame(months)

    by_category = []
    for cat, label in CATEGORY_LABELS.items():
        total = df[df["category"] == cat]["amount"].sum()
        if total:
            by_category.append({
                "Category": label,
                "Type": "Income" if cat in INCOME_CATEGORIES else "Expense",
                "Amount": total,
            })
    collected = df[df["category"] == "rental"]["amount"].sum()
    return {
        "months": months_df,
        "by_category": pd.DataFrame(by_category),
        "total_income": months_df["Income"].sum(),
        "total_expenses": months_df["Expenses"].sum(),
        "net": months_df["Net"].sum(),
        "expected_rent": expected_total,
        "collected_rent": collected,
        "outstanding_rent": expected_total - collected,
        "collection_pct": (collected / expected_total * 100) if expected_total else 0.0,
    }


def year_unit_summary(property_id, year):
    """Per-unit totals for the whole year."""
    df = get_entries(property_id, year)
    units = {}
    for m in range(1, 13):
        for u in expected_units(property_id, year, m):
            row = units.setdefault(u["id"], {"Unit": u["name"], "Expected": 0.0,
                                             "Collected": 0.0, "Other Income": 0.0,
                                             "Expenses": 0.0})
            row["Unit"] = u["name"]
            row["Expected"] += u["monthly_rent"]
    for uid, row in units.items():
        mine = df[df["unit_id"] == uid]
        row["Collected"] = mine[mine["category"] == "rental"]["amount"].sum()
        row["Other Income"] = mine[(mine["type"] == "income") & (mine["category"] != "rental")]["amount"].sum()
        row["Expenses"] = mine[mine["type"] == "expense"]["amount"].sum()
        row["Net"] = row["Collected"] + row["Other Income"] - row["Expenses"]
    return pd.DataFrame(list(units.values()))


def replace_month(property_id, year, month, rent, lines):
    """Save the whole monthly entry screen in one go.

    `rent`  -- {unit_id: amount collected}
    `lines` -- [(category, unit_id, amount, description), ...] for every income
               and expense line on screen; `unit_id=None` means property-level.

    The screen shows every non-maintenance entry for the month, so the month is
    simply rewritten from what is on screen. Maintenance is entered elsewhere
    and is never touched. Zero-amount lines are not stored.
    """
    with connect() as conn:
        conn.execute(
            """DELETE FROM monthly_entries
               WHERE property_id = ? AND year = ? AND month = ?
                 AND category != 'maintenance'""",
            (property_id, int(year), int(month)),
        )
        date = "%04d-%02d-01" % (year, month)
        for unit_id, amount in rent.items():
            if amount:
                conn.execute(
                    """INSERT INTO monthly_entries
                       (property_id, unit_id, year, month, type, category, amount,
                        description, date)
                       VALUES (?, ?, ?, ?, 'income', 'rental', ?, '', ?)""",
                    (property_id, unit_id, int(year), int(month), float(amount), date),
                )
        for category, unit_id, amount, description in lines:
            if not category or not amount:
                continue
            type_ = "income" if category in INCOME_CATEGORIES else "expense"
            conn.execute(
                """INSERT INTO monthly_entries
                   (property_id, unit_id, year, month, type, category, amount,
                    description, date)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (property_id, unit_id, int(year), int(month), type_, category,
                 float(amount), description or "", date),
            )


def property_month_breakdown(year, month):
    """One row per property for a single month."""
    rows = []
    for p in list_properties():
        s = month_summary(p["id"], year, month)
        rows.append({"Property": p["name"],
                     "Expected Rent": s["expected_rent"],
                     "Collected": s["collected_rent"],
                     "Income": s["total_income"],
                     "Expenses": s["total_expenses"],
                     "Net": s["net"]})
    return pd.DataFrame(rows, columns=["Property", "Expected Rent", "Collected",
                                       "Income", "Expenses", "Net"])


def property_year_breakdown(year):
    """One row per property for a whole year."""
    rows = []
    for p in list_properties():
        y = year_summary(p["id"], year)
        rows.append({"Property": p["name"],
                     "Expected Rent": y["expected_rent"],
                     "Collected": y["collected_rent"],
                     "Income": y["total_income"],
                     "Expenses": y["total_expenses"],
                     "Net": y["net"]})
    return pd.DataFrame(rows, columns=["Property", "Expected Rent", "Collected",
                                       "Income", "Expenses", "Net"])
