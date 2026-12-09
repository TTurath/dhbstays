---
name: inventory
description: Sets up or updates a stock/warehouse register in Google Sheets or Excel — items with codes and minimum levels, stock-in/out movements, on-hand stock, reorder list, asset register and monthly count with variance. Use for "inventory", "stock count", "what do we need to buy", "جرد", "مخزن".
argument-hint: "[setup | in/out details | count | reorder] [store or unit]"
---
# Inventory

Request: $ARGUMENTS

Hand this to `inventory-keeper`:

1. **setup** — create the workbook (Items, Movements, Stock, Assets, Counts, Dashboard) with formulas,
   data validation and item codes; in Google Sheets if the owner uses Drive, otherwise `.xlsx` under
   `output/inventory/`.
2. **in/out** — turn the details, receipt photos or housekeeping notes into Movements rows; show the
   new on-hand for each item touched.
3. **count** — make a count sheet per location; after the owner fills it, report variance and likely
   causes.
4. **reorder** — list items below minimum grouped by supplier with quantities and estimated EGP cost
   as a draft purchase list. Never order or contact suppliers.
5. Reply with what changed and the top items needing action.
