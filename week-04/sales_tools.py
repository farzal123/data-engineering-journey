#!/usr/bin/env python3


def clean_id(text):
    return text.strip().upper()


def clean_name(text):
    return " ".join(text.strip().title().split())


def clean_amount(text):
    text = text.replace("৳", "").replace(",", "").strip()
    return float(text)


def taka(amount):
    return f"৳{amount:.2f}"


def is_cancelled(status):
    return status.strip().lower() == "cancelled"


if __name__ == "__main__":
    print("Testing sales_tools")
    print(clean_id("  ord100045 "))
    print(clean_name("  RAHIM  uddin "))
    print(clean_name("mim   begum"))
    print(clean_amount(" ৳ 1,240.50 "))
    print(taka(1240.5))
    print(is_cancelled(" CANCELLED "))
