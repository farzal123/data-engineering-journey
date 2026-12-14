import csv
import os

import sales_tools
from item_report import OUTPUT_DIR, read_sales, totals_by


def main():
    records, _ = read_sales()
    totals, counts = totals_by(records, "item_name")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    clean_path = os.path.join(OUTPUT_DIR, "sales_week2_clean.csv")
    summary_path = os.path.join(OUTPUT_DIR, "item_summary.csv")

    columns = [
        "order_id", "order_date", "customer_name", "item_name",
        "quantity", "amount", "payment", "status",
    ]
    with open(clean_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(records)
    print(f"Wrote output/sales_week2_clean.csv ({len(records)} rows plus header)")

    with open(summary_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["item_name", "orders", "total_amount"])
        writer.writeheader()
        for name in sorted(totals):
            writer.writerow({
                "item_name": name,
                "orders": counts[name],
                "total_amount": f"{totals[name]:.2f}",
            })
    print(f"Wrote output/item_summary.csv ({len(totals)} rows plus header)")

    rows_read = 0
    total_from_csv = 0.0
    with open(clean_path, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            rows_read += 1
            total_from_csv += float(row["amount"])

    print(f"Read back {rows_read} orders. Grand total: {sales_tools.taka(total_from_csv)}")
    expected_total = sum(totals.values())
    if rows_read == len(records) and round(total_from_csv, 2) == round(expected_total, 2):
        print("The order count and total match the item report.")
    else:
        print("The order count or total differs from the item report.")


if __name__ == "__main__":
    main()
