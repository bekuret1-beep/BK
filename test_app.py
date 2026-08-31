"""End-to-end check of the numbers. Run with: python test_app.py"""

import os
import tempfile

import database as db

db.set_db_path(os.path.join(tempfile.mkdtemp(), "test.db"))
db.init_db()

checks = []


def check(label, got, want):
    ok = abs(got - want) < 0.005 if isinstance(want, float) else got == want
    checks.append(ok)
    print("%s %-42s got %-12s want %s" % ("PASS" if ok else "FAIL", label, got, want))


# 1-2. Property with 3 units and different rents.
pid = db.add_property("123 Main Street", 3)
units = db.list_units(pid)
check("3 units created", len(units), 3)
check("auto-named", [u["name"] for u in units], ["Unit 1", "Unit 2", "Unit 3"])
for u, rent in zip(units, [2000, 1800, 2100]):
    db.update_unit(u["id"], u["name"], rent)
units = db.list_units(pid)
Y, M = 2026, 8

# 3. Rent collected.
for u, got in zip(units, [2000, 1500, 2100]):
    db.add_entry(pid, u["id"], Y, M, "income", "rental", got)

# 4-6. Other income.
db.add_entry(pid, None, Y, M, "income", "garage", 150)
db.add_entry(pid, units[1]["id"], Y, M, "income", "late_payment", 50)
db.add_entry(pid, None, Y, M, "income", "other_income", 100, "Vending machine")

# 7. Monthly expenses.
db.add_entry(pid, None, Y, M, "expense", "mortgage", 2000)
db.add_entry(pid, None, Y, M, "expense", "insurance", 150)
db.add_entry(pid, None, Y, M, "expense", "property_tax", 350)
db.add_entry(pid, units[1]["id"], Y, M, "expense", "electric", 125)
db.add_entry(pid, None, Y, M, "expense", "water", 90)

# 8-9. Maintenance for a unit and for the property.
tap = db.add_entry(pid, units[1]["id"], Y, M, "expense", "maintenance", 75,
                   "Fix leaking tap", "2026-08-15")
db.add_entry(pid, None, Y, M, "expense", "maintenance", 500, "Roof repair", "2026-08-20")

# 10. Monthly report.
s = db.month_summary(pid, Y, M)
check("expected rent", s["expected_rent"], 5900.0)
check("rent collected", s["collected_rent"], 5600.0)
check("outstanding rent", s["outstanding_rent"], 300.0)
check("collection %", round(s["collection_pct"], 2), round(5600 / 5900 * 100, 2))
check("total income", s["total_income"], 5900.0)          # 5600 + 150 + 50 + 100
check("total expenses", s["total_expenses"], 3290.0)      # 2615 + 675 maintenance
check("net cash flow", s["net"], 2610.0)
check("maintenance total", s["expenses"]["maintenance"], 575.0)

# 11. Unit totals.
udf, prop_level = db.unit_summary(pid, Y, M)
u2 = udf[udf["Unit"] == "Unit 2"].iloc[0]
check("unit 2 collected", u2["Collected"], 1500.0)
check("unit 2 other income", u2["Other Income"], 50.0)
check("unit 2 expenses", u2["Expenses"], 200.0)           # electric 125 + tap 75
check("unit 2 net", u2["Net"], 1350.0)
check("unit 1 net", udf[udf["Unit"] == "Unit 1"].iloc[0]["Net"], 2000.0)
check("property-level expenses kept apart", prop_level["Expenses"], 3090.0)
check("unit expenses not inflated", udf["Expenses"].sum(), 200.0)

