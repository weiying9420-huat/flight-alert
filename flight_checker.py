"""
Flight Price Alert: PEN/KUL → CNX (Chiang Mai)
每天逐月查询未来12个月的来回机票，价格 ≤ RM500 就发邮件。
Uses Kiwi Tequila API (free) + Gmail SMTP.
"""

import os
import smtplib
import json
import urllib.request
import urllib.parse
from datetime import datetime, timedelta
from calendar import monthrange
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

# ── Configuration ──────────────────────────────────────────────────────────
TEQUILA_API_KEY = os.environ["TEQUILA_API_KEY"]
GMAIL_USER      = os.environ["GMAIL_USER"]
GMAIL_APP_PASS  = os.environ["GMAIL_APP_PASS"]
ALERT_EMAIL     = os.environ["ALERT_EMAIL"]

PRICE_LIMIT_MYR  = 500
TRIP_NIGHTS      = 7
NIGHTS_TOLERANCE = 1
CURRENCY         = "MYR"
DESTINATION      = "CNX"   # Chiang Mai

ROUTES = [
    {"from": "PEN", "label": "Penang"},
    {"from": "KUL", "label": "Kuala Lumpur"},
]

# ── Generate monthly date windows for next 12 months ──────────────────────
def get_monthly_windows() -> list[tuple[str, str]]:
    """
    Returns 12 (date_from, date_to) pairs, one per calendar month.
    Each pair covers the full month (1st → last day).
    This ensures EVERY month is independently queried — no month is skipped
    even if cheaper months dominate the API's top-50 limit.

    Example output:
      [("09/05/2025", "31/05/2025"),  ← partial current month
       ("01/06/2025", "30/06/2025"),
       ...
       ("01/04/2026", "30/04/2026")]
    """
    windows = []
    today = datetime.now()

    for i in range(12):
        # Calculate year/month for this window
        month = (today.month - 1 + i) % 12 + 1
        year  = today.year + (today.month - 1 + i) // 12

        # Start: today for the current month, 1st for future months
        if i == 0:
            start = today
        else:
            start = datetime(year, month, 1)

        # End: last day of that month
        last_day = monthrange(year, month)[1]
        end = datetime(year, month, last_day)

        windows.append((start.strftime("%d/%m/%Y"), end.strftime("%d/%m/%Y")))

    return windows


# ── Tequila API ────────────────────────────────────────────────────────────
def search_flights(origin: str, date_from: str, date_to: str) -> list[dict]:
    """One API call covering a single month window."""
    params = {
        "fly_from":           origin,
        "fly_to":             DESTINATION,
        "date_from":          date_from,
        "date_to":            date_to,
        "nights_in_dst_from": TRIP_NIGHTS - NIGHTS_TOLERANCE,
        "nights_in_dst_to":   TRIP_NIGHTS + NIGHTS_TOLERANCE,
        "flight_type":        "round",
        "curr":               CURRENCY,
        "sort":               "price",
        "limit":              50,
        "max_stopovers":      2,
    }
    url = "https://tequila.kiwi.com/v2/search?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"apikey": TEQUILA_API_KEY})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read())
    return data.get("data", [])


def parse_flights(raw: list[dict], origin_label: str) -> list[dict]:
    deals = []
    for f in raw:
        price = round(f.get("price", 9999))
        if price > PRICE_LIMIT_MYR:
            continue
        dep_ts  = f.get("local_departure", "")[:10]
        ret_ts  = f.get("route", [{}])[-1].get("local_arrival", "")[:10]
        airlines = list({seg.get("airline", "") for seg in f.get("route", [])})
        deals.append({
            "origin":   origin_label,
            "dep_date": dep_ts,
            "ret_date": ret_ts,
            "airline":  " / ".join(sorted(airlines)),
            "price":    price,
            "url":      f.get("deep_link", "https://www.kiwi.com"),
        })
    return deals


# ── Email ──────────────────────────────────────────────────────────────────
DEAL_ROW = """\
<tr>
  <td style="padding:10px 12px;border-bottom:1px solid #f0f0f0;font-weight:600;color:#1a1a2e">{origin}</td>
  <td style="padding:10px 12px;border-bottom:1px solid #f0f0f0">{dep_date}</td>
  <td style="padding:10px 12px;border-bottom:1px solid #f0f0f0">{ret_date}</td>
  <td style="padding:10px 12px;border-bottom:1px solid #f0f0f0">{airline}</td>
  <td style="padding:10px 12px;border-bottom:1px solid #f0f0f0;font-weight:700;color:#e63946">RM {price}</td>
  <td style="padding:10px 12px;border-bottom:1px solid #f0f0f0">
    <a href="{url}" style="background:#e63946;color:#fff;padding:5px 12px;border-radius:4px;text-decoration:none;font-size:13px">Book →</a>
  </td>
</tr>"""

