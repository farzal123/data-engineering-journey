import json
import os

from item_report import OUTPUT_DIR, find_top_item, read_sales, totals_by


def rounded_totals(totals):
    amounts = {}
    for name in sorted(totals):
        amounts[name] = round(totals[name], 2)
    return amounts


def main():
    records, cancelled = read_sales()
    by_item, order_counts = totals_by(records, "item_name")
    by_date, _ = totals_by(records, "order_date")

    report = {
        "company": "ThelaGari",
        "week": "2026-10-12 → 2026-10-18",
        "counted": len(records),
        "cancelled": cancelled,
        "grand_total": round(sum(by_item.values(), 0.0), 2),
        "top_item": find_top_item(by_item, order_counts),
        "by_item": rounded_totals(by_item),
        "by_date": rounded_totals(by_date),
    }

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    path = os.path.join(OUTPUT_DIR, "report_week2.json")
    with open(path, "w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)
    print("Wrote output/report_week2.json")

    with open(path, encoding="utf-8") as file:
        saved_report = json.load(file)
    print("Grand total type:", type(saved_report["grand_total"]))
    if saved_report["top_item"]:
        print("Top item:", saved_report["top_item"]["item_name"])


if __name__ == "__main__":
    main()
