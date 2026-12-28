"""Generate a realistic messy e-commerce orders CSV for the data-cleaning demo.

Pure Python 3 standard library only — no third-party dependencies required.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_CSV = DATA_DIR / "raw_orders_messy.csv"

PRODUCTS = [
    ("Pro Mechanical Keyboard", "Workspace", 129.0, 62.0),
    ("4K USB-C Monitor 27\"", "Electronics", 349.0, 210.0),
    ("Ergonomic Mesh Chair", "Ergonomics", 289.0, 152.0),
    ("Noise-Canceling Headset", "Electronics", 179.0, 88.0),
    ("Smart Standing Desk Mat", "Ergonomics", 64.0, 24.0),
    ("Aluminum Laptop Stand", "Workspace", 54.0, 19.0),
    ("10-in-1 Thunderbolt Hub", "Accessories", 89.0, 38.0),
    ("Wireless Vertical Mouse", "Accessories", 49.0, 18.0),
    ("Cloud Backup Suite (1Y)", "Software", 99.0, 14.0),
    ("Workflow Automation Pro", "Software", 149.0, 21.0),
    ("LED Monitor Light Bar", "Workspace", 59.0, 22.0),
    ("Webcam 1440p Autofocus", "Electronics", 112.0, 48.0),
]

CUSTOMERS = [
    ("Ava Patel", "ava.patel@northstar.io"),
    ("Liam Chen", "liam.chen@brightgrid.co"),
    ("Sofia Morales", "sofia.m@verdeops.com"),
    ("Noah Williams", "noah.w@cobaltlabs.io"),
    ("Maya Nair", "maya.nair@kinetix.in"),
    ("Ethan Brooks", "ethan.b@harborline.com"),
    ("Zara Ahmed", "zara.a@meridiantech.ae"),
    ("Lucas Meyer", "lucas.meyer@alpenflow.de"),
    ("Priya Sharma", "priya.s@orbitdata.in"),
    ("Oliver Grant", "oliver.g@peakstudio.co.uk"),
    ("Hannah Kim", "hannah.k@seoulstack.kr"),
    ("Daniel Ross", "daniel.r@bluecreek.us"),
    ("Elena Conti", "elena.c@studiolumen.it"),
    ("Arjun Mehta", "arjun.mehta@finpulse.in"),
    ("Chloe Martin", "chloe.m@riviera-ops.fr"),
]

REGIONS = ["North America", "Europe", "Asia-Pacific", "Middle East"]
REGION_WEIGHTS = [0.36, 0.27, 0.25, 0.12]
CHANNELS = ["Direct Web", "Marketplace", "Partner Referral", "Email Campaign"]


def format_messy_date(d: date, rng: random.Random) -> str:
    roll = rng.random()
    if roll < 0.40:
        return d.strftime("%Y-%m-%d")
    if roll < 0.62:
        return d.strftime("%d/%m/%Y")
    if roll < 0.82:
        return d.strftime("%m-%d-%Y")
    return d.strftime("%b %d, %Y")


def format_messy_money(amount: float, rng: random.Random) -> str:
    roll = rng.random()
    if roll < 0.35:
        return f"${amount:,.2f}"
    if roll < 0.55:
        return f"USD {amount:.2f}"
    if roll < 0.70:
        return f"  {amount:.2f}  "
    if roll < 0.84:
        return f"{amount:,.2f}"
    return f"€{amount:.2f}"


def mess_casing(text: str, rng: random.Random) -> str:
    roll = rng.random()
    if roll < 0.18:
        return f"  {text.lower()}  "
    if roll < 0.32:
        return text.upper()
    if roll < 0.44:
        return f" {text} "
    return text


def generate_dataset(seed: int = 202612) -> list[dict[str, str]]:
    rng = random.Random(seed)
    start = date(2026, 1, 2)
    rows: list[dict[str, str]] = []

    base_count = 132
    for i in range(1, base_count + 1):
        order_id = f"ORD-{1000 + i}"
        # Slightly higher volume in May & June for a realistic upward trend
        month_pool = [0, 0, 1, 1, 2, 2, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5]
        m_offset = rng.choice(month_pool)
        day_offset = rng.randint(0, 27)
        order_dt = date(2026, 1, 1) + timedelta(days=m_offset * 30 + day_offset)
        if order_dt > date(2026, 6, 30):
            order_dt = date(2026, 6, rng.randint(1, 28))
        if order_dt < start:
            order_dt = start

        name, email = rng.choice(CUSTOMERS)
        product, category, unit_price, unit_cost = rng.choice(PRODUCTS)
        # Small realistic discount variation
        price_factor = rng.choice([0.9, 0.95, 1.0, 1.0, 1.0, 1.05])
        actual_price = round(unit_price * price_factor, 2)
        qty = rng.choices([1, 2, 3, 4, 5], weights=[44, 28, 15, 8, 5])[0]
        region = rng.choices(REGIONS, weights=REGION_WEIGHTS)[0]
        channel = rng.choice(CHANNELS)

        rows.append(
            {
                "order_id": order_id,
                "order_date": format_messy_date(order_dt, rng),
                "customer_name": mess_casing(name, rng),
                "customer_email": email.upper() if rng.random() < 0.22 else email,
                "region": mess_casing(region, rng),
                "channel": channel,
                "product": product,
                "category": category.lower() if rng.random() < 0.16 else category,
                "quantity": str(qty),
                "unit_price": format_messy_money(actual_price, rng),
                "unit_cost": f"${unit_cost:.2f}" if rng.random() < 0.35 else f"{unit_cost:.2f}",
                "status": rng.choice(["Completed", "Completed", "Completed", "Shipped"]),
            }
        )

    # Inject missing region / email values on 8 valid rows so cleaning imputes/flags them
    missing_indices = rng.sample(range(len(rows)), 8)
    for idx in missing_indices[:5]:
        rows[idx]["region"] = rng.choice(["", "   ", "N/A"])
    for idx in missing_indices[5:]:
        rows[idx]["customer_email"] = ""

    # Inject 9 duplicate order_id rows (exact or slightly formatted differently)
    dup_samples = rng.sample(rows, 9)
    for dup in dup_samples:
        copy_row = dict(dup)
        copy_row["customer_name"] = f" {copy_row['customer_name'].strip().upper()} "
        rows.append(copy_row)

    # Inject 6 unrecoverable corrupt rows to demonstrate quarantine handling
    corrupt_rows = [
        {
            "order_id": "ORD-9901",
            "order_date": "2026-02-14",
            "customer_name": "Test Account",
            "customer_email": "test@invalid",
            "region": "North America",
            "channel": "Direct Web",
            "product": "4K USB-C Monitor 27\"",
            "category": "Electronics",
            "quantity": "-2",
            "unit_price": "$349.00",
            "unit_cost": "210.00",
            "status": "Error",
        },
        {
            "order_id": "ORD-9902",
            "order_date": "not-a-date",
            "customer_name": "Samira Rao",
            "customer_email": "samira@demo.io",
            "region": "Asia-Pacific",
            "channel": "Marketplace",
            "product": "Pro Mechanical Keyboard",
            "category": "Workspace",
            "quantity": "1",
            "unit_price": "$129.00",
            "unit_cost": "62.00",
            "status": "Pending",
        },
        {
            "order_id": "ORD-9903",
            "order_date": "2026-04-09",
            "customer_name": "Victor Hale",
            "customer_email": "victor@haledev.com",
            "region": "Europe",
            "channel": "Partner Referral",
            "product": "Workflow Automation Pro",
            "category": "Software",
            "quantity": "2",
            "unit_price": "TBD",
            "unit_cost": "21.00",
            "status": "Hold",
        },
        {
            "order_id": "ORD-9904",
            "order_date": "2026-03-18",
            "customer_name": "Nina Park",
            "customer_email": "nina@parkops.io",
            "region": "North America",
            "channel": "Direct Web",
            "product": "Wireless Vertical Mouse",
            "category": "Accessories",
            "quantity": "0",
            "unit_price": "$49.00",
            "unit_cost": "18.00",
            "status": "Cancelled",
        },
        {
            "order_id": "ORD-9905",
            "order_date": "2026-05-22",
            "customer_name": "Owen Blake",
            "customer_email": "owen@blake.co",
            "region": "Middle East",
            "channel": "Email Campaign",
            "product": "Ergonomic Mesh Chair",
            "category": "Ergonomics",
            "quantity": "1",
            "unit_price": "-$289.00",
            "unit_cost": "152.00",
            "status": "Refunded",
        },
        {
            "order_id": "ORD-9906",
            "order_date": "2026-06-11",
            "customer_name": "Clara Novak",
            "customer_email": "clara@novak.eu",
            "region": "Europe",
            "channel": "Marketplace",
            "product": "10-in-1 Thunderbolt Hub",
            "category": "Accessories",
            "quantity": "abc",
            "unit_price": "$89.00",
            "unit_cost": "38.00",
            "status": "Error",
        },
    ]
    rows.extend(corrupt_rows)
    rng.shuffle(rows)
    return rows


def write_messy_csv() -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rows = generate_dataset()
    fieldnames = [
        "order_id",
        "order_date",
        "customer_name",
        "customer_email",
        "region",
        "channel",
        "product",
        "category",
        "quantity",
        "unit_price",
        "unit_cost",
        "status",
    ]
    with RAW_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return RAW_CSV


if __name__ == "__main__":
    path = write_messy_csv()
    with path.open(encoding="utf-8") as fh:
        row_count = sum(1 for _ in csv.DictReader(fh))
    print(f"Generated {row_count} messy order rows -> {path}")