# 12. Annual report.
y = db.year_summary(pid, Y)
check("annual income", y["total_income"], 5900.0)
check("annual expenses", y["total_expenses"], 3290.0)
check("annual net", y["net"], 2610.0)
check("annual expected rent (12m)", y["expected_rent"], 5900.0 * 12)
check("august row net", float(y["months"].iloc[7]["Net"]), 2610.0)
check("july row is empty", float(y["months"].iloc[6]["Net"]), 0.0)
yu = db.year_unit_summary(pid, Y)
check("annual unit 2 net", float(yu[yu["Unit"] == "Unit 2"].iloc[0]["Net"]), 1350.0)

# 13-14. Edit a transaction -> reports follow.
db.update_entry(tap, units[1]["id"], Y, M, "maintenance", 175, "Fix leaking tap",
                "2026-08-15")
s = db.month_summary(pid, Y, M)
check("after edit: expenses", s["total_expenses"], 3390.0)
check("after edit: net", s["net"], 2510.0)
check("after edit: annual net", db.year_summary(pid, Y)["net"], 2510.0)

# 15-16. Delete a transaction -> reports follow.
db.delete_entry(tap)
s = db.month_summary(pid, Y, M)
check("after delete: expenses", s["total_expenses"], 3215.0)
check("after delete: net", s["net"], 2685.0)
udf, _ = db.unit_summary(pid, Y, M)
check("after delete: unit 2 expenses", udf[udf["Unit"] == "Unit 2"].iloc[0]["Expenses"], 125.0)

# --- Many lines per category: a garage for two units, electric per unit. ------
rent = {u["id"]: r for u, r in zip(units, [2000, 1500, 2100])}
lines = [
    ("garage", units[0]["id"], 100, "Garage A"),
    ("garage", units[2]["id"], 120, "Garage C"),      # second garage, same month
    ("late_payment", units[1]["id"], 50, ""),
    ("electric", units[0]["id"], 60, ""),
    ("electric", units[1]["id"], 70, ""),
    ("electric", units[2]["id"], 80, ""),             # electric per unit
    ("electric", None, 40, "Common areas"),           # plus a property-level one
    ("mortgage", None, 2000, ""),
    ("other_expense", None, 0, "ignored, zero"),
]
db.replace_month(pid, Y, M, rent, lines)
s = db.month_summary(pid, Y, M)
check("both garages counted", s["income"]["garage"], 220.0)
check("electric summed across units", s["expenses"]["electric"], 250.0)
check("zero lines not stored", len(db.get_entries(pid, Y, M, "any", None, "other_expense")), 0)
check("rent still right", s["collected_rent"], 5600.0)
check("maintenance survived the rewrite", s["expenses"]["maintenance"], 500.0)
udf, prop_level = db.unit_summary(pid, Y, M)
check("unit 1 electric", udf[udf["Unit"] == "Unit 1"].iloc[0]["Expenses"], 60.0)
check("unit 3 garage income", udf[udf["Unit"] == "Unit 3"].iloc[0]["Other Income"], 120.0)
check("property expenses stay at property", prop_level["Expenses"], 2540.0)
#      mortgage 2000 + common-area electric 40 + roof-repair maintenance 500

# Re-saving the same screen must not duplicate anything.
db.replace_month(pid, Y, M, rent, lines)
check("no duplicates on re-save", db.month_summary(pid, Y, M)["income"]["garage"], 220.0)
check("entry count stable", len(db.get_entries(pid, Y, M)), 12)   # 3 rent + 8 lines + 1 maint

# Deleting a row on screen removes it from the month.
db.replace_month(pid, Y, M, rent, [l for l in lines if l[0] != "garage"])
check("removed rows are deleted", db.month_summary(pid, Y, M)["income"]["garage"], 0.0)

# 17-19. One unit, twenty units, same app.
single = db.add_property("7 Oak Cottage", 1)
check("1-unit property", len(db.list_units(single)), 1)
db.update_unit(db.list_units(single)[0]["id"], "Whole House", 1400)
db.add_entry(single, db.list_units(single)[0]["id"], Y, M, "income", "rental", 1400)
s1 = db.month_summary(single, Y, M)
check("1-unit collection %", s1["collection_pct"], 100.0)
check("1-unit net", s1["net"], 1400.0)

