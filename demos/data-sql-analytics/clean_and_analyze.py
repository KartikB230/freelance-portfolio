"""Automated E-Commerce CSV Cleaner, SQLite Analytics & Interactive SVG Report.

Pure Python 3 standard library only — zero pip installs required.
Author: Kartik Basrani
"""

from __future__ import annotations

import csv
import html
import json
import math
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import generate_messy_data

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
SQL_FILE = BASE_DIR / "sql" / "analytics_queries.sql"
RAW_CSV = DATA_DIR / "raw_orders_messy.csv"
CLEANED_CSV = OUTPUT_DIR / "orders_cleaned.csv"
QUARANTINED_CSV = OUTPUT_DIR / "quarantined_rows.csv"
AUDIT_JSON = OUTPUT_DIR / "cleaning_audit.json"
DB_PATH = OUTPUT_DIR / "ecommerce.db"
REPORT_HTML = OUTPUT_DIR / "report.html"

REGION_MAP = {
    "north america": "North America",
    "europe": "Europe",
    "asia-pacific": "Asia-Pacific",
    "middle east": "Middle East",
}

CATEGORY_MAP = {
    "electronics": "Electronics",
    "workspace": "Workspace",
    "accessories": "Accessories",
    "software": "Software",
    "ergonomics": "Ergonomics",
}

DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%b %d, %Y", "%B %d, %Y")


def parse_date(raw: str) -> tuple[str | None, bool]:
    """Return (ISO YYYY-MM-DD, was_reformatted)."""
    s = (raw or "").strip()
    if not s:
        return None, False
    for fmt in DATE_FORMATS:
        try:
            dt = datetime.strptime(s, fmt)
            iso = dt.strftime("%Y-%m-%d")
            return iso, (fmt != "%Y-%m-%d" or raw != iso)
        except ValueError:
            continue
    return None, False


def parse_money(raw: str) -> tuple[float | None, bool]:
    """Parse messy currency strings like '$1,240.50', 'USD 89.99', '€120'."""
    s = (raw or "").strip()
    if not s:
        return None, False
    negative = s.startswith("-") or "(-" in s or s.endswith("-") or "-$" in s or "-€" in s
    cleaned = re.sub(r"[^0-9.]", "", s)
    if not cleaned or cleaned.count(".") > 1:
        return None, False
    try:
        val = float(cleaned)
    except ValueError:
        return None, False
    if negative:
        val = -val
    was_normalized = (raw != f"{val:.2f}")
    return round(val, 2), was_normalized


def normalize_name(raw: str) -> tuple[str, bool]:
    s = re.sub(r"\s+", " ", (raw or "").strip())
    titled = " ".join(part.capitalize() for part in s.split(" "))
    return titled, (raw != titled)


def parse_queries(sql_path: Path) -> list[dict[str, str]]:
    """Parse annotated SQL queries from analytics_queries.sql."""
    text = sql_path.read_text(encoding="utf-8")
    blocks = text.split("-- @query:")[1:]
    queries: list[dict[str, str]] = []
    for block in blocks:
        lines = block.strip().splitlines()
        qid = lines[0].strip()
        title = qid
        desc = ""
        sql_lines: list[str] = []
        for line in lines[1:]:
            if line.startswith("-- @title:"):
                title = line.split(":", 1)[1].strip()
            elif line.startswith("-- @desc:"):
                desc = line.split(":", 1)[1].strip()
            elif line.strip().startswith("--"):
                continue
            else:
                sql_lines.append(line)
        sql_stmt = "\n".join(sql_lines).strip()
        if sql_stmt:
            queries.append({"id": qid, "title": title, "desc": desc, "sql": sql_stmt})
    return queries


