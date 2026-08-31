# Property Income & Expense Tracker

A small local app for tracking rent, income and expenses across rental
properties. Python + Streamlit + SQLite. No accounts, no cloud, no tenant or
lease management -- it is a spreadsheet with a good UI.

Full walkthrough: **[USERGUIDE.md](USERGUIDE.md)**.

## Requirements

* Python 3.9 or newer
* No other services -- the database is a single SQLite file on disk

## Install and run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501 and stores everything in
`data/finance.db`, created automatically on first run. Stop it with `Ctrl+C`.

Set `PROPERTY_TRACKER_DB=/some/other.db` to use a different file -- handy for a
throwaway play database:

```bash
PROPERTY_TRACKER_DB=/tmp/demo.db streamlit run app.py
```

## What it does

| Page | For |
| --- | --- |
| Dashboard | This month at a glance -- expected vs. collected rent, income, expenses, net |
| Monthly Entry | The main screen. Rent per unit plus income and expense grids, saved in one press |
| Maintenance | Occasional dated entries, with edit and delete |
| Transactions | Everything ever saved: filter, edit, delete, export CSV |
| Monthly Report | Totals by category, collection %, per-unit breakdown |
| Annual Report | Month-by-month table, category totals, per-unit totals for the year |
| Properties | Add properties, rename units, set expected rent, change unit count |
| Settings | Database path, full CSV export, delete a property |

With more than one property loaded, the two report pages gain a **Report on**
switch: *This property* or *All properties* for portfolio-wide totals.

## How it behaves

* Nothing is pre-calculated. Reports are computed from `monthly_entries` every
  time you look at them, so edits and deletes show up immediately.
* Property-level expenses are never divided among units; they are reported
  separately.
* Lowering a property's unit count retires the extra units instead of deleting
  them, so past reports keep their history.
* **SAVE MONTH** rewrites that month from what is on screen, so removing a grid
  row deletes the entry. Maintenance is never touched by it -- it has its own
  page.
* Colours live in `.streamlit/config.toml`. A dark palette is included there,
  commented out; swap the blocks and restart to use it.

## Files

```
app.py            all screens
database.py       SQLite schema, CRUD and report calculations
test_app.py       end-to-end check of the numbers
requirements.txt  streamlit, pandas
.streamlit/       theme colours
data/             SQLite database lives here (git-ignored)
```

## Tests

```bash
.venv/bin/python test_app.py
```

75 checks covering rent collection, several lines per category, unit vs.
property expenses, portfolio-wide totals, edits, deletes, and 1-, 3- and
20-unit properties. They run against a temporary database and never touch
`data/finance.db`.
