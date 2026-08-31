"""Property Income & Expense Tracker -- a simple Excel sheet with a good UI.

Run with:  streamlit run app.py
"""

import datetime as dt

import pandas as pd
import streamlit as st

import database as db

st.set_page_config(page_title="Property Income & Expense Tracker", page_icon="🏠",
                   layout="wide")

db.init_db()

# A little polish on top of .streamlit/config.toml. Translucent greys so it
# works with the light theme and the dark one.
st.markdown("""
<style>
  .block-container {padding-top: 2.5rem; padding-bottom: 4rem; max-width: 1180px;}
  h1 {font-size: 1.85rem; font-weight: 650; margin-bottom: .1rem;}
  h2 {font-size: 1.15rem; font-weight: 620; margin-top: 1.6rem;}
  h3 {font-size: 1rem; font-weight: 620;}
  [data-testid="stMetric"] {
      background: rgba(128,128,128,.07);
      border: 1px solid rgba(128,128,128,.22);
      border-radius: .7rem;
      padding: .75rem 1rem;
  }
  [data-testid="stMetricLabel"] p {font-size: .8rem; opacity: .7;}
  [data-testid="stMetricValue"] {font-size: 1.45rem; font-weight: 600;}
  [data-testid="stSidebarNav"] {padding-top: 0;}
  section[data-testid="stSidebar"] h1 {font-size: 1.2rem;}
  /* Sidebar menu: full-width rows, label left, no gap between them. */
  .st-key-nav button {
      justify-content: flex-start;
      text-align: left;
      font-weight: 500;
      padding: .42rem .7rem;
      border: none;
  }
  .st-key-nav button[kind="tertiary"]:hover,
  .st-key-nav [data-testid="stBaseButton-tertiary"]:hover {
      background: rgba(128,128,128,.22);
  }
  [data-testid="stForm"] {
      border: 1px solid rgba(128,128,128,.22);
      border-radius: .8rem;
      padding: 1.1rem 1.2rem;
  }
  [data-testid="stCaptionContainer"] {opacity: .8;}
</style>
""", unsafe_allow_html=True)

MONTHS = db.MONTHS
INCOME_CATEGORIES = db.INCOME_CATEGORIES
EXPENSE_CATEGORIES = db.EXPENSE_CATEGORIES
CATEGORY_LABELS = db.CATEGORY_LABELS

# Categories the fast monthly-entry form owns (maintenance is entered separately).
FORM_INCOME = ["garage", "late_payment", "other_income"]
FORM_EXPENSE = ["mortgage", "insurance", "property_tax", "electric", "water", "other_expense"]


def money(x):
    return "${:,.2f}".format(x or 0)


def money_df(df, columns):
    out = df.copy()
    for c in columns:
        out[c] = out[c].map(money)
    return out


def unit_picker(units, label, key, current_unit_id=None, help=None):
    """A 'Property or unit' selector. Returns a unit id or None for property-level."""
    options = [None] + [u["id"] for u in units]
    names = {None: "Property"}
    names.update({u["id"]: u["name"] for u in units})
    index = options.index(current_unit_id) if current_unit_id in options else 0
    return st.selectbox(label, options, index=index, key=key,
                        format_func=lambda x: names.get(x, "Property"), help=help)


# ------------------------------------------------------------------ sidebar

# The sidebar menu: label and icon. The functions behind them are in PAGES below.
MENU = [
    ("Dashboard", ":material/dashboard:"),
    ("Monthly Entry", ":material/edit_note:"),
    ("Maintenance", ":material/handyman:"),
    ("Transactions", ":material/receipt_long:"),
    ("Monthly Report", ":material/summarize:"),
    ("Annual Report", ":material/calendar_month:"),
    ("Properties", ":material/apartment:"),
    ("Settings", ":material/settings:"),
]


def go_to(name):
    st.session_state.page = name


st.sidebar.title("🏠 Property Tracker")

properties = db.list_properties()
if not properties:
    st.sidebar.info("Add your first property to get started.")
    page = "Properties"
    prop = None
else:
    names = {p["id"]: p["name"] for p in properties}
    pid = st.sidebar.selectbox("Property", list(names), format_func=lambda i: names[i],
                               key="current_property")
    prop = db.get_property(pid)
    if "page" not in st.session_state:
        st.session_state.page = "Dashboard"
    page = st.session_state.page
    # go_to() runs before the rerun, so the highlight is never a step behind.
    with st.sidebar.container(key="nav", gap=None):
        for name, icon in MENU:
            st.button(name, icon=icon, key="nav_" + name, width="stretch",
                      type="primary" if name == page else "tertiary",
                      on_click=go_to, args=(name,))