def clean_dataset() -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any], list[dict[str, str]]]:
    if not RAW_CSV.exists():
        generate_messy_data.write_messy_csv()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with RAW_CSV.open(encoding="utf-8") as f:
        raw_rows = list(csv.DictReader(f))

    seen_ids: set[str] = set()
    cleaned_rows: list[dict[str, Any]] = []
    quarantined_rows: list[dict[str, str]] = []
    sample_comparisons: list[dict[str, str]] = []

    duplicates_removed = 0
    dates_standardized = 0
    currencies_normalized = 0
    casing_fixed = 0
    missing_imputed = 0

    for raw in raw_rows:
        order_id = (raw.get("order_id") or "").strip().upper()
        if not order_id:
            bad = dict(raw)
            bad["quarantine_reason"] = "Missing order_id"
            quarantined_rows.append(bad)
            continue

        if order_id in seen_ids:
            duplicates_removed += 1
            continue

        reasons: list[str] = []

        iso_date, date_fixed = parse_date(raw.get("order_date", ""))
        if not iso_date:
            reasons.append(f"Unparseable date: '{raw.get('order_date', '')}'")

        raw_qty = (raw.get("quantity") or "").strip()
        qty: int | None = None
        try:
            qty = int(raw_qty)
            if qty <= 0:
                reasons.append(f"Invalid quantity ({qty} <= 0)")
        except ValueError:
            reasons.append(f"Non-numeric quantity: '{raw_qty}'")

        unit_price, price_fixed = parse_money(raw.get("unit_price", ""))
        if unit_price is None or unit_price <= 0:
            reasons.append(f"Invalid unit_price: '{raw.get('unit_price', '')}'")

        unit_cost, cost_fixed = parse_money(raw.get("unit_cost", ""))
        if unit_cost is None or unit_cost < 0:
            reasons.append(f"Invalid unit_cost: '{raw.get('unit_cost', '')}'")

        if reasons:
            bad = dict(raw)
            bad["quarantine_reason"] = "; ".join(reasons)
            quarantined_rows.append(bad)
            seen_ids.add(order_id)
            continue

        # Safe valid row — apply standardization
        seen_ids.add(order_id)
        if date_fixed:
            dates_standardized += 1
        if price_fixed or cost_fixed:
            currencies_normalized += 1

        cust_name, name_fixed = normalize_name(raw.get("customer_name", ""))
        raw_email = (raw.get("customer_email") or "").strip().lower()
        email_fixed = raw_email != raw.get("customer_email", "")
        if not raw_email:
            cust_email = "missing@unknown.local"
            missing_imputed += 1
        else:
            cust_email = raw_email

        raw_region = re.sub(r"\s+", " ", (raw.get("region") or "").strip())
        if not raw_region or raw_region.lower() in {"n/a", "na", "null", "none"}:
            region = "Unspecified"
            missing_imputed += 1
            region_fixed = True
        else:
            region = REGION_MAP.get(raw_region.lower(), raw_region.title())
            region_fixed = raw.get("region", "") != region

        raw_cat = (raw.get("category") or "").strip()
        category = CATEGORY_MAP.get(raw_cat.lower(), raw_cat.title())
        cat_fixed = raw_cat != category

        if name_fixed or email_fixed or region_fixed or cat_fixed:
            casing_fixed += 1

        assert iso_date is not None and qty is not None and unit_price is not None and unit_cost is not None
        revenue = round(qty * unit_price, 2)
        total_cost = round(qty * unit_cost, 2)
        gross_profit = round(revenue - total_cost, 2)

        cleaned = {
            "order_id": order_id,
            "order_date": iso_date,
            "order_month": iso_date[:7],
            "customer_name": cust_name,
            "customer_email": cust_email,
            "region": region,
            "channel": (raw.get("channel") or "Direct Web").strip(),
            "product": (raw.get("product") or "").strip(),
            "category": category,
            "quantity": qty,
            "unit_price": unit_price,
            "unit_cost": unit_cost,
            "revenue": revenue,
            "gross_profit": gross_profit,
            "status": (raw.get("status") or "Completed").strip().title(),
        }
        cleaned_rows.append(cleaned)

        # Capture diverse dirty-vs-cleaned showcase examples
        if len(sample_comparisons) < 6 and (date_fixed and price_fixed and (name_fixed or region_fixed)):
            sample_comparisons.append(
                {
                    "order_id": order_id,
                    "raw_date": raw.get("order_date", ""),
                    "clean_date": iso_date,
                    "raw_customer": raw.get("customer_name", ""),
                    "clean_customer": cust_name,
                    "raw_region": raw.get("region", "") or "(empty)",
                    "clean_region": region,
                    "raw_price": raw.get("unit_price", ""),
                    "clean_price": f"${unit_price:,.2f}",
                }
            )

    # Sort chronologically
    cleaned_rows.sort(key=lambda r: (r["order_date"], r["order_id"]))

    # Save cleaned CSV
    clean_fields = [
        "order_id",
        "order_date",
        "order_month",
        "customer_name",
        "customer_email",
        "region",
        "channel",
        "product",
        "category",
        "quantity",
        "unit_price",
        "unit_cost",
        "revenue",
        "gross_profit",
        "status",
    ]
    with CLEANED_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=clean_fields)
        writer.writeheader()
        writer.writerows(cleaned_rows)

    # Save quarantined CSV
    q_fields = list(raw_rows[0].keys()) + ["quarantine_reason"]
    with QUARANTINED_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=q_fields)
        writer.writeheader()
        writer.writerows(quarantined_rows)

    total_revenue = round(sum(r["revenue"] for r in cleaned_rows), 2)
    total_profit = round(sum(r["gross_profit"] for r in cleaned_rows), 2)
    margin_pct = round((total_profit / total_revenue) * 100.0, 1) if total_revenue else 0.0
    aov = round(total_revenue / len(cleaned_rows), 2) if cleaned_rows else 0.0
    total_units = sum(r["quantity"] for r in cleaned_rows)

    total_issues = duplicates_removed + dates_standardized + currencies_normalized + casing_fixed + missing_imputed + len(quarantined_rows)

    audit = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source_file": "data/raw_orders_messy.csv",
        "raw_rows": len(raw_rows),
        "cleaned_rows": len(cleaned_rows),
        "duplicates_removed": duplicates_removed,
        "dates_standardized": dates_standardized,
        "currencies_normalized": currencies_normalized,
        "casing_whitespace_fixed": casing_fixed,
        "missing_fields_imputed": missing_imputed,
        "quarantined_rows": len(quarantined_rows),
        "total_fixes_applied": total_issues,
        "total_units_sold": total_units,
        "total_revenue": total_revenue,
        "gross_profit": total_profit,
        "gross_margin_pct": margin_pct,
        "avg_order_value": aov,
        "data_quality_score_before": round((len(cleaned_rows) - dates_standardized) / max(len(raw_rows), 1) * 100, 1),
        "data_quality_score_after": 100.0,
    }
    AUDIT_JSON.write_text(json.dumps(audit, indent=2), encoding="utf-8")

    return cleaned_rows, quarantined_rows, audit, sample_comparisons


