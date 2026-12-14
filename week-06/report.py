"""Rank ThelaGari sales by item, customer or payment method."""

import argparse
import csv
import io
import json
import logging
import math
import os
import sys
from datetime import date
from pathlib import Path

import yaml
from dotenv import load_dotenv


HERE = Path(__file__).resolve().parent
DEFAULTS = {
    "source": "module-06/data/sales_week3.csv", "top": 5,
    "by": "revenue", "group": "item",
}
COLUMNS = ["order_id", "order_date", "customer_name", "item_name",
           "quantity", "amount", "payment", "status"]
GROUP_COLUMN = {"item": "item_name", "customer": "customer_name", "payment": "payment"}
METRIC_COLUMN = {"revenue": "amount", "quantity": "quantity"}
log = logging.getLogger("report")


class BadRecordError(ValueError):
    """A sales row failed validation."""


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", metavar="CSV",
                        help=f"sales file to read (default: {DEFAULTS['source']})")
    parser.add_argument("--top", type=int, metavar="N", help="show the first N groups (default: 5)")
    parser.add_argument("--by", choices=METRIC_COLUMN, help="value to rank by (default: revenue)")
    parser.add_argument("--group", choices=GROUP_COLUMN, help="group orders by this field (default: item)")
    parser.add_argument("--include-cancelled", action="store_true", help="also count cancelled orders")
    parser.add_argument("--config", type=Path, default=HERE / "config.yaml", metavar="YAML",
                        help="settings file (default: config.yaml beside this script)")
    parser.add_argument("--format", choices=["table", "json", "csv"], default="table",
                        help="report format (default: table)")
    parser.add_argument("--out", type=Path, metavar="FILE", help="write the ranking to this file")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                        default="WARNING", help="use DEBUG to see where each setting came from")
    parser.add_argument("--version", action="version", version="ThelaGari report 0.1.0")
    return parser


def mask(secret):
    if not secret:
        return "(not set)"
    if len(secret) <= 11:
        return "*" * len(secret)
    return secret[:7] + "..." + secret[-4:]


def load_yaml(path):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as file:
        config = yaml.safe_load(file)
    if config is None:
        return {}
    if not isinstance(config, dict):
        raise ValueError("the YAML file must contain named settings such as top: 5")
    return {name: config[name] for name in DEFAULTS if name in config}


def resolve_settings(args):
    """Apply defaults, YAML, environment and flags in that order."""
    load_dotenv(HERE / ".env", override=False)
    config = load_yaml(args.config)
    settings = DEFAULTS.copy()
    origin = {}
    for name in DEFAULTS:
        origin[name] = "default"
        if name in config:
            settings[name] = config[name]
            origin[name] = args.config.name
        env_name = "REPORT_" + name.upper()
        if env_name in os.environ:
            settings[name] = os.environ[env_name]
            origin[name] = "env (" + env_name + ")"
        flag = getattr(args, name)
        if flag is not None:
            settings[name] = flag
            origin[name] = "command line"

    try:
        settings["top"] = int(str(settings["top"]))
    except ValueError:
        raise ValueError("top must be a whole number of at least 1")
    if settings["top"] < 1:
        raise ValueError("top must be at least 1")
    if settings["by"] not in ("revenue", "quantity"):
        raise ValueError("by must be revenue or quantity")
    if settings["group"] not in ("item", "customer", "payment"):
        raise ValueError("group must be item, customer or payment")
    if not isinstance(settings["source"], str) or not settings["source"].strip():
        raise ValueError("source must be a CSV file path")
    return settings, origin