today = dt.date.today()

if prop:
    units = db.list_units(prop["id"])
    st.title(prop["name"])
    st.caption("%d Unit%s" % (prop["unit_count"], "" if prop["unit_count"] == 1 else "s"))
else:
    units = []
    st.title("Property Income & Expense Tracker")


def month_year_picker(key_prefix, default_month=None, default_year=None):
    c1, c2 = st.columns(2)
    month = c1.selectbox("Month", range(1, 13), index=(default_month or today.month) - 1,
                         format_func=lambda m: MONTHS[m - 1], key=key_prefix + "_month")
    years = list(range(today.year - 5, today.year + 3))
    year = c2.selectbox("Year", years, index=years.index(default_year or today.year),
                        key=key_prefix + "_year")
    return year, month


# ---------------------------------------------------------------- Dashboard

def page_dashboard():
    year, month = month_year_picker("dash")
    s = db.month_summary(prop["id"], year, month)
    st.subheader("%s %d" % (MONTHS[month - 1], year))

    c1, c2, c3 = st.columns(3)
    c1.metric("Expected Rent", money(s["expected_rent"]))
    c2.metric("Rent Collected", money(s["collected_rent"]))
    c3.metric("Outstanding Rent", money(s["outstanding_rent"]))

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Income", money(s["total_income"]))
    c2.metric("Total Expenses", money(s["total_expenses"]))
    c3.metric("Net Cash Flow", money(s["net"]))
    st.caption("Collection %.1f%%" % s["collection_pct"])

    y = db.year_summary(prop["id"], year)
    chart = y["months"].set_index("Month")[["Income", "Expenses"]]
    if chart.to_numpy().any():
        st.bar_chart(chart)


# ------------------------------------------------------------ Monthly Entry

def unit_labels(units):
    """Display labels for the 'Applies to' column, and the map back to ids."""
    by_label = {"Property": None}
    labels = ["Property"]
    for u in units:
        label = u["name"]
        n = 2
        while label in by_label:          # two units renamed the same way
            label = "%s (%d)" % (u["name"], n)
            n += 1
        by_label[label] = u["id"]
        labels.append(label)
    return labels, by_label


def line_grid(existing, categories, cat_labels, applies_labels, label_of_unit, key):
    """An editable grid of income (or expense) lines for the month.

    One row per line already saved, in category order, plus an empty row for
    each standard category that has none. Rows can be added and deleted, so a
    category can appear as many times as you like -- one garage per unit, one
    electric bill per unit, and so on.
    """
    rows = []
    for cat in categories:
        saved = existing[existing["category"] == cat].sort_values("id")
        if saved.empty:
            rows.append({"Category": cat_labels[cat], "Applies to": "Property",
                         "Amount": 0.0, "Description": ""})
            continue
        for _, r in saved.iterrows():
            unit_id = None if pd.isna(r["unit_id"]) else int(r["unit_id"])
            rows.append({"Category": cat_labels[cat],
                         "Applies to": label_of_unit.get(unit_id, "Property"),
                         "Amount": float(r["amount"]),
                         "Description": r["description"] or ""})
    df = pd.DataFrame(rows, columns=["Category", "Applies to", "Amount", "Description"])
    return st.data_editor(
        df, num_rows="dynamic", hide_index=True, width="stretch", key=key,
        column_config={
            "Category": st.column_config.SelectboxColumn(
                options=[cat_labels[c] for c in categories], required=True, width="medium"),
            "Applies to": st.column_config.SelectboxColumn(
                options=applies_labels, required=True, width="medium",
                help="The whole property, or one unit."),
            "Amount": st.column_config.NumberColumn(format="$%.2f", min_value=0.0, step=50.0),
            "Description": st.column_config.TextColumn(width="large"),
        })


def grid_lines(edited, cat_by_label, unit_by_label):
    """Turn an edited grid back into (category, unit_id, amount, description)."""
    lines = []
    for _, r in edited.iterrows():
        category = cat_by_label.get(r["Category"])
        amount = 0.0 if pd.isna(r["Amount"]) else float(r["Amount"])
        description = "" if pd.isna(r["Description"]) else str(r["Description"])
        if category and amount:
            lines.append((category, unit_by_label.get(r["Applies to"]), amount, description))
    return lines