big = db.add_property("Riverside Block", 20)
big_units = db.list_units(big)
check("20-unit property", len(big_units), 20)
for u in big_units:
    db.update_unit(u["id"], u["name"], 1000)
for u in big_units[:15]:
    db.add_entry(big, u["id"], Y, M, "income", "rental", 1000)
sb = db.month_summary(big, Y, M)
check("20-unit expected", sb["expected_rent"], 20000.0)
check("20-unit outstanding", sb["outstanding_rent"], 5000.0)
check("20-unit collection %", sb["collection_pct"], 75.0)
check("20-unit rows", len(db.unit_summary(big, Y, M)[0]), 20)

# Properties stay independent.
check("main street untouched", db.month_summary(pid, Y, M)["collected_rent"], 5600.0)
check("property list", len(db.list_properties()), 3)

# Shrinking a property keeps history.
db.set_unit_count(pid, 2)
check("unit retired, not deleted", len(db.list_units(pid, include_inactive=True)), 3)
check("history intact", db.month_summary(pid, Y, M)["collected_rent"], 5600.0)
check("retired unit still expected for that month", db.month_summary(pid, Y, M)["expected_rent"], 5900.0)
db.set_unit_count(pid, 3)
check("grow back", len(db.list_units(pid)), 3)
check("new unit named uniquely", db.list_units(pid)[2]["name"], "Unit 4")

# --- Reports across every property -------------------------------------------
per_property = [db.month_summary(p["id"], Y, M) for p in db.list_properties()]
allm = db.month_summary(None, Y, M)
check("all-property income", allm["total_income"], sum(s["total_income"] for s in per_property))
check("all-property expenses", allm["total_expenses"], sum(s["total_expenses"] for s in per_property))
check("all-property net", allm["net"], sum(s["net"] for s in per_property))
check("all-property expected rent", allm["expected_rent"], sum(s["expected_rent"] for s in per_property))
check("all-property collected", allm["collected_rent"], sum(s["collected_rent"] for s in per_property))
check("all-property collection %", round(allm["collection_pct"], 4),
      round(allm["collected_rent"] / allm["expected_rent"] * 100, 4))

per_year = [db.year_summary(p["id"], Y) for p in db.list_properties()]
ally = db.year_summary(None, Y)
check("all-property annual income", ally["total_income"], sum(y["total_income"] for y in per_year))
check("all-property annual net", ally["net"], sum(y["net"] for y in per_year))
check("all-property annual expected", ally["expected_rent"], sum(y["expected_rent"] for y in per_year))
check("all-property august row", float(ally["months"].iloc[7]["Net"]), allm["net"])
check("all-property category totals", float(ally["by_category"]["Amount"].sum()),
      ally["total_income"] + ally["total_expenses"])

mb = db.property_month_breakdown(Y, M)
check("month breakdown rows", len(mb), len(db.list_properties()))
check("month breakdown net sums", float(mb["Net"].sum()), allm["net"])
check("month breakdown names", list(mb["Property"]), [p["name"] for p in db.list_properties()])
yb = db.property_year_breakdown(Y)
check("year breakdown rows", len(yb), len(db.list_properties()))
check("year breakdown net sums", float(yb["Net"].sum()), ally["net"])
check("year breakdown expected sums", float(yb["Expected Rent"].sum()), ally["expected_rent"])

# A property with no activity still appears, at zero.
quiet = db.add_property("Empty Lot", 1)
check("quiet property listed", len(db.property_month_breakdown(Y, M)), 4)
check("quiet property is zero",
      float(db.property_month_breakdown(Y, M).iloc[3]["Net"]), 0.0)
db.delete_property(quiet)

print("\n%d/%d checks passed" % (sum(checks), len(checks)))
raise SystemExit(0 if all(checks) else 1)