HTML_TEMPLATE = """\
<!DOCTYPE html><html><head><meta charset="UTF-8"></head>
<body style="font-family:'Helvetica Neue',Arial,sans-serif;background:#f8f8f8;margin:0;padding:20px">
<div style="max-width:700px;margin:0 auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 2px 12px rgba(0,0,0,.08)">
  <div style="background:linear-gradient(135deg,#1a1a2e,#16213e);padding:28px 32px">
    <div style="color:#e63946;font-size:12px;letter-spacing:3px;text-transform:uppercase;margin-bottom:6px">✈ Daily Flight Alert</div>
    <h1 style="color:#fff;margin:0;font-size:24px">Chiang Mai Deals Found!</h1>
    <div style="color:#aaa;font-size:13px;margin-top:6px">{today} · Round-trip ≤ RM {limit} · 7 nights · Checked all 12 months</div>
  </div>
  <div style="padding:24px 32px">
    <p style="color:#555;margin:0 0 20px">🎉 Found <strong>{count} deal(s)</strong> — every month of the next 12 months was checked individually.</p>
    <table style="width:100%;border-collapse:collapse;font-size:14px">
      <thead><tr style="background:#f5f5f5">
        <th style="padding:10px 12px;text-align:left;color:#888;font-size:12px;text-transform:uppercase">From</th>
        <th style="padding:10px 12px;text-align:left;color:#888;font-size:12px;text-transform:uppercase">Depart</th>
        <th style="padding:10px 12px;text-align:left;color:#888;font-size:12px;text-transform:uppercase">Return</th>
        <th style="padding:10px 12px;text-align:left;color:#888;font-size:12px;text-transform:uppercase">Airline</th>
        <th style="padding:10px 12px;text-align:left;color:#888;font-size:12px;text-transform:uppercase">Price</th>
        <th></th>
      </tr></thead>
      <tbody>{rows}</tbody>
    </table>
    <p style="color:#aaa;font-size:12px;margin-top:24px;padding-top:16px;border-top:1px solid #f0f0f0">
      Prices from Kiwi.com · Verify before booking · Auto-runs 8 AM MYT via GitHub Actions
    </p>
  </div>
</div></body></html>"""

NO_DEALS_HTML = """\
<!DOCTYPE html><html>
<body style="font-family:'Helvetica Neue',Arial,sans-serif;background:#f8f8f8;margin:0;padding:20px">
<div style="max-width:600px;margin:0 auto;background:#fff;border-radius:12px;padding:32px;box-shadow:0 2px 12px rgba(0,0,0,.08)">
  <div style="color:#e63946;font-size:12px;letter-spacing:3px;text-transform:uppercase;margin-bottom:8px">✈ Daily Flight Alert</div>
  <h2 style="color:#1a1a2e;margin:0 0 12px">No deals today — keep watching!</h2>
  <p style="color:#666">{today} · Checked all 12 months for PEN→CNX and KUL→CNX.<br>
  No round-trips ≤ RM {limit} (7 nights) found today. We'll check again tomorrow. 🤞</p>
</div></body></html>"""


def build_email(deals: list[dict]) -> tuple[str, str]:
    today = datetime.now().strftime("%d %b %Y")
    if not deals:
        return (f"✈ No CNX deals today ({today})",
                NO_DEALS_HTML.format(today=today, limit=PRICE_LIMIT_MYR))
    rows    = "\n".join(DEAL_ROW.format(**d) for d in deals)
    subject = f"🔥 {len(deals)} Chiang Mai deal(s) under RM{PRICE_LIMIT_MYR} — {today}"
    body    = HTML_TEMPLATE.format(today=today, limit=PRICE_LIMIT_MYR,
                                   count=len(deals), rows=rows)
    return subject, body


def send_email(subject: str, html_body: str):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = GMAIL_USER
    msg["To"]      = ALERT_EMAIL
    msg.attach(MIMEText(html_body, "html"))
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(GMAIL_USER, GMAIL_APP_PASS)
        smtp.sendmail(GMAIL_USER, ALERT_EMAIL, msg.as_string())
    print(f"✅ Email sent: {subject}")


# ── Main ───────────────────────────────────────────────────────────────────
def main():
    windows   = get_monthly_windows()  # 12 monthly windows
    all_deals = []

    for route in ROUTES:
        print(f"\n🔍 Route: {route['from']} → {DESTINATION}")

        for date_from, date_to in windows:
            # Parse month label for logging
            month_label = datetime.strptime(date_from, "%d/%m/%Y").strftime("%b %Y")
            try:
                raw   = search_flights(route["from"], date_from, date_to)
                deals = parse_flights(raw, route["label"])
                if deals:
                    print(f"   {month_label}: {len(deals)} deal(s) found ✓")
                else:
                    print(f"   {month_label}: no deals")
                all_deals.extend(deals)
            except Exception as e:
                print(f"   {month_label}: ⚠️  error — {e}")

    # Deduplicate by (origin, dep_date) and sort by price
    seen = set()
    unique_deals = []
    for d in sorted(all_deals, key=lambda x: x["price"]):
        key = (d["origin"], d["dep_date"])
        if key not in seen:
            seen.add(key)
            unique_deals.append(d)

    print(f"\n📊 Total unique deals under RM{PRICE_LIMIT_MYR}: {len(unique_deals)}")
    subject, body = build_email(unique_deals)
    send_email(subject, body)


if __name__ == "__main__":
    main()
