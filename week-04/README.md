# Week 04 sales assignment

## Levels completed

1. `item_report.py` counts orders and adds up sales for each item. It skips cancelled orders and includes returned orders.
2. `to_csv.py` writes the cleaned orders and the item summary to CSV. It reads the cleaned file back and checks the order count and total.
3. `to_json.py` writes a weekly report with sales by item and date. It reads the report back and prints the type of the grand total and the name of the top item.

## Run the programs

Extract the ZIP, open a terminal in the folder that contains `week-04`, and run these commands with Python 3.

```bash
cd week-04
python3 item_report.py
python3 to_csv.py
python3 to_json.py
```

The input is `data/raw_sales_week2.txt`. The two CSV files and the JSON report are in `output/`. Running the scripts again recreates those files.

## One tricky row

Order `ORD100058` contains the amount `৳ 1,860.75`. Splitting the row at semicolons keeps that amount together. The course's `clean_amount()` function then removes the currency sign and comma. The quantity is three bags of rice, but the row adds one order and 1,860.75 taka to the rice total.

## CSV and JSON in two lines

CSV gives the amount back as text, so the program uses `float(row["amount"])` before adding it.  
JSON stores the grand total as a number, so `json.load()` reads `8785.0` back as a Python `float`.
