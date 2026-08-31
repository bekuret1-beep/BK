# Build a VERY SIMPLE Property Income & Expense Tracker

Build a small local Python + Streamlit web app for tracking the finances of rental properties.

The goal is simplicity.

This is NOT property-management software.

Do not add tenant management, lease management, complicated workflows, authentication, APIs, cloud databases, or unnecessary architecture.

The owner wants to quickly enter monthly rental income and expenses, occasionally enter maintenance expenses, and see monthly and annual financial reports.

---

## Technology

Use:

* Python
* Streamlit
* SQLite
* Pandas if useful

Do NOT use Node.js.

The app must run with:

```bash
streamlit run app.py
```

Use a single local SQLite database.

---

# 1. PROPERTY

The application supports multiple properties.

Each property has only:

* Property address/name
* Number of units

Example:

```text
123 Main Street
5 Units
```

The number of units can be any number.

Do NOT assume it will always be 1 or 3.

When a property is created, automatically create the specified number of units:

```text
Unit 1
Unit 2
Unit 3
...
```

Allow the user to rename units if desired.

At the top of the application show:

```text
123 Main Street
5 Units
```

and allow the user to select another property.

---

# 2. UNITS

Each unit only needs:

* Unit name/number
* Monthly expected rent

Example:

```text
Unit 1     $2,000
Unit 2     $1,800
Unit 3     $2,100
```

No tenant management.

No lease management.

No tenant history.

Keep it simple.

---

# 3. MONTHLY RENT

Every unit is rented separately.

For each month, the user enters the **actual rent collected** for each unit.

The application already knows the expected rent from the unit settings.

Example:

```text
AUGUST 2026

Unit       Expected       Collected       Balance

Unit 1       2,000          2,000            0
Unit 2       1,800          1,500          300
Unit 3       2,100          2,100            0
```

Calculate:

```text
Balance = Expected Rent - Actual Rent Collected
```

Also calculate:

```text
Collection % = Actual Collected / Expected Rent
```

Do not create complicated rent-management functionality.

The user simply wants to record what was actually collected each month.

---

# 4. OTHER MONTHLY INCOME

In addition to rental income, provide:

### Garage Rented

Amount.

Can optionally be associated with a unit.

### Late Payment

Amount.

Can optionally be associated with a unit.

### Other Income

* Amount
* Description

These are entered monthly.

---

# 5. MONTHLY EXPENSES

The following expenses are entered once per month:

### Mortgage

Amount.

### Home Insurance

Amount.

### Property Tax

Amount.

### Electric

Amount.

### Water

Amount.

### Other Expense

* Amount
* Description

Each expense should allow the user to select:

```text
Property
OR
Unit
```

This is important because some expenses belong to a specific unit while others belong to the entire property.

For example:

```text
Electric
Unit 2
$125
```

or:

```text
Property Tax
Property
$3,500
```

Do NOT automatically divide property expenses among units.

---

# 6. MAINTENANCE

Maintenance is low volume.

Therefore keep this extremely simple.

Provide a small maintenance entry form:

```text
Date
Property / Unit
Description
Amount
```

Example:

```text
15 Aug 2026
Unit 2
Fix leaking tap
$75
```

or:

```text
20 Aug 2026
Property
Roof repair
$500
```

Allow edit and delete.

That's all.

Do NOT build a separate maintenance management system.

---

# 7. SIMPLE DATABASE

Use SQLite.

Keep the schema as small as possible.

Suggested tables:

### properties

```text
id
name
unit_count
```

### units

```text
id
property_id
name
monthly_rent
```

### monthly_entries

Store monthly income and expense information.

For example:

```text
id
property_id
unit_id
year
month
type
category
amount
description
date
```

Where:

```text
type = income / expense
```

Categories include:

```text
rental
garage
late_payment
other_income

mortgage
insurance
property_tax
electric
water
other_expense
maintenance
```

Use `unit_id = NULL` for property-level entries.

Do not create unnecessary tables unless genuinely required.

---

# 8. MONTHLY ENTRY SCREEN

This should be the main screen.

User selects:

```text
Property
Month
Year
```

Then show:

## RENT

A simple table:

```text
Unit       Expected Rent       Actual Collected

Unit 1       $2,000               [     ]
Unit 2       $1,800               [     ]
Unit 3       $2,100               [     ]

TOTAL        $5,900               $____
```

Then:

## OTHER INCOME

```text
Garage Rented     $____
Late Payment      $____
Other Income      $____
Description       [________]
```

Then:

## EXPENSES

```text
Mortgage          $____
Insurance         $____
Property Tax      $____
Electric           $____
Water              $____
Other Expense      $____
Description        [________]
```

Then provide:

```text
SAVE MONTH
```

The interface should be fast.

The owner should be able to enter an entire month's finances in a minute or two.

---

# 9. MAINTENANCE ENTRY

Maintenance should be separate because it happens occasionally.

Simple screen:

```text
MAINTENANCE

Date:       [15-Aug-2026]

Applies to:
[ Unit 2 ▼ ]

Description:
[ Fix leaking tap ]

Amount:
[ $75 ]

[ SAVE ]
```

