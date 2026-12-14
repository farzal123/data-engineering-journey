"""Level 1. Check the week 3 orders and report the sales."""

import csv
import logging
import math
import os
from datetime import date


WEEK_DIR = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(WEEK_DIR, "sales_week3_dirty.csv")
OUTPUT_DIR = os.path.join(WEEK_DIR, "output")
REJECTED_CSV = os.path.join(OUTPUT_DIR, "rejected.csv")
COLUMNS = [
    "order_id", "order_date", "customer_name", "item_name",
    "quantity", "amount", "payment", "status",
]
REJECT_COLUMNS = ["line_no", "error_type", "reason"]
PAYMENTS = {"bkash", "nagad", "rocket", "card", "cash on delivery"}
FAILURE_LIMIT = 5
log = logging.getLogger("thelagari.week05")


class BadRecordError(Exception):
    """An order failed a row check."""


class MissingFieldError(BadRecordError):
    """The row has the wrong length or a required field is empty."""


class BadValueError(BadRecordError):
    """A field contains an invalid value."""


class DuplicateOrderError(BadRecordError):
    """An earlier accepted row already used this order ID."""


def setup_logging():
    """Save all messages to the log and show warnings and errors on screen."""
    if log.handlers:
        return
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    log.setLevel(logging.DEBUG)
    log.propagate = False

    file_handler = logging.FileHandler(os.path.join(OUTPUT_DIR, "pipeline.log"), encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter("%(asctime)s  %(levelname)s  %(message)s"))
    log.addHandler(file_handler)

    screen_handler = logging.StreamHandler()
    screen_handler.setLevel(logging.WARNING)
    screen_handler.setFormatter(logging.Formatter("   %(levelname)s  %(message)s"))
    log.addHandler(screen_handler)


def read_rows(path):
    """Return each data row with its starting line number in the CSV."""
    rows = []
    with open(path, encoding="utf-8", newline="") as source:
        reader = csv.reader(source)
        next(reader, None)  # Skip the header.
        line_no = reader.line_num + 1
        for row in reader:
            rows.append((line_no, row))
            line_no = reader.line_num + 1
    return rows


def parse_row(row, seen_ids):
    """Return one clean order, or raise the first error found in the row."""
    if len(row) != len(COLUMNS):
        raise MissingFieldError(f"expected {len(COLUMNS)} columns, got {len(row)}")

    record = {}
    for name, value in zip(COLUMNS, row):
        record[name] = value.strip()

    order_id = record["order_id"]
    if not order_id:
        raise MissingFieldError("order_id is empty")
    if not record["customer_name"]:
        raise MissingFieldError("customer_name is empty")
    if order_id in seen_ids:
        raise DuplicateOrderError(f"order_id {order_id} appears twice")

    date_text = record["order_date"]
    try:
        order_date = date.fromisoformat(date_text)
    except ValueError:
        raise BadValueError(f"bad date: {date_text!r}")
    if order_date.isoformat() != date_text:  # Require the YYYY-MM-DD spelling.
        raise BadValueError(f"bad date: {date_text!r}")

    quantity_text = record["quantity"]
    try:
        record["quantity"] = int(quantity_text)
    except ValueError:
        raise BadValueError(f"quantity is not a whole number: {quantity_text!r}")
    if record["quantity"] <= 0:
        raise BadValueError(f"quantity is zero or negative: {record['quantity']}")

    amount_text = record["amount"]
    try:
        record["amount"] = float(amount_text)
    except ValueError:
        raise BadValueError(f"amount is not a number: {amount_text!r}")
    if not math.isfinite(record["amount"]):
        raise BadValueError(f"amount is not a finite number: {amount_text!r}")

    record["payment"] = record["payment"].lower()
    if record["payment"] not in PAYMENTS:
        raise BadValueError(f"unknown payment method: {record['payment']!r}")
    record["status"] = record["status"].lower()
    return record


def check_rows(rows, seen_ids, rejected):
    """Keep good orders and record the line number and reason for each rejection."""
    good = []
    for line_no, row in rows:
        try:
            order = parse_row(row, seen_ids)
        except BadRecordError as error:
            error_type = type(error).__name__
            rejected.append({"line_no": line_no, "error_type": error_type, "reason": str(error)})
            log.error("Line %d rejected - %s: %s", line_no, error_type, error)
        else:
            seen_ids.add(order["order_id"])
            good.append(order)
            log.debug("Line %d accepted - %s", line_no, order["order_id"])
    return good


def write_csv(path, columns, rows):
    """Write a header and one row per dictionary."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def print_summary(title, total_rows, good, rejected):
    """Show which rows failed and how much each payment method contributed."""
    totals = {}
    cancelled = 0
    for order in good:
        if order["status"] == "cancelled":
            cancelled += 1
        else:
            payment = order["payment"]
            totals[payment] = totals.get(payment, 0.0) + order["amount"]

    grand_total = sum(totals.values())
    print("=" * 60)
    print(f"  {title}")
    print("=" * 60)
    print(f"  Total rows     : {total_rows}")
    print(f"  Good rows      : {len(good)}  (of which cancelled: {cancelled})")
    print(f"  Rejected rows  : {len(rejected)}")
    print(f"  Sales amount   : Tk {grand_total:.2f}   (cancelled not counted)")
    print()
    print("  Rejected")
    for row in rejected:
        print(f"    line {row['line_no']:3}  {row['error_type']:<20} {row['reason']}")
    print()
    print("  Sales by payment")
    for payment in sorted(totals):
        print(f"    {payment:<18} Tk {totals[payment]:.2f}")

    rate = 0.0
    if total_rows:
        rate = 100 * len(rejected) / total_rows
    message = "within limit"
    if rate > FAILURE_LIMIT:
        message = "ABOVE LIMIT - check before publishing"
    print()
    print(f"  Failure rate   : {rate:.1f}%  (limit {FAILURE_LIMIT}%) -> {message}")
    print("=" * 60)
    log.info("%d good, %d rejected, sales Tk %.2f, failure rate %.1f%% - %s",
             len(good), len(rejected), grand_total, rate, message)
    return grand_total


def level_1():
    """Run the report directly on the week 3 file."""
    setup_logging()
    log.info("Level 1 - checking week 3 orders")
    rows = read_rows(SOURCE)
    rejected = []
    good = check_rows(rows, set(), rejected)
    write_csv(REJECTED_CSV, REJECT_COLUMNS, rejected)
    return print_summary("Level 1 - ThelaGari week 3", len(rows), good, rejected)


if __name__ == "__main__":
    level_1()