def page_monthly_entry():
    year, month = month_year_picker("entry")
    if not units:
        st.warning("This property has no units. Add some on the Properties page.")
        return

    existing = db.get_entries(prop["id"], year, month)
    # Widget keys carry the month so switching months reloads the real values.
    sfx = "_%d_%d_%d" % (prop["id"], year, month)
    applies_labels, unit_by_label = unit_labels(units)
    label_of_unit = {v: k for k, v in unit_by_label.items()}
    income_by_label = {v: k for k, v in INCOME_CATEGORIES.items() if k in FORM_INCOME}
    expense_by_label = {v: k for k, v in EXPENSE_CATEGORIES.items() if k in FORM_EXPENSE}

    rent_rows = []
    for u in units:
        match = existing[(existing["category"] == "rental") & (existing["unit_id"] == u["id"])]
        rent_rows.append({"Unit": u["name"], "Expected Rent": u["monthly_rent"],
                          "Actual Collected": float(match["amount"].sum())})
    rent_df = pd.DataFrame(rent_rows)

    with st.form("monthly_entry"):
        st.subheader("Rent")
        edited_rent = st.data_editor(
            rent_df, hide_index=True, width="stretch", key="rent_editor" + sfx,
            disabled=["Unit", "Expected Rent"],
            column_config={
                "Expected Rent": st.column_config.NumberColumn(format="$%.2f", disabled=True),
                "Actual Collected": st.column_config.NumberColumn(format="$%.2f", min_value=0.0,
                                                                 step=50.0),
            })
        st.caption("Expected total %s" % money(rent_df["Expected Rent"].sum()))

        st.subheader("Other Income")
        st.caption("Add a row for every line -- a garage per unit, several late "
                   "payments, anything. Each row is either the property or one unit.")
        edited_income = line_grid(existing, FORM_INCOME, INCOME_CATEGORIES, applies_labels,
                                  label_of_unit, "income_grid" + sfx)

        st.subheader("Expenses")
        st.caption("Same here -- e.g. one electric row per unit plus a property row. "
                   "Maintenance is entered on its own page.")
        edited_expense = line_grid(existing, FORM_EXPENSE, EXPENSE_CATEGORIES, applies_labels,
                                   label_of_unit, "expense_grid" + sfx)

        if st.form_submit_button("SAVE MONTH", type="primary"):
            rent = {}
            for i, u in enumerate(units):
                amount = edited_rent.iloc[i]["Actual Collected"]
                rent[u["id"]] = 0.0 if pd.isna(amount) else float(amount)
            lines = (grid_lines(edited_income, income_by_label, unit_by_label)
                     + grid_lines(edited_expense, expense_by_label, unit_by_label))
            db.replace_month(prop["id"], year, month, rent, lines)
            st.success("Saved %s %d." % (MONTHS[month - 1], year))
            st.rerun()

    s = db.month_summary(prop["id"], year, month)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Collected", money(s["collected_rent"]))
    c2.metric("Outstanding", money(s["outstanding_rent"]))
    c3.metric("Total Income", money(s["total_income"]))
    c4.metric("Net", money(s["net"]))


# -------------------------------------------------------------- Maintenance

def page_maintenance():
    st.subheader("Add maintenance")
    with st.form("maintenance", clear_on_submit=True):
        c1, c2, c3 = st.columns([2, 2, 2])
        date = c1.date_input("Date", value=today, key="mt_date")
        with c2:
            uid = unit_picker(units, "Applies to", "mt_unit")
        amount = c3.number_input("Amount", min_value=0.0, step=25.0, key="mt_amount")
        desc = st.text_input("Description", key="mt_desc")
        if st.form_submit_button("SAVE", type="primary"):
            if amount <= 0:
                st.error("Enter an amount.")
            else:
                db.add_entry(prop["id"], uid, date.year, date.month, "expense",
                             "maintenance", amount, desc, date.isoformat())
                st.success("Maintenance saved.")
                st.rerun()

    st.subheader("Recent maintenance")
    df = db.get_entries(prop["id"], category="maintenance").sort_values("date", ascending=False)
    if df.empty:
        st.info("No maintenance entries yet.")
        return
    view = df[["date", "unit_name", "description", "amount"]].head(25)
    view.columns = ["Date", "Applies to", "Description", "Amount"]
    st.dataframe(money_df(view, ["Amount"]), hide_index=True, width="stretch")
    edit_delete_entry(df, "maint")


