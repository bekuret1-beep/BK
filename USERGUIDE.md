# User Guide

Everything you need to run the Property Income & Expense Tracker and use it
day to day. If you just want the short version, see [README.md](README.md).

---

## 1. Getting it running

### First time

You need Python 3.9 or newer. From the project folder:

```bash
python3 -m venv .venv          # create an isolated environment
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

That installs Streamlit and pandas. Nothing else is needed -- no database
server, no Node, no accounts.

### Every time

```bash
source .venv/bin/activate
streamlit run app.py
```

Your browser opens at **http://localhost:8501**. If it doesn't, open that
address yourself. Leave the terminal window running while you use the app;
press `Ctrl+C` there to stop it.

You can skip the activate step by calling the environment's Python directly:

```bash
.venv/bin/streamlit run app.py
```

### Where your data lives

Everything is in one SQLite file, `data/finance.db`, created automatically the
first time the app starts. To back up your books, copy that file. To start
fresh, delete it and restart.

To work in a different file -- a demo database, or a second set of books --
set `PROPERTY_TRACKER_DB` before launching:

```bash
PROPERTY_TRACKER_DB=/tmp/demo.db streamlit run app.py
```

The **Settings** page always shows which file the running app is using.

### Changing the look

`.streamlit/config.toml` holds the colours. A dark palette is included there,
commented out at the bottom -- comment out the two blocks above it, uncomment
the dark block, and restart the app.

---

## 2. The layout

The sidebar has the property selector at the top and the menu below it:

```
Dashboard         this month at a glance
Monthly Entry     the main screen -- rent, income, expenses
Maintenance       occasional dated repairs
Transactions      everything ever saved
Monthly Report    one month in detail
Annual Report     a whole year
Properties        add properties, rename units, set rents
Settings          database path, export, delete a property
```

The property you pick in the sidebar is the one every page works on. Its name
and unit count appear as the page heading.

---

## 3. Setting up a property

Go to **Properties**.

1. Under *Add a property*, type the address or name and the number of units,
   then press **Add property**. Units are created for you and named `Unit 1`,
   `Unit 2`, and so on.
2. The property now appears in the sidebar selector. Pick it.
3. Under *Units*, edit the table: rename each unit however you like ("2A",
   "Rear cottage", "Shop") and type its **Monthly Rent** -- the rent you expect
   each month. Press **Save units**.

Expected rent is what the reports compare actual collections against, so it is
worth setting before you enter your first month.

### Changing the number of units later

Edit the count in *Edit &lt;property&gt;* and press **Save property**.

* **Raising it** adds new units, numbered on from the highest one that has ever
  existed.
* **Lowering it** does *not* delete anything. The extra units are retired: they
  disappear from the entry screens but keep every entry they ever had, so old
  reports stay correct. Retired units are listed at the bottom of the page and
  still appear in the Transactions unit filter.

---

## 4. Entering a month

**Monthly Entry** is where you will spend most of your time. Pick the month and
year at the top, then work down the screen. The whole page is one form --
nothing is saved until you press **SAVE MONTH**.

### Rent

One row per unit, with the expected rent already filled in and greyed out.
Type what you actually collected in **Actual Collected**. Leave a unit at 0 if
nothing came in.

### Other Income and Expenses

Two editable grids. Each starts with one blank row per standard category:

* **Other Income** -- Garage Rented, Late Payment, Other Income
* **Expenses** -- Mortgage, Insurance, Property Tax, Electric, Water, Other
  Expense

Each row has four columns:

| Column | What it means |
| --- | --- |
| Category | Pick from the list |
| Applies to | `Property` for the whole building, or a specific unit |
| Amount | The figure. Rows left at 0 are simply not saved |
| Description | Free text -- useful for Other Income / Other Expense |

The grids grow. Click the **+** at the bottom of a grid to add a row, or the
trash icon on the left of a row to remove it. A category can appear as many
times as you need, so a single month can hold a garage for Unit 1 *and* a
garage for Unit 3, or an electric bill for every unit plus one for the common
areas.

**Applies to** matters for the per-unit reports. Property-level lines are never
divided across units -- they are reported on their own line instead.

### Saving

Press **SAVE MONTH**. Underneath the form you'll immediately see Collected,
Outstanding, Total Income and Net for that month.

> **Important:** saving rewrites the whole month from what is on screen. That
> is what makes corrections easy -- change a number, save, done -- but it also
> means deleting a row from a grid deletes that entry. Maintenance is the one
> exception: it is never touched by SAVE MONTH.

Switching to another month reloads that month's real saved values, so you can
move around freely. Just remember to save before you switch away from a month
you've been typing in.

### A typical month

1. Pick the month.
2. Type collected rent for each unit.
3. Add the garage and late-payment rows if any.
4. Fill in mortgage, insurance, tax, electric, water.
5. **SAVE MONTH**.

A minute or two, once a month.

---

## 5. Maintenance

Repairs happen on a date, not on a month, so they get their own page.

Fill in **Date**, **Applies to** (property or a unit), **Amount** and
**Description**, then press **SAVE**. The 25 most recent entries are listed
below, newest first.

To fix or remove one, use *Edit / delete an entry* under the list: choose the
entry from the dropdown, change what you need, and press **Save changes** or
**Delete**.

Maintenance shows up as an expense in every report, alongside the categories
you enter on the Monthly Entry screen.

---

## 6. Finding and fixing entries

**Transactions** shows every entry ever saved for the current property.

Filter with the four dropdowns -- Year, Month, Unit, Type. The Unit filter has
two special options: `All` for everything, and `Property` for property-level
lines only. Under the table you get income, expense and net totals for whatever
the filters matched, plus a **Download CSV** button for exactly that view.

The same *Edit / delete an entry* panel sits at the bottom. Here you can change
an entry's date, category, what it applies to, amount and description -- so you
can move a line to a different unit or reclassify it without retyping the
month.

Every report recalculates from the entries themselves, so an edit or a delete
shows up everywhere the moment you make it.

---

## 7. Reading the reports

### Dashboard

Pick a month; get the headline numbers: expected rent, collected, outstanding,
total income, total expenses, net cash flow, and the collection percentage.
Below them, a bar chart of income vs. expenses for each month of that year
(shown once the year has some data).

### Monthly Report

Income and expense totals by category side by side, then:

* **NET CASH FLOW** -- income minus expenses
* **Expected Rent / Rent Collected / Outstanding / Collection %**
* **Unit breakdown** -- expected, collected, other income, expenses and net for
  each unit
* A caption underneath with the property-level income, expenses and net that
  were *not* attributed to any unit

### Annual Report

Pick a year and get a month-by-month table of income, expenses and net, with an
`ANNUAL TOTAL` row, then annual totals by category, the year's rent collection
figures, and a per-unit table ending in a `PROPERTY TOTAL` row.

### Reporting across properties

Once you have more than one property, both report pages show a **Report on**
switch:

* **This property** -- the per-unit view described above.
* **All properties** -- totals for the whole portfolio, with a *By property*
  table in place of the unit breakdown, ending in an `ALL PROPERTIES` row.

### How the numbers are worked out

* `Balance / Outstanding = Expected Rent - Actual Collected`
* `Collection % = Actual Collected / Expected Rent`
* Expected rent for a month counts the active units plus any retired unit that
  actually has entries in that month, so past months keep totalling correctly.
* Property-level income and expenses are reported separately and never split
  across units.

---

## 8. Settings

Shows the database file path in use and how many transactions the current
property has, offers a CSV export of everything for that property, and -- under
*Danger zone* -- deletes the property.

Deleting removes the property, its units and all of its financial history, and
cannot be undone. You have to tick the confirmation box before the button
becomes active. Copy `data/finance.db` first if you're unsure.

---

## 9. Checking the maths

```bash
.venv/bin/python test_app.py
```

75 checks run against a temporary database -- your own data is never touched --
covering rent collection, several lines in one category, unit vs. property
expenses, portfolio totals, edits, deletes, and 1-, 3- and 20-unit properties.
The last line reports how many passed.

---

## 10. Troubleshooting

**`streamlit: command not found`** -- the virtual environment isn't active. Run
`source .venv/bin/activate`, or call `.venv/bin/streamlit run app.py`.

**Port 8501 is already in use** -- another copy is running. Close it, or use a
different port: `streamlit run app.py --server.port 8502`.

**The browser doesn't open** -- go to http://localhost:8501 yourself.

**My changes didn't save** -- on Monthly Entry, nothing is stored until you
press **SAVE MONTH**. Changing month or page first discards what you typed.

**A row I deleted from a grid came back** -- you deleted the row but didn't
press **SAVE MONTH**; the grid reloaded from the database.

**A unit disappeared from the entry screen** -- it was retired when the unit
count was lowered. Its history is intact; raise the count on Properties to get
new units, or use the Transactions unit filter to see the old one's entries.

**The reports look wrong** -- check the *Applies to* column on the Transactions
page. A line recorded against `Property` never appears in a unit's row; it is
in the property-level caption instead.

**I want to start over** -- stop the app, delete `data/finance.db`, restart.