Below it show recent maintenance entries.

Allow Edit/Delete.

---

# 10. DASHBOARD

Keep the dashboard very simple.

Show the selected property's current month:

```text
123 Main Street
August 2026
```

Then:

```text
Expected Rent       $5,900
Rent Collected      $5,600
Outstanding Rent      $300

Total Income        $5,750

Total Expenses      $3,200

NET CASH FLOW       $2,550
```

Do not add unnecessary charts.

A small monthly income/expense chart is optional.

---

# 11. MONTHLY REPORT

Allow selecting:

```text
Property
Month
Year
```

Show:

## Income

```text
Rental Income
Garage Rented
Late Payment
Other Income

TOTAL INCOME
```

## Expenses

```text
Mortgage
Insurance
Property Tax
Electric
Water
Other Expense
Maintenance

TOTAL EXPENSES
```

Then:

```text
NET CASH FLOW
```

Also show:

```text
Expected Rent
Actual Rent Collected
Outstanding Rent
Collection %
```

---

# 12. UNIT REPORT

For properties with multiple units, show a simple unit breakdown.

Example:

```text
AUGUST 2026

Unit 1
Expected Rent       $2,000
Collected           $2,000
Other Income           $0
Expenses              $100
Net                  $1,900

Unit 2
Expected Rent       $1,800
Collected           $1,500
Other Income          $100
Expenses              $250
Net                  $1,350

Unit 3
...
```

Do not allocate property-level expenses to units.

Show property-level expenses separately.

---

# 13. ANNUAL REPORT

Allow:

```text
Property
Year
```

Show:

```text
Month        Income       Expenses       Net

January       $...          $...          $...
February      $...          $...          $...
March         $...          $...          $...
...
December      $...          $...          $...

-------------------------------------------
ANNUAL TOTAL  $...          $...          $...
```

Then show annual totals by category.

Also show:

```text
Annual Expected Rent
Annual Actual Rent
Annual Outstanding
Collection %
```

And, for multi-unit properties:

```text
Unit 1
Expected
Collected
Expenses
Net

Unit 2
...

PROPERTY TOTAL
```

---

# 14. EDIT / DELETE

Every saved financial entry must be editable and deletable.

If the user changes an amount, all reports must automatically reflect the change.

If the user deletes an entry, all reports must automatically reflect the deletion.

Do not store calculated totals.

Calculate reports from the database.

---

# 15. SIMPLE NAVIGATION

Use a simple sidebar:

```text
Dashboard
Monthly Entry
Maintenance
Transactions
Monthly Report
Annual Report
Properties
Settings
```

Do not create unnecessary pages.

---

# 16. TRANSACTIONS

Provide a simple transaction history.

Show:

```text
Date
Unit
Type
Category
Description
Amount
```

Allow filtering by:

* Property
* Month
* Year
* Unit
* Income/Expense

Allow edit/delete.

---

# 17. PROPERTY MANAGEMENT

Provide a simple property screen.

The user can:

* Add property
* Edit property name/address
* Change number of units
* Edit unit names
* Edit monthly rent

If the number of units changes, do not destroy historical financial records.

If necessary, retain old units rather than deleting their historical data.

But do not build elaborate unit lifecycle management.

---

# 18. CSV EXPORT

Provide a simple CSV export of transactions.

No need for complicated export functionality.

---

# 19. DESIGN PRINCIPLE

The application should feel closer to a **simple Excel sheet with a good UI** than to enterprise property-management software.

The user should be able to:

1. Select property.
2. Select month.
3. Enter rent collected for each unit.
4. Enter monthly income.
5. Enter monthly expenses.
6. Occasionally enter maintenance.
7. See the monthly result.
8. See the annual result.

That's the core product.

Everything else is secondary.

---

# 20. DO NOT OVER-ENGINEER

Do NOT add:

* Authentication
* User accounts
* Cloud database
* APIs
* Tenant management
* Lease management
* Notifications
* Automated rent collection
* Complex maintenance workflows
* Accounting integrations
* Complex permissions
* Microservices
* React
* Node.js
* Docker unless genuinely necessary
* Complex charts
* Unnecessary abstractions

Prefer straightforward Python code that is easy to understand and modify.

---

# 21. TEST

Before declaring it complete:

1. Create a property with 3 units.
2. Set different monthly rents.
3. Enter actual rent collected for each unit.
4. Enter garage income.
5. Enter late payment.
6. Enter other income.
7. Enter mortgage, insurance, property tax, electric and water.
8. Add one maintenance item for a unit.
9. Add one maintenance item for the property.
10. Verify the monthly report.
11. Verify unit totals.
12. Verify annual report.
13. Edit a transaction.
14. Verify reports update.
15. Delete a transaction.
16. Verify reports update.
17. Create a property with 1 unit.
18. Create a property with 20 units.
19. Verify the same application handles all of them.

Fix all errors before finishing.

---

# 22. DELIVERABLE

Generate the complete working application.

Include:

```text
app.py
database.py
requirements.txt
README.md
data/
```

Keep the number of files small.

The final application must run with:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Do not give me pseudocode.

Build and test the actual application.