# -------------------------------------------------- shared edit/delete panel

def edit_delete_entry(df, key_prefix):
    """One little editor used by Maintenance and Transactions."""
    st.markdown("**Edit / delete an entry**")
    ids = df["id"].tolist()
    labels = {int(r["id"]): "#%d  %s  %s  %s  %s" %
              (r["id"], r["date"], r["unit_name"], CATEGORY_LABELS.get(r["category"],
               r["category"]), money(r["amount"])) for _, r in df.iterrows()}
    entry_id = st.selectbox("Entry", ids, format_func=lambda i: labels[int(i)],
                            key=key_prefix + "_pick")
    entry = db.get_entry(int(entry_id))
    if not entry:
        return
    all_units = db.list_units(prop["id"], include_inactive=True)
    k = "%s_%s_" % (key_prefix, entry_id)   # per-entry keys, same reason
    with st.form(key_prefix + "_edit"):
        c1, c2, c3 = st.columns(3)
        date = c1.date_input("Date", value=dt.date.fromisoformat(entry["date"]),
                             key=k + "d")
        categories = list(CATEGORY_LABELS)
        category = c2.selectbox("Category", categories,
                                index=categories.index(entry["category"]),
                                format_func=lambda c: CATEGORY_LABELS[c],
                                key=k + "c")
        with c3:
            uid = unit_picker(all_units, "Applies to", k + "u", entry["unit_id"])
        c1, c2 = st.columns([1, 3])
        amount = c1.number_input("Amount", value=float(entry["amount"]), min_value=0.0,
                                 step=25.0, key=k + "a")
        desc = c2.text_input("Description", value=entry["description"] or "",
                             key=k + "desc")
        c1, c2 = st.columns(2)
        if c1.form_submit_button("Save changes", type="primary"):
            db.update_entry(entry["id"], uid, date.year, date.month, category, amount,
                            desc, date.isoformat())
            st.success("Updated.")
            st.rerun()
        if c2.form_submit_button("Delete"):
            db.delete_entry(entry["id"])
            st.warning("Deleted.")
            st.rerun()


# ------------------------------------------------------------- Transactions

def page_transactions():
    st.subheader("Transactions")
    c1, c2, c3, c4 = st.columns(4)
    years = ["All"] + list(range(today.year - 5, today.year + 3))
    year = c1.selectbox("Year", years, index=years.index(today.year), key="tx_year")
    month = c2.selectbox("Month", ["All"] + list(range(1, 13)),
                         format_func=lambda m: m if m == "All" else MONTHS[m - 1],
                         key="tx_month")
    all_units = db.list_units(prop["id"], include_inactive=True)
    unit_options = ["All", "Property"] + [u["id"] for u in all_units]
    unit_names = {u["id"]: u["name"] for u in all_units}
    unit_choice = c3.selectbox("Unit", unit_options,
                               format_func=lambda x: unit_names.get(x, x), key="tx_unit")
    type_ = c4.selectbox("Type", ["All", "income", "expense"], key="tx_type")

    unit_filter = "any"
    if unit_choice == "Property":
        unit_filter = None
    elif unit_choice != "All":
        unit_filter = unit_choice

    df = db.get_entries(prop["id"],
                        None if year == "All" else year,
                        None if month == "All" else month,
                        unit_filter,
                        None if type_ == "All" else type_)
    if df.empty:
        st.info("No transactions match these filters.")
        return

    view = df[["id", "date", "unit_name", "type", "category", "description", "amount"]].copy()
    view["category"] = view["category"].map(lambda c: CATEGORY_LABELS.get(c, c))
    view.columns = ["ID", "Date", "Unit", "Type", "Category", "Description", "Amount"]
    st.dataframe(money_df(view, ["Amount"]), hide_index=True, width="stretch")

    income = df[df["type"] == "income"]["amount"].sum()
    expense = df[df["type"] == "expense"]["amount"].sum()
    st.caption("Income %s  |  Expenses %s  |  Net %s"
               % (money(income), money(expense), money(income - expense)))
    st.download_button("Download CSV", view.to_csv(index=False).encode("utf-8"),
                       "transactions.csv", "text/csv")
    edit_delete_entry(df, "tx")