def parse_row(row):
    if len(row) != len(COLUMNS):
        raise BadRecordError(f"expected {len(COLUMNS)} fields, got {len(row)}")
    order = {}
    for name, value in zip(COLUMNS, row):
        order[name] = value.strip()
    if not order["order_id"]:
        raise BadRecordError("order_id is empty")

    date_text = order["order_date"]
    try:
        order_date = date.fromisoformat(date_text)
    except ValueError:
        raise BadRecordError(f"bad date: {date_text!r}")
    if order_date.isoformat() != date_text:
        raise BadRecordError(f"bad date: {date_text!r}")

    try:
        order["quantity"] = int(order["quantity"])
    except ValueError:
        raise BadRecordError(f"quantity is not a number: {order['quantity']!r}")
    if order["quantity"] <= 0:
        raise BadRecordError(f"quantity is zero or negative: {order['quantity']}")

    amount = order["amount"]
    try:
        order["amount"] = float(amount)
    except ValueError:
        raise BadRecordError(f"amount is not a number: {amount!r}")
    if not math.isfinite(order["amount"]):
        raise BadRecordError(f"amount must be finite: {amount!r}")
    return order


def read_rows(path, include_cancelled):
    """Keep usable orders and count broken and cancelled rows separately."""
    kept = []
    dropped = 0
    cancelled = 0
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)
        header = next(reader, None)
        if header is not None and header != COLUMNS:
            raise ValueError("expected CSV header: " + ",".join(COLUMNS))
        next_line = reader.line_num + 1
        for row in reader:
            line_no = next_line
            next_line = reader.line_num + 1
            try:
                order = parse_row(row)
            except BadRecordError as error:
                log.error("line %d dropped — %s", line_no, error)
                dropped += 1
                continue
            if order["status"].lower() == "cancelled":
                cancelled += 1
                if not include_cancelled:
                    continue
            kept.append(order)
    return kept, dropped, cancelled


def rank(records, group, by, top):
    totals = {}
    for order in records:
        name = order[GROUP_COLUMN[group]]
        value = order[METRIC_COLUMN[by]]
        totals[name] = totals.get(name, 0) + value

    pairs = []
    for name, total in totals.items():
        pairs.append((name, round(total, 2)))
    # For equal totals, put the names in alphabetical order.
    pairs.sort(key=lambda pair: (-pair[1], pair[0]))
    return pairs[:top]


def as_table(pairs, group, by):
    lines = [f"{'rank':>4}  {group:<22}{by:>9}"]
    for position, (name, value) in enumerate(pairs, start=1):
        cell = f"{value:.2f}" if by == "revenue" else str(value)
        lines.append(f"{position:>4}  {name:<22}{cell:>9}")
    return "\n".join(lines)


def as_json(pairs, group, by):
    rows = []
    for position, (name, value) in enumerate(pairs, start=1):
        rows.append({"rank": position, group: name, by: value})
    return json.dumps(rows, ensure_ascii=False, indent=2)


def as_csv(pairs, group, by):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["rank", group, by])
    for position, (name, value) in enumerate(pairs, start=1):
        cell = f"{value:.2f}" if by == "revenue" else value
        writer.writerow([position, name, cell])
    return buffer.getvalue().rstrip("\n")


RENDER = {"table": as_table, "json": as_json, "csv": as_csv}


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(level=args.log_level, format="   %(levelname)-8s %(message)s")
    log.setLevel(args.log_level)
    try:
        settings, origin = resolve_settings(args)
        for name in settings:
            log.debug("%s = %r from %s", name, settings[name], origin[name])
        source = Path(settings["source"])
        if args.out and args.out.resolve() == source.resolve():
            raise ValueError("choose an output file different from the source CSV")
        print("API key:", mask(os.getenv("THELAGARI_API_KEY")), file=sys.stderr)
        records, dropped, cancelled = read_rows(source, args.include_cancelled)
        group = settings["group"]
        by = settings["by"]
        pairs = rank(records, group, by, settings["top"])
        text = RENDER[args.format](pairs, group, by)
        if args.out:
            with args.out.open("w", encoding="utf-8", newline="") as file:
                print(text, file=file)
        else:
            print(text, flush=True)
    except (OSError, ValueError, csv.Error, yaml.YAMLError) as error:
        parser.error(str(error))

    total = sum(order["amount"] for order in records)
    note = " (included)" if args.include_cancelled and cancelled else ""
    print(f"{len(records)} rows counted · {dropped} dropped · "
          f"{cancelled} cancelled{note} · total BDT {total:.2f}", file=sys.stderr)
    return 1 if dropped else 0


if __name__ == "__main__":
    raise SystemExit(main())
