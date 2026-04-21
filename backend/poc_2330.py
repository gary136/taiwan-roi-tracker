"""
POC: verify full pipeline — GoodInfo top-300 ranking + yfinance ROI for 2330 TSMC.
Run with: python3 poc_2330.py
"""
import requests
import yfinance as yf
import pandas as pd
import re
import time
from datetime import datetime, timedelta, timezone

# ── Helpers ──────────────────────────────────────────────────────────────────

def goodinfo_cookie():
    tz_offset = -480  # UTC+8
    day_val = time.time() / 86400 - tz_offset / 1440
    return f"2.3|43102.1607891414|46435.4941224747|{tz_offset}|{day_val}|{day_val}"

def strip_tags(s):
    return re.sub(r'<[^>]+>', '', s).replace('\xa0', '').strip()

# ── 1. GoodInfo top 300 by market cap ────────────────────────────────────────
print("=== 1. GoodInfo top-300 ranking ===")

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Accept-Language": "zh-TW,zh;q=0.9",
    "Referer": "https://goodinfo.tw/tw/StockList.asp",
})
session.cookies.set("CLIENT_KEY", goodinfo_cookie(), domain="goodinfo.tw")

r = session.get(
    "https://goodinfo.tw/tw/StockList.asp"
    "?STEP=DATA"
    "&MARKET_CAT=%E7%86%B1%E9%96%80%E6%8E%92%E8%A1%8C"
    "&INDUSTRY_CAT=%E5%85%AC%E5%8F%B8%E7%B8%BD%E5%B8%82%E5%80%BC%E6%9C%80%E9%AB%98"
    "%40%40%E5%85%AC%E5%8F%B8%E7%B8%BD%E5%B8%82%E5%80%BC"
    "%40%40%E5%85%AC%E5%8F%B8%E7%B8%BD%E5%B8%82%E5%80%BC%E6%9C%80%E9%AB%98"
    "&SHEET=%E5%85%AC%E5%8F%B8%E5%9F%BA%E6%9C%AC%E8%B3%87%E6%96%99"
    "&RPT_TIME=%E6%9C%80%E6%96%B0%E8%B3%87%E6%96%99"
    "&RANK_RANGE=300",
    timeout=20
)
r.encoding = 'utf-8'

rows = re.findall(r'<tr[^>]*>(.*?)</tr>', r.text, re.DOTALL)
stocks = []
for row in rows:
    cells = [strip_tags(c) for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row, re.DOTALL)]
    # Data rows: first cell is numeric rank, second is 4-digit code
    if len(cells) >= 12 and cells[0].isdigit() and re.match(r'^\d{4,6}[A-Z]?$', cells[1]):
        stocks.append({
            "rank":       int(cells[0]),
            "code":       cells[1],
            "name":       cells[2],
            "market":     cells[3],
            "price":      cells[5],
            "market_cap": cells[11],  # 市值(億)
            "industry":   cells[20] if len(cells) > 20 else "",
        })

print(f"Stocks parsed: {len(stocks)}")
print("Top 5:")
for s in stocks[:5]:
    print(f"  #{s['rank']} {s['code']} {s['name']:10} 市值:{s['market_cap']} 億")

tsmc = next((s for s in stocks if s['code'] == '2330'), None)
print(f"\nTSMC: {tsmc}")
print(f"300th stock: {stocks[299] if len(stocks) >= 300 else 'not enough stocks'}")

# ── 2. TAIEX benchmark ───────────────────────────────────────────────────────
print("\n=== 2. TAIEX benchmark ===")
twii_raw = yf.download("^TWII", period="5y", auto_adjust=True, progress=False)
if isinstance(twii_raw.columns, pd.MultiIndex):
    twii = twii_raw["Close"]["^TWII"].dropna()
else:
    twii = twii_raw["Close"].dropna()

bench_1y = (twii.iloc[-1] - twii.iloc[-252]) / twii.iloc[-252] * 100
bench_5y = (twii.iloc[-1] - twii.iloc[0])   / twii.iloc[0]   * 100
print(f"TAIEX 1Y ROI: {bench_1y:.2f}%")
print(f"TAIEX 5Y ROI: {bench_5y:.2f}%")

# ── 3. yfinance ROI for 2330 ─────────────────────────────────────────────────
print("\n=== 3. yfinance ROI for 2330.TW ===")
ticker_obj = yf.Ticker("2330.TW")
hist = ticker_obj.history(period="5y", auto_adjust=True)
prices = hist["Close"].dropna()

idx_tz = prices.index.tz
now_local = datetime.now(timezone.utc).astimezone(idx_tz)
cutoff_1y = pd.Timestamp(now_local - timedelta(days=365)).tz_convert(idx_tz)
cutoff_5y = pd.Timestamp(now_local - timedelta(days=365 * 5)).tz_convert(idx_tz)

prices_1y = prices[prices.index >= cutoff_1y]
prices_5y = prices[prices.index >= cutoff_5y]

divs = ticker_obj.dividends.copy()
if divs.index.tz is None:
    divs.index = divs.index.tz_localize("UTC")
divs.index = divs.index.tz_convert(idx_tz)
divs_1y = divs[divs.index >= cutoff_1y].sum()
divs_5y = divs[divs.index >= cutoff_5y].sum()

def compute_roi(p, d):
    if len(p) < 2:
        return None
    return (float(p.iloc[-1]) - float(p.iloc[0]) + float(d)) / float(p.iloc[0]) * 100

roi_1y = compute_roi(prices_1y, divs_1y)
roi_5y = compute_roi(prices_5y, divs_5y)
print(f"1Y ROI: {roi_1y:.2f}%")
print(f"5Y ROI: {roi_5y:.2f}%")

# ── 4. Beat-the-market ───────────────────────────────────────────────────────
print("\n=== 4. Beat-the-market (vs TAIEX 5Y) ===")
beats_5y = roi_5y is not None and roi_5y > bench_5y
beats_1y = roi_1y is not None and roi_1y > bench_5y
print(f"5Y ROI {roi_5y:.1f}% > TAIEX 5Y {bench_5y:.1f}%: {'★' if beats_5y else '✗'}")
print(f"1Y ROI {roi_1y:.1f}% > TAIEX 5Y {bench_5y:.1f}%: {'★' if beats_1y else '✗'}")
print(f"Passes Beat-the-Market filter: {'YES' if (beats_5y or beats_1y) else 'NO'}")

print("\n=== POC complete — pipeline verified ===")
