"""
Flight Price Alert: PEN/KUL → CNX (Chiang Mai)
Uses SerpAPI Google Flights (free tier: 100 searches/month).

Strategy: Run WEEKLY. Check the 1st of each of the next 12 months
as sample departure dates → 12 months × 2 routes = 24 calls/run
× 4 runs/month = 96 calls/month  ✅  within free tier.
"""

import os
import smtplib
import json
import urllib.request
import urllib.parse
import time
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

# ── Configuration ──────────────────────────────────────────────────────────
SERPAPI_KEY    = os.environ["SERPAPI_KEY"]
GMAIL_USER     = os.environ["GMAIL_USER"]
GMAIL_APP_PASS = os.environ["GMAIL_APP_PASS"]
ALERT_EMAIL    = os.environ["ALERT_EMAIL"]

PRICE_LIMIT_MYR = 500
TRIP_NIGHTS     = 7
CURRENCY        = "MYR"
DESTINATION     = "CNX"   # Chiang Mai

ROUTES = [
    {"from": "PEN", "label": "Penang"},
    {"from": "KUL", "label": "Kuala Lumpur"},
]


# ── Generate sample departure dates ───────────────────────────────────────
def get_sample_dates() -> list[tuple[str, str]]:
    """
    Returns 12 (outbound_date, return_date) pairs.
    One per month for the next 12 months, using the 1st as departure.
    SerpAPI requires specific dates (no date ranges).

    Why 1st of each month?
    - Covers all 12 months reliably
    - AirAsia promos often apply across a whole month
    - Keeps total calls at 24/run × 4 weeks = 96/month (within free tier)
    """
    dates = []
    today = datetime.now()

    for i in range(12):
        month = (today.month - 1 + i) % 12 + 1
        year  = today.year + (today.month - 1 + i) // 12

        # Use the 15th as a mid-month representative date
        # (more likely to have good fares than public holidays on the 1st)
        day = 15
        outbound = datetime(year, month, day)

        # Skip dates in the past
        if outbound < today:
            outbound = today + timedelta(days=3)

        return_d = outbound + timedelta(days=TRIP_NIGHTS)
        dates.append((
            outbound.strftime("%Y-%m-%d"),
            return_d.strftime("%Y-%m-%d"),
        ))

    return dates


# ── SerpAPI Google Flights search ─────────────────────────────────────────
def search_flights(origin: str, outbound_date: str, return_date: str) -> dict:
    """Single API call for one specific date pair."""
    params = {
        "engine":         "google_flights",
        "departure_id":   origin,
        "arrival_id":     DESTINATION,
        "outbound_date":  outbound_date,
        "return_date":    return_date,
        "currency":       CURRENCY,
        "type":           "1",          # 1 = round trip
        "sort_by":        "2",          # 2 = sort by price
        "api_key":        SERPAPI_KEY,
    }
    url = "https://serpapi.com/search?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def parse_cheapest(data: dict, origin_label: str,
                   outbound_date: str, return_date: str) -> dict | None:
    """Extract the cheapest qualifying flight from a SerpAPI response."""
    all_flights = (
        data.get("best_flights", []) +
        data.get("other_flights", [])
    )
    if not all_flights:
        return None

    # Sort by price ascending
    all_flights.sort(key=lambda f: f.get("price", 9999))
    cheapest = all_flights[0]
    price = cheapest.get("price", 9999)

    if price > PRICE_LIMIT_MYR:
        return None

    # Extract airline(s)
    legs = cheapest.get("flights", [])
    airlines = list({leg.get("airline", "") for leg in legs})

    # Google Flights link for booking
    booking_url = data.get("search_metadata", {}).get(
        "google_flights_url", "https://flights.google.com"
    )

    return {
        "origin":    origin_label,
        "dep_date":  outbound_date,
        "ret_date":  return_date,
        "airline":   " / ".join(sorted(airlines)),
        "price":     price,
        "url":       booking_url,
    }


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
    <div style="color:#e63946;font-size:12px;letter-spacing:3px;text-transform:uppercase;margin-bottom:6px">✈ Weekly Flight Alert</div>
    <h1 style="color:#fff;margin:0;font-size:24px">Chiang Mai Deals Found!</h1>
    <div style="color:#aaa;font-size:13px;margin-top:6px">{today} · Round-trip ≤ RM {limit} · 7 nights · Data from Google Flights</div>
  </div>
  <div style="padding:24px 32px">
    <p style="color:#555;margin:0 0 20px">🎉 Found <strong>{count} deal(s)</strong> across PEN and KUL routes for the next 12 months.</p>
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
      Prices from Google Flights via SerpAPI · Checking the 15th of each month as sample dates · Verify before booking<br>
      Auto-runs every Monday 8:00 AM MYT via GitHub Actions
    </p>
  </div>
</div></body></html>"""

NO_DEALS_HTML = """\
<!DOCTYPE html><html>
<body style="font-family:'Helvetica Neue',Arial,sans-serif;background:#f8f8f8;margin:0;padding:20px">
<div style="max-width:600px;margin:0 auto;background:#fff;border-radius:12px;padding:32px;box-shadow:0 2px 12px rgba(0,0,0,.08)">
  <div style="color:#e63946;font-size:12px;letter-spacing:3px;text-transform:uppercase;margin-bottom:8px">✈ Weekly Flight Alert</div>
  <h2 style="color:#1a1a2e;margin:0 0 12px">No deals this week — keep watching!</h2>
  <p style="color:#666">{today} · Checked 12 months for PEN→CNX and KUL→CNX.<br>
  No round-trips ≤ RM {limit} (7 nights) found. Next check: Monday. 🤞</p>
</div></body></html>"""


def build_email(deals: list[dict]) -> tuple[str, str]:
    today = datetime.now().strftime("%d %b %Y")
    if not deals:
        return (f"✈ No CNX deals this week ({today})",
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
    sample_dates = get_sample_dates()   # 12 date pairs
    all_deals    = []

    for route in ROUTES:
        print(f"\n🔍 Route: {route['from']} → {DESTINATION}")

        for outbound, return_d in sample_dates:
            print(f"   {outbound} → {return_d} ...", end=" ", flush=True)
            try:
                data  = search_flights(route["from"], outbound, return_d)
                deal  = parse_cheapest(data, route["label"], outbound, return_d)
                if deal:
                    print(f"RM {deal['price']} ✓")
                    all_deals.append(deal)
                else:
                    # Show cheapest found even if above threshold
                    all_f = data.get("best_flights", []) + data.get("other_flights", [])
                    if all_f:
                        cheapest_price = min(f.get("price", 9999) for f in all_f)
                        print(f"cheapest RM {cheapest_price} (above limit)")
                    else:
                        print("no results")
            except Exception as e:
                print(f"error — {e}")

            time.sleep(2)   # be polite to the API, avoid rate limiting

    all_deals.sort(key=lambda x: x["price"])
    print(f"\n📊 Deals under RM{PRICE_LIMIT_MYR}: {len(all_deals)}")
    subject, body = build_email(all_deals)
    send_email(subject, body)


if __name__ == "__main__":
    main()