# ----------------------------------------------------------- Monthly Report

def report_scope(key):
    """Report on the selected property, or on everything at once."""
    if len(properties) < 2:
        return prop["id"], prop["name"]
    choice = st.radio("Report on", ["This property", "All properties"],
                      horizontal=True, key=key)
    if choice == "All properties":
        return None, "All properties (%d)" % len(properties)
    return prop["id"], prop["name"]


def page_monthly_report():
    target, scope_name = report_scope("rep_scope")
    year, month = month_year_picker("rep")
    s = db.month_summary(target, year, month)
    st.subheader("%s -- %s %d" % (scope_name, MONTHS[month - 1], year))

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Income**")
        rows = [{"Category": INCOME_CATEGORIES[c], "Amount": s["income"][c]}
                for c in INCOME_CATEGORIES]
        rows.append({"Category": "TOTAL INCOME", "Amount": s["total_income"]})
        st.dataframe(money_df(pd.DataFrame(rows), ["Amount"]), hide_index=True,
                     width="stretch")
    with c2:
        st.markdown("**Expenses**")
        rows = [{"Category": EXPENSE_CATEGORIES[c], "Amount": s["expenses"][c]}
                for c in EXPENSE_CATEGORIES]
        rows.append({"Category": "TOTAL EXPENSES", "Amount": s["total_expenses"]})
        st.dataframe(money_df(pd.DataFrame(rows), ["Amount"]), hide_index=True,
                     width="stretch")

    st.metric("NET CASH FLOW", money(s["net"]))
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Expected Rent", money(s["expected_rent"]))
    c2.metric("Rent Collected", money(s["collected_rent"]))
    c3.metric("Outstanding", money(s["outstanding_rent"]))
    c4.metric("Collection %", "%.1f%%" % s["collection_pct"])

    if target is None:
        st.markdown("**By property**")
        breakdown = db.property_month_breakdown(year, month)
        money_cols = ["Expected Rent", "Collected", "Income", "Expenses", "Net"]
        total = {"Property": "ALL PROPERTIES"}
        for c in money_cols:
            total[c] = breakdown[c].sum()
        breakdown = pd.concat([breakdown, pd.DataFrame([total])], ignore_index=True)
        st.dataframe(money_df(breakdown, money_cols), hide_index=True, width="stretch")
        return

    st.markdown("**Unit breakdown**")
    unit_df, property_level = db.unit_summary(target, year, month)
    if unit_df.empty:
        st.info("No units.")
    else:
        st.dataframe(money_df(unit_df, ["Expected Rent", "Collected", "Other Income",
                                        "Expenses", "Net"]),
                     hide_index=True, width="stretch")
    st.caption("Property-level (not split across units) -- income %s, expenses %s, net %s"
               % (money(property_level["Income"]), money(property_level["Expenses"]),
                  money(property_level["Net"])))


# ------------------------------------------------------------ Annual Report

def page_annual_report():
    target, scope_name = report_scope("ann_scope")
    years = list(range(today.year - 5, today.year + 3))
    year = st.selectbox("Year", years, index=years.index(today.year), key="ann_year")
    y = db.year_summary(target, year)

    st.subheader("%s -- %d" % (scope_name, year))
    table = y["months"].copy()
    table.loc[len(table)] = {"Month": "ANNUAL TOTAL", "Income": y["total_income"],
                             "Expenses": y["total_expenses"], "Net": y["net"]}
    st.dataframe(money_df(table, ["Income", "Expenses", "Net"]), hide_index=True,
                 width="stretch")

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Income", money(y["total_income"]))
    c2.metric("Total Expenses", money(y["total_expenses"]))
    c3.metric("Net Cash Flow", money(y["net"]))

    st.markdown("**Totals by category**")
    if y["by_category"].empty:
        st.info("Nothing recorded for this year.")
    else:
        st.dataframe(money_df(y["by_category"], ["Amount"]), hide_index=True,
                     width="stretch")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Annual Expected Rent", money(y["expected_rent"]))
    c2.metric("Annual Actual Rent", money(y["collected_rent"]))
    c3.metric("Annual Outstanding", money(y["outstanding_rent"]))
    c4.metric("Collection %", "%.1f%%" % y["collection_pct"])

    if target is None:
        st.markdown("**By property**")
        breakdown = db.property_year_breakdown(year)
        money_cols = ["Expected Rent", "Collected", "Income", "Expenses", "Net"]
        total = {"Property": "ALL PROPERTIES"}
        for c in money_cols:
            total[c] = breakdown[c].sum()
        breakdown = pd.concat([breakdown, pd.DataFrame([total])], ignore_index=True)
        st.dataframe(money_df(breakdown, money_cols), hide_index=True, width="stretch")
        return

    st.markdown("**By unit**")
    unit_df = db.year_unit_summary(target, year)
    if unit_df.empty:
        st.info("No units.")
    else:
        total = {"Unit": "PROPERTY TOTAL"}
        for c in ["Expected", "Collected", "Other Income", "Expenses", "Net"]:
            total[c] = unit_df[c].sum()
        unit_df = pd.concat([unit_df, pd.DataFrame([total])], ignore_index=True)
        st.dataframe(money_df(unit_df, ["Expected", "Collected", "Other Income",
                                        "Expenses", "Net"]),
                     hide_index=True, width="stretch")


