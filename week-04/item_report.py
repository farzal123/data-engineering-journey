import os

import sales_tools


# Find the data relative to this script.
WEEK_DIR = os.path.dirname(__file__)
RAW_FILE = os.path.join(WEEK_DIR, "data", "raw_sales_week2.txt")
OUTPUT_DIR = os.path.join(WEEK_DIR, "output")


def parse_record(raw):
    parts = raw.split(";")
    return {
        "order_id": sales_tools.clean_id(parts[0]),
        "order_date": parts[1].strip(),
        "customer_name": sales_tools.clean_name(parts[2]),
        "item_name": parts[3].strip(),
        "quantity": int(parts[4].strip()),
        "amount": sales_tools.clean_amount(parts[5]),
        "payment": parts[6].strip().lower(),
        "status": parts[7].strip().lower(),
    }


def read_sales():
    records = []
    cancelled = 0
    with open(RAW_FILE, encoding="utf-8") as source:
        for line in source:
            if not line.strip():
                continue
            record = parse_record(line)
            if sales_tools.is_cancelled(record["status"]):
                cancelled += 1
            else:
                records.append(record)
    return records, cancelled


def totals_by(records, key):
    totals = {}
    counts = {}
    for rec in records:
        name = rec[key]
        totals[name] = totals.get(name, 0.0) + rec["amount"]
        counts[name] = counts.get(name, 0) + 1
    return totals, counts


def find_top_item(totals, counts):
    best = None
    for name in totals:
        if best is None or totals[name] > totals[best]:
            best = name
    if best is None:
        return None
    return {
        "item_name": best,
        "orders": counts[best],
        "total_amount": round(totals[best], 2),
    }


def main():
    records, cancelled = read_sales()
    counted = len(records)
    print(f"Total lines: {counted + cancelled}   Cancelled: {cancelled}   Counted: {counted}")

    totals, counts = totals_by(records, "item_name")
    print()
    print(f"{'Item':<22} {'Orders':>6} {'Sales':>12}")
    for name in sorted(totals):
        print(f"{name:<22} {counts[name]:>6} {sales_tools.taka(totals[name]):>12}")
    grand_total = sales_tools.taka(sum(totals.values()))
    print(f"{'Grand total':<22} {counted:>6} {grand_total:>12}")

    top = find_top_item(totals, counts)
    if top:
        amount = sales_tools.taka(top["total_amount"])
        print()
        print(f"Top item by sales: {top['item_name']} ({top['orders']} orders, {amount})")


if __name__ == "__main__":
    main()