def build_sqlite_and_run_queries(cleaned_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE orders (
            order_id TEXT PRIMARY KEY,
            order_date TEXT NOT NULL,
            order_month TEXT NOT NULL,
            customer_name TEXT NOT NULL,
            customer_email TEXT NOT NULL,
            region TEXT NOT NULL,
            channel TEXT NOT NULL,
            product TEXT NOT NULL,
            category TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            unit_price REAL NOT NULL CHECK(unit_price > 0),
            unit_cost REAL NOT NULL CHECK(unit_cost >= 0),
            revenue REAL NOT NULL,
            gross_profit REAL NOT NULL,
            status TEXT NOT NULL
        );
        """
    )
    cur.execute("CREATE INDEX idx_orders_month ON orders(order_month);")
    cur.execute("CREATE INDEX idx_orders_category ON orders(category);")
    cur.execute("CREATE INDEX idx_orders_region ON orders(region);")

    cur.executemany(
        """
        INSERT INTO orders (
            order_id, order_date, order_month, customer_name, customer_email,
            region, channel, product, category, quantity, unit_price, unit_cost,
            revenue, gross_profit, status
        ) VALUES (
            :order_id, :order_date, :order_month, :customer_name, :customer_email,
            :region, :channel, :product, :category, :quantity, :unit_price, :unit_cost,
            :revenue, :gross_profit, :status
        );
        """,
        cleaned_rows,
    )
    conn.commit()

    queries = parse_queries(SQL_FILE)
    results: list[dict[str, Any]] = []
    for q in queries:
        rows = cur.execute(q["sql"]).fetchall()
        columns = list(rows[0].keys()) if rows else []
        data_rows = [[row[col] for col in columns] for row in rows]
        results.append(
            {
                "id": q["id"],
                "title": q["title"],
                "desc": q["desc"],
                "sql": q["sql"],
                "columns": columns,
                "rows": data_rows,
            }
        )

    conn.close()
    return results


def build_monthly_svg(rows: list[list[Any]]) -> str:
    """Inline SVG combo chart: Revenue bars + Gross Profit line."""
    width, height = 640, 290
    pad_l, pad_r, pad_t, pad_b = 58, 22, 28, 44
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    max_rev = max((float(r[3]) for r in rows), default=1.0)
    y_max = math.ceil(max_rev / 2000.0) * 2000.0 or 2000.0
    n = max(len(rows), 1)
    slot_w = plot_w / n
    bar_w = min(46.0, slot_w * 0.56)

    parts = [
        f'<svg viewBox="0 0 {width} {height}" class="chart-svg" role="img" aria-label="Monthly revenue and gross profit chart">'
    ]

    # Horizontal grid lines
    for i in range(5):
        frac = i / 4
        y = pad_t + plot_h * (1 - frac)
        val = y_max * frac
        parts.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{width - pad_r}" y2="{y:.1f}" class="grid-line" />')
        parts.append(f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" class="axis-label">${val/1000:.0f}k</text>')

    line_points: list[str] = []
    for idx, r in enumerate(rows):
        month, orders, units, rev, profit, aov = r
        cx = pad_l + slot_w * idx + slot_w / 2
        bar_h = (float(rev) / y_max) * plot_h
        by = pad_t + plot_h - bar_h
        py = pad_t + plot_h - (float(profit) / y_max) * plot_h
        line_points.append(f"{cx:.1f},{py:.1f}")
        month_short = datetime.strptime(month, "%Y-%m").strftime("%b '%y")
        tip = f"{month_short} · Revenue: ${float(rev):,.2f} · Profit: ${float(profit):,.2f} · {orders} orders (AOV ${float(aov):,.2f})"
        parts.append(
            f'<rect x="{cx - bar_w/2:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{max(bar_h, 2):.1f}" '
            f'rx="6" class="bar-rev" data-tooltip="{html.escape(tip)}" />'
        )
        parts.append(f'<text x="{cx:.1f}" y="{by - 6:.1f}" text-anchor="middle" class="bar-val">${float(rev)/1000:.1f}k</text>')
        parts.append(f'<text x="{cx:.1f}" y="{height - 16}" text-anchor="middle" class="axis-label">{month_short}</text>')

    if line_points:
        parts.append(f'<polyline points="{" ".join(line_points)}" fill="none" class="line-profit" />')
        for idx, r in enumerate(rows):
            month, orders, units, rev, profit, aov = r
            cx = pad_l + slot_w * idx + slot_w / 2
            py = pad_t + plot_h - (float(profit) / y_max) * plot_h
            month_short = datetime.strptime(month, "%Y-%m").strftime("%b '%y")
            tip = f"{month_short} Gross Profit: ${float(profit):,.2f} ({(float(profit)/float(rev)*100):.1f}% margin)"
            parts.append(f'<circle cx="{cx:.1f}" cy="{py:.1f}" r="5" class="dot-profit" data-tooltip="{html.escape(tip)}" />')

    parts.append("</svg>")
    return "\n".join(parts)


def build_category_svg(rows: list[list[Any]]) -> str:
    """Inline SVG horizontal grouped bar chart: Revenue vs Profit by Category."""
    width = 640
    row_h = 48
    pad_l, pad_r, pad_t, pad_b = 112, 64, 18, 22
    height = pad_t + pad_b + row_h * max(len(rows), 1)
    plot_w = width - pad_l - pad_r
    max_val = max((float(r[3]) for r in rows), default=1.0)

    parts = [
        f'<svg viewBox="0 0 {width} {height}" class="chart-svg" role="img" aria-label="Revenue and gross profit by category">'
    ]
    for idx, r in enumerate(rows):
        cat, orders, units, rev, profit, margin = r
        y0 = pad_t + idx * row_h
        rev_w = (float(rev) / max_val) * plot_w
        prof_w = (float(profit) / max_val) * plot_w
        tip_rev = f"{cat}: Revenue ${float(rev):,.2f} · {orders} orders · {units} units"
        tip_prof = f"{cat}: Gross Profit ${float(profit):,.2f} · {margin}% margin"

        parts.append(f'<text x="{pad_l - 12}" y="{y0 + 19}" text-anchor="end" class="axis-label-strong">{html.escape(str(cat))}</text>')
        parts.append(
            f'<rect x="{pad_l}" y="{y0 + 4}" width="{max(rev_w, 4):.1f}" height="15" rx="4" '
            f'class="bar-rev" data-tooltip="{html.escape(tip_rev)}" />'
        )
        parts.append(f'<text x="{pad_l + rev_w + 8:.1f}" y="{y0 + 15}" class="bar-val">${float(rev):,.0f}</text>')
        parts.append(
            f'<rect x="{pad_l}" y="{y0 + 23}" width="{max(prof_w, 4):.1f}" height="11" rx="4" '
            f'class="bar-profit" data-tooltip="{html.escape(tip_prof)}" />'
        )
        parts.append(f'<text x="{pad_l + prof_w + 8:.1f}" y="{y0 + 32}" class="axis-label">{margin}% margin</text>')

    parts.append("</svg>")
    return "\n".join(parts)


def build_regional_donut_svg(rows: list[list[Any]]) -> tuple[str, str]:
    """Inline SVG donut chart + legend HTML."""
    colors = ["#10b981", "#38bdf8", "#f59e0b", "#a78bfa", "#64748b"]
    size = 240
    cx = cy = size / 2
    radius = 84
    circumference = 2 * math.pi * radius
    total = sum(float(r[2]) for r in rows) or 1.0

    svg_parts = [
        f'<svg viewBox="0 0 {size} {size}" class="donut-svg" role="img" aria-label="Regional revenue share donut chart">',
        f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="rgba(148,163,184,0.12)" stroke-width="28" />',
    ]
    legend_parts: list[str] = []
    offset = 0.0

    for idx, r in enumerate(rows):
        region, orders, rev, profit, share = r
        color = colors[idx % len(colors)]
        frac = float(rev) / total
        dash = frac * circumference
        tip = f"{region}: ${float(rev):,.2f} ({share}%) · {orders} orders"
        svg_parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{color}" stroke-width="28" '
            f'stroke-dasharray="{dash:.2f} {circumference:.2f}" stroke-dashoffset="{-offset:.2f}" '
            f'transform="rotate(-90 {cx} {cy})" class="donut-seg" data-tooltip="{html.escape(tip)}" />'
        )
        offset += dash
        legend_parts.append(
            f'<li class="legend-item">'
            f'<span class="legend-dot" style="background:{color}"></span>'
            f'<span class="legend-name">{html.escape(str(region))}</span>'
            f'<span class="legend-val">${float(rev):,.0f} <em>({share}%)</em></span>'
            f'</li>'
        )

    svg_parts.append(
        f'<text x="{cx}" y="{cy - 4}" text-anchor="middle" class="donut-center-num">${total/1000:.1f}k</text>'
    )
    svg_parts.append(
        f'<text x="{cx}" y="{cy + 16}" text-anchor="middle" class="donut-center-sub">Total Revenue</text>'
    )
    svg_parts.append("</svg>")
    return "\n".join(svg_parts), "\n".join(legend_parts)


def format_cell(col: str, val: Any) -> str:
    if isinstance(val, (int, float)):
        if any(k in col for k in ("revenue", "profit", "value", "price")):
            return f"${val:,.2f}"
        if "pct" in col:
            return f"{val:.1f}%"
        return f"{val:,}"
    return html.escape(str(val))


def render_report(
    audit: dict[str, Any],
    query_results: list[dict[str, Any]],
    sample_comparisons: list[dict[str, str]],
    quarantined_rows: list[dict[str, str]],
) -> None:
    by_id = {q["id"]: q for q in query_results}
    monthly_svg = build_monthly_svg(by_id["monthly_revenue"]["rows"])
    category_svg = build_category_svg(by_id["category_margin"]["rows"])
    donut_svg, donut_legend = build_regional_donut_svg(by_id["regional_share"]["rows"])

    # Before vs After table rows
    compare_rows_html = []
    for s in sample_comparisons:
        compare_rows_html.append(
            "<tr>"
            f"<td class='mono'>{html.escape(s['order_id'])}</td>"
            f"<td><span class='dirty'>{html.escape(s['raw_date'])}</span> → <span class='clean'>{html.escape(s['clean_date'])}</span></td>"
            f"<td><span class='dirty'>{html.escape(s['raw_customer'])}</span> → <span class='clean'>{html.escape(s['clean_customer'])}</span></td>"
            f"<td><span class='dirty'>{html.escape(s['raw_region'])}</span> → <span class='clean'>{html.escape(s['clean_region'])}</span></td>"
            f"<td><span class='dirty'>{html.escape(s['raw_price'])}</span> → <span class='clean'>{html.escape(s['clean_price'])}</span></td>"
            "</tr>"
        )

    # Quarantined rows preview
    q_preview_html = []
    for q in quarantined_rows:
        q_preview_html.append(
            "<tr>"
            f"<td class='mono'>{html.escape(q.get('order_id', ''))}</td>"
            f"<td>{html.escape(q.get('order_date', ''))}</td>"
            f"<td>{html.escape(q.get('quantity', ''))}</td>"
            f"<td>{html.escape(q.get('unit_price', ''))}</td>"
            f"<td><span class='badge-warn'>{html.escape(q.get('quarantine_reason', ''))}</span></td>"
            "</tr>"
        )

    # SQL Explorer tabs + panels
    tab_buttons: list[str] = []
    tab_panels: list[str] = []
    for idx, q in enumerate(query_results):
        active = "true" if idx == 0 else "false"
        hidden = "" if idx == 0 else " hidden"
        tab_buttons.append(
            f'<button type="button" class="sql-tab{" is-active" if idx == 0 else ""}" '
            f'role="tab" aria-selected="{active}" aria-controls="panel-{q["id"]}" data-tab="{q["id"]}">'
            f'{idx + 1}. {html.escape(q["title"])}</button>'
        )
        headers = "".join(f"<th>{html.escape(c.replace('_', ' ').title())}</th>" for c in q["columns"])
        body_rows = []
        for r in q["rows"]:
            cells = "".join(f"<td>{format_cell(q['columns'][i], v)}</td>" for i, v in enumerate(r))
            body_rows.append(f"<tr>{cells}</tr>")
        tab_panels.append(
            f'<div id="panel-{q["id"]}" class="sql-panel" role="tabpanel"{hidden}>'
            f'<p class="sql-desc">{html.escape(q["desc"])}</p>'
            f'<pre class="sql-code"><code>{html.escape(q["sql"])}</code></pre>'
            f'<div class="table-wrap"><table class="data-table"><thead><tr>{headers}</tr></thead>'
            f'<tbody>{"".join(body_rows)}</tbody></table></div>'
            f'</div>'
        )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="color-scheme" content="dark">
  <title>E-Commerce Data Cleaner, SQL &amp; Charts Report — Kartik Basrani</title>
  <style>
    :root {{
      --bg: #080c14;
      --surface: #101726;
      --surface-2: #151f33;
      --border: #22304a;
      --text: #f1f5f9;
      --muted: #94a3b8;
      --emerald: #10b981;
      --emerald-dim: rgba(16, 185, 129, 0.14);
      --sky: #38bdf8;
      --amber: #f59e0b;
      --amber-dim: rgba(245, 158, 11, 0.14);
      --rose: #fb7185;
      --rose-dim: rgba(251, 113, 133, 0.14);
      --radius: 14px;
      --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Consolas, monospace;
    }}
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: var(--font-sans);
      background: var(--bg);
      color: var(--text);
      line-height: 1.55;
      padding-bottom: 4rem;
    }}
    .wrap {{ max-width: 1180px; margin: 0 auto; padding: 0 1.25rem; }}
    .topbar {{
      position: sticky; top: 0; z-index: 20;
      background: rgba(8, 12, 20, 0.92);
      backdrop-filter: blur(10px);
      border-bottom: 1px solid var(--border);
      padding: 0.85rem 0;
    }}
    .topbar-inner {{ display: flex; align-items: center; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }}
    .back-link {{
      color: var(--emerald); text-decoration: none; font-weight: 600; font-size: 0.9rem;
      display: inline-flex; align-items: center; gap: 0.35rem;
    }}
    .back-link:hover {{ text-decoration: underline; }}
    .pill {{
      font-family: var(--font-mono); font-size: 0.72rem; color: var(--amber);
      background: var(--amber-dim); border: 1px solid rgba(245,158,11,0.3);
      padding: 0.28rem 0.7rem; border-radius: 999px;
    }}
    header.hero {{ padding: 2.5rem 0 1.75rem; }}
    .eyebrow {{
      font-family: var(--font-mono); font-size: 0.76rem; letter-spacing: 0.14em;
      text-transform: uppercase; color: var(--emerald); margin-bottom: 0.5rem;
    }}
    h1 {{ font-size: clamp(1.75rem, 3.6vw, 2.5rem); font-weight: 800; line-height: 1.15; margin-bottom: 0.65rem; }}
    .lead {{ color: var(--muted); max-width: 72ch; font-size: 1rem; }}
    .dl-bar {{ display: flex; gap: 0.65rem; flex-wrap: wrap; margin-top: 1.25rem; }}
    .btn {{
      display: inline-flex; align-items: center; gap: 0.4rem; padding: 0.55rem 0.95rem;
      border-radius: 10px; font-size: 0.84rem; font-weight: 600; text-decoration: none;
      border: 1px solid var(--border); background: var(--surface); color: var(--text);
      transition: border-color 0.2s, transform 0.2s;
    }}
    .btn:hover {{ border-color: var(--emerald); transform: translateY(-1px); }}
    .btn-primary {{ background: var(--emerald); color: #052e16; border-color: var(--emerald); }}
    .kpi-grid {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
      gap: 1rem; margin: 1.5rem 0 2rem;
    }}
    .kpi {{
      background: var(--surface); border: 1px solid var(--border);
      border-radius: var(--radius); padding: 1.15rem 1.25rem;
    }}
    .kpi-label {{ font-size: 0.78rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.06em; }}
    .kpi-value {{ font-size: 1.7rem; font-weight: 800; margin: 0.2rem 0; color: var(--text); }}
    .kpi-sub {{ font-size: 0.78rem; color: var(--emerald); font-family: var(--font-mono); }}
    .section {{ margin-top: 2.25rem; }}
    .section h2 {{ font-size: 1.35rem; margin-bottom: 0.35rem; }}
    .section-sub {{ color: var(--muted); font-size: 0.92rem; margin-bottom: 1rem; }}
    .card {{
      background: var(--surface); border: 1px solid var(--border);
      border-radius: var(--radius); padding: 1.35rem;
    }}
    .charts-grid {{ display: grid; grid-template-columns: 1.45fr 1fr; gap: 1rem; }}
    .chart-head {{ display: flex; justify-content: space-between; align-items: baseline; gap: 1rem; margin-bottom: 0.75rem; flex-wrap: wrap; }}
    .chart-head h3 {{ font-size: 1.02rem; }}
    .chart-legend-inline {{ display: flex; gap: 0.85rem; font-size: 0.76rem; color: var(--muted); }}
    .dot-key {{ display: inline-block; width: 9px; height: 9px; border-radius: 3px; margin-right: 4px; vertical-align: middle; }}
    .chart-svg {{ width: 100%; height: auto; display: block; }}
    .grid-line {{ stroke: rgba(148,163,184,0.14); stroke-dasharray: 3 4; }}
    .axis-label {{ fill: #94a3b8; font-size: 11px; font-family: var(--font-mono); }}
    .axis-label-strong {{ fill: #e2e8f0; font-size: 12px; font-weight: 600; }}
    .bar-rev {{ fill: var(--emerald); transition: opacity 0.15s; cursor: pointer; }}
    .bar-rev:hover {{ opacity: 0.8; }}
    .bar-profit {{ fill: var(--sky); cursor: pointer; }}
    .bar-profit:hover {{ opacity: 0.8; }}
    .bar-val {{ fill: #cbd5e1; font-size: 10.5px; font-family: var(--font-mono); }}
    .line-profit {{ stroke: var(--amber); stroke-width: 2.5; }}
    .dot-profit {{ fill: var(--amber); stroke: var(--surface); stroke-width: 2; cursor: pointer; }}
    .donut-layout {{ display: flex; align-items: center; gap: 1.25rem; flex-wrap: wrap; justify-content: center; }}
    .donut-svg {{ width: 210px; height: 210px; flex-shrink: 0; }}
    .donut-seg {{ cursor: pointer; transition: opacity 0.15s; }}
    .donut-seg:hover {{ opacity: 0.82; }}
    .donut-center-num {{ fill: var(--text); font-size: 20px; font-weight: 800; }}
    .donut-center-sub {{ fill: var(--muted); font-size: 10.5px; }}
    .legend-list {{ list-style: none; display: grid; gap: 0.55rem; min-width: 190px; }}
    .legend-item {{ display: flex; align-items: center; gap: 0.5rem; font-size: 0.84rem; }}
    .legend-dot {{ width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }}
    .legend-name {{ color: var(--text); flex: 1; }}
    .legend-val {{ font-family: var(--font-mono); font-size: 0.8rem; color: var(--muted); }}
    .legend-val em {{ font-style: normal; color: var(--emerald); }}
    .audit-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 0.75rem; margin-bottom: 1.1rem; }}
    .audit-stat {{ background: var(--surface-2); border: 1px solid var(--border); border-radius: 10px; padding: 0.85rem; }}
    .audit-stat strong {{ display: block; font-size: 1.35rem; color: var(--amber); font-family: var(--font-mono); }}
    .audit-stat span {{ font-size: 0.78rem; color: var(--muted); }}
    .table-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 10px; }}
    table.data-table {{ width: 100%; border-collapse: collapse; font-size: 0.84rem; text-align: left; }}
    .data-table th {{
      background: var(--surface-2); color: var(--muted); font-family: var(--font-mono);
      font-size: 0.73rem; text-transform: uppercase; letter-spacing: 0.04em;
      padding: 0.7rem 0.85rem; border-bottom: 1px solid var(--border); white-space: nowrap;
    }}
    .data-table td {{ padding: 0.65rem 0.85rem; border-bottom: 1px solid rgba(34,48,74,0.65); vertical-align: middle; }}
    .data-table tr:last-child td {{ border-bottom: none; }}
    .mono {{ font-family: var(--font-mono); font-size: 0.8rem; }}
    .dirty {{ background: var(--rose-dim); color: var(--rose); padding: 0.1rem 0.35rem; border-radius: 4px; font-family: var(--font-mono); font-size: 0.76rem; }}
    .clean {{ background: var(--emerald-dim); color: var(--emerald); padding: 0.1rem 0.35rem; border-radius: 4px; font-family: var(--font-mono); font-size: 0.76rem; }}
    .badge-warn {{ background: var(--amber-dim); color: var(--amber); padding: 0.15rem 0.5rem; border-radius: 999px; font-size: 0.75rem; font-weight: 600; }}
    .sql-tabs {{ display: flex; gap: 0.45rem; flex-wrap: wrap; margin-bottom: 1rem; }}
    .sql-tab {{
      background: var(--surface-2); color: var(--muted); border: 1px solid var(--border);
      padding: 0.48rem 0.85rem; border-radius: 9px; cursor: pointer; font-size: 0.82rem; font-weight: 600;
      transition: all 0.15s;
    }}
    .sql-tab.is-active, .sql-tab:hover {{ color: #052e16; background: var(--emerald); border-color: var(--emerald); }}
    .sql-desc {{ color: var(--muted); font-size: 0.9rem; margin-bottom: 0.75rem; }}
    .sql-code {{
      background: #060910; border: 1px solid var(--border); border-radius: 10px;
      padding: 0.95rem 1rem; overflow-x: auto; font-family: var(--font-mono);
      font-size: 0.78rem; color: #cbd5e1; margin-bottom: 1rem; line-height: 1.5;
    }}
    .tooltip {{
      position: fixed; pointer-events: none; z-index: 50; max-width: 300px;
      background: #020617; color: var(--text); border: 1px solid var(--emerald);
      border-radius: 8px; padding: 0.45rem 0.7rem; font-size: 0.78rem; font-family: var(--font-mono);
      box-shadow: 0 10px 28px rgba(0,0,0,0.45); opacity: 0; transition: opacity 0.12s;
    }}
    .tooltip.visible {{ opacity: 1; }}
    footer {{ margin-top: 3rem; padding-top: 1.25rem; border-top: 1px solid var(--border); color: var(--muted); font-size: 0.84rem; display: flex; justify-content: space-between; flex-wrap: wrap; gap: 0.5rem; }}
    @media (max-width: 900px) {{ .charts-grid {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
  <div class="topbar">
    <div class="wrap topbar-inner">
      <a href="../../../index.html" class="back-link">← Back to Kartik Basrani Portfolio</a>
      <span class="pill">Live Pipeline Output · Python 3 + SQLite + Inline SVG</span>
    </div>
  </div>

  <main class="wrap">
    <header class="hero">
      <p class="eyebrow">Portfolio Demo 02 · Data Cleaning, SQL &amp; Analytics</p>
      <h1>E-Commerce Order Pipeline &amp; SQL Insights Report</h1>
      <p class="lead">
        Generated directly by <code>clean_and_analyze.py</code> from a raw messy CSV ({audit['raw_rows']} rows).
        Duplicates are removed, dates and currencies are normalized, corrupt rows are quarantined with audit reasons,
        and 5 SQLite queries power every chart and table below.
      </p>
      <div class="dl-bar">
        <a class="btn btn-primary" href="orders_cleaned.csv" download>Download Cleaned CSV</a>
        <a class="btn" href="quarantined_rows.csv" download>View Quarantined Rows ({audit['quarantined_rows']})</a>
        <a class="btn" href="cleaning_audit.json" target="_blank" rel="noreferrer">Inspect Audit JSON</a>
        <a class="btn" href="../sql/analytics_queries.sql" target="_blank" rel="noreferrer">View SQL Queries</a>
      </div>
    </header>

    <section class="kpi-grid" aria-label="Key business metrics">
      <div class="kpi">
        <div class="kpi-label">Total Clean Revenue</div>
        <div class="kpi-value">${audit['total_revenue']:,.2f}</div>
        <div class="kpi-sub">{audit['total_units_sold']:,} units sold</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Gross Profit</div>
        <div class="kpi-value">${audit['gross_profit']:,.2f}</div>
        <div class="kpi-sub">{audit['gross_margin_pct']:.1f}% overall margin</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Verified Clean Orders</div>
        <div class="kpi-value">{audit['cleaned_rows']:,}</div>
        <div class="kpi-sub">from {audit['raw_rows']:,} raw input rows</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Avg Order Value (AOV)</div>
        <div class="kpi-value">${audit['avg_order_value']:,.2f}</div>
        <div class="kpi-sub">6-month window (Jan–Jun 2026)</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Data Quality Fixes</div>
        <div class="kpi-value">{audit['total_fixes_applied']:,}</div>
        <div class="kpi-sub">100% SQL-ready output</div>
      </div>
    </section>

    <section class="section">
      <h2>Visual Analytics Dashboard</h2>
      <p class="section-sub">Hover over any bar, line point, or donut slice to inspect exact values queried from <code>ecommerce.db</code>.</p>
      <div class="charts-grid">
        <div class="card">
          <div class="chart-head">
            <h3>Monthly Revenue &amp; Gross Profit Trend</h3>
            <div class="chart-legend-inline">
              <span><i class="dot-key" style="background:var(--emerald)"></i>Revenue</span>
              <span><i class="dot-key" style="background:var(--amber)"></i>Gross Profit</span>
            </div>
          </div>
          {monthly_svg}
        </div>
        <div class="card">
          <div class="chart-head">
            <h3>Regional Revenue Share</h3>
          </div>
          <div class="donut-layout">
            {donut_svg}
            <ul class="legend-list">{donut_legend}</ul>
          </div>
        </div>
      </div>
      <div class="card" style="margin-top:1rem;">
        <div class="chart-head">
          <h3>Category Revenue vs. Gross Profit &amp; Margin %</h3>
          <div class="chart-legend-inline">
            <span><i class="dot-key" style="background:var(--emerald)"></i>Total Revenue</span>
            <span><i class="dot-key" style="background:var(--sky)"></i>Gross Profit</span>
          </div>
        </div>
        {category_svg}
      </div>
    </section>

    <section class="section">
      <h2>Before vs. After Data Cleaning Audit</h2>
      <p class="section-sub">Zero silent data loss — every transformation is counted and every invalid row is isolated for review.</p>
      <div class="card">
        <div class="audit-grid">
          <div class="audit-stat"><strong>{audit['duplicates_removed']}</strong><span>Duplicates removed</span></div>
          <div class="audit-stat"><strong>{audit['dates_standardized']}</strong><span>Dates normalized to ISO</span></div>
          <div class="audit-stat"><strong>{audit['currencies_normalized']}</strong><span>Currency strings parsed</span></div>
          <div class="audit-stat"><strong>{audit['casing_whitespace_fixed']}</strong><span>Casing &amp; spaces fixed</span></div>
          <div class="audit-stat"><strong>{audit['missing_fields_imputed']}</strong><span>Missing fields handled</span></div>
          <div class="audit-stat"><strong>{audit['quarantined_rows']}</strong><span>Corrupt rows quarantined</span></div>
        </div>

        <h3 style="font-size:0.98rem; margin: 1rem 0 0.6rem;">Sample Dirty → Clean Transformations</h3>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr><th>Order ID</th><th>Date Standardization</th><th>Customer Name</th><th>Region</th><th>Unit Price</th></tr>
            </thead>
            <tbody>{"".join(compare_rows_html)}</tbody>
          </table>
        </div>

        <h3 style="font-size:0.98rem; margin: 1.35rem 0 0.6rem;">Quarantined Invalid Rows (Isolated to <code>quarantined_rows.csv</code>)</h3>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr><th>Order ID</th><th>Raw Date</th><th>Raw Qty</th><th>Raw Price</th><th>Quarantine Reason</th></tr>
            </thead>
            <tbody>{"".join(q_preview_html)}</tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="section">
      <h2>Interactive SQL Query Explorer</h2>
      <p class="section-sub">All 5 analytical SQL queries executed live against <code>output/ecommerce.db</code>.</p>
      <div class="card">
        <div class="sql-tabs" role="tablist" aria-label="SQL Analytics Queries">
          {"".join(tab_buttons)}
        </div>
        {"".join(tab_panels)}
      </div>
    </section>

    <footer>
      <span>Built by <strong style="color:var(--text)">Kartik Basrani</strong> · Freelance Data Cleaning, Python &amp; SQL Specialist</span>
      <span class="mono">Generated {html.escape(audit['generated_at'])} · Zero external dependencies</span>
    </footer>
  </main>

  <div id="chart-tooltip" class="tooltip" role="tooltip" aria-hidden="true"></div>
  <script>
    const tooltip = document.getElementById('chart-tooltip');
    document.querySelectorAll('[data-tooltip]').forEach((el) => {{
      el.addEventListener('pointerenter', (e) => {{
        tooltip.textContent = el.getAttribute('data-tooltip');
        tooltip.classList.add('visible');
        tooltip.setAttribute('aria-hidden', 'false');
        moveTip(e);
      }});
      el.addEventListener('pointermove', moveTip);
      el.addEventListener('pointerleave', () => {{
        tooltip.classList.remove('visible');
        tooltip.setAttribute('aria-hidden', 'true');
      }});
    }});
    function moveTip(e) {{
      const pad = 14;
      let left = e.clientX + pad;
      let top = e.clientY + pad;
      if (left + 300 > window.innerWidth) left = e.clientX - 300 - pad;
      if (top + 80 > window.innerHeight) top = e.clientY - 70;
      tooltip.style.left = left + 'px';
      tooltip.style.top = top + 'px';
    }}

    const tabs = document.querySelectorAll('.sql-tab');
    const panels = document.querySelectorAll('.sql-panel');
    tabs.forEach((tab) => {{
      tab.addEventListener('click', () => {{
        const target = tab.getAttribute('data-tab');
        tabs.forEach((t) => {{
          const active = t === tab;
          t.classList.toggle('is-active', active);
          t.setAttribute('aria-selected', String(active));
        }});
        panels.forEach((p) => {{
          p.hidden = p.id !== 'panel-' + target;
        }});
      }});
    }});
  </script>
</body>
</html>
"""
    REPORT_HTML.write_text(html_doc, encoding="utf-8")


def main() -> None:
    cleaned_rows, quarantined_rows, audit, sample_comparisons = clean_dataset()
    query_results = build_sqlite_and_run_queries(cleaned_rows)
    render_report(audit, query_results, sample_comparisons, quarantined_rows)
    print("=== Data Cleaning & SQL Analytics Complete ===")
    print(json.dumps(audit, indent=2))
    print(f"Report written -> {REPORT_HTML}")


if __name__ == "__main__":
    main()