# --------------------------------------------------------------- Properties

def page_properties():
    st.subheader("Add a property")
    with st.form("add_property", clear_on_submit=True):
        c1, c2 = st.columns([3, 1])
        name = c1.text_input("Property address / name")
        count = c2.number_input("Number of units", min_value=1, max_value=200, value=1, step=1)
        if st.form_submit_button("Add property", type="primary"):
            if not name.strip():
                st.error("Enter a name.")
            else:
                db.add_property(name, count)
                st.success("Added %s with %d unit(s)." % (name, count))
                st.rerun()

    if not prop:
        return

    st.divider()
    st.subheader("Edit %s" % prop["name"])
    with st.form("edit_property"):
        c1, c2 = st.columns([3, 1])
        name = c1.text_input("Property address / name", value=prop["name"])
        count = c2.number_input("Number of units", min_value=0, max_value=200,
                                value=int(prop["unit_count"]), step=1)
        st.caption("Reducing the count keeps old units and their history -- they are "
                   "just hidden from new entry.")
        if st.form_submit_button("Save property"):
            db.update_property_name(prop["id"], name)
            if int(count) != int(prop["unit_count"]):
                db.set_unit_count(prop["id"], count)
            st.success("Saved.")
            st.rerun()

    st.subheader("Units")
    if not units:
        st.info("No active units.")
    else:
        with st.form("edit_units"):
            edited = st.data_editor(
                pd.DataFrame([{"Unit": u["name"], "Monthly Rent": u["monthly_rent"]}
                              for u in units]),
                hide_index=True, width="stretch", key="units_editor_%d" % prop["id"],
                column_config={"Monthly Rent": st.column_config.NumberColumn(
                    format="$%.2f", min_value=0.0, step=50.0)})
            if st.form_submit_button("Save units", type="primary"):
                for i, u in enumerate(units):
                    db.update_unit(u["id"], str(edited.iloc[i]["Unit"]),
                                   float(edited.iloc[i]["Monthly Rent"] or 0))
                st.success("Units saved.")
                st.rerun()

    inactive = [u for u in db.list_units(prop["id"], include_inactive=True) if not u["active"]]
    if inactive:
        st.caption("Retired units (history kept): " + ", ".join(u["name"] for u in inactive))


# ----------------------------------------------------------------- Settings

def page_settings():
    st.subheader("Settings")
    st.write("Database file:")
    st.code(db.DB_PATH)
    all_tx = db.get_entries(prop["id"])
    st.write("%d transactions recorded for **%s**." % (len(all_tx), prop["name"]))
    if not all_tx.empty:
        st.download_button("Export all transactions (CSV)",
                           all_tx.to_csv(index=False).encode("utf-8"),
                           "%s-transactions.csv" % prop["name"].replace(" ", "_"), "text/csv")
    st.divider()
    st.markdown("**Danger zone**")
    confirm = st.checkbox("I understand this deletes %s and all of its history."
                          % prop["name"])
    if st.button("Delete this property", disabled=not confirm):
        db.delete_property(prop["id"])
        del st.session_state["current_property"]
        st.rerun()


PAGES = {
    "Dashboard": page_dashboard,
    "Monthly Entry": page_monthly_entry,
    "Maintenance": page_maintenance,
    "Transactions": page_transactions,
    "Monthly Report": page_monthly_report,
    "Annual Report": page_annual_report,
    "Properties": page_properties,
    "Settings": page_settings,
}

PAGES[page]()
