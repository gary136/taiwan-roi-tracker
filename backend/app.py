import os
import re
import time
import threading
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests
import yfinance as yf
from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS
from sqlalchemy import create_engine, Column, Integer, Float, String, DateTime, ForeignKey, text
from sqlalchemy.orm import DeclarativeBase, Session

load_dotenv()

app = Flask(__name__)
CORS(app, origins=[
    "http://localhost:3000",
    os.getenv("FRONTEND_URL", ""),
])

# ── Database ──────────────────────────────────────────────────────────────────

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///data/taiwan_roi.db")

# SQLite needs check_same_thread=False; ignored by PostgreSQL
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)


class Base(DeclarativeBase):
    pass


class Snapshot(Base):
    __tablename__ = "snapshots"
    id          = Column(Integer, primary_key=True)
    captured_at = Column(DateTime(timezone=True), nullable=False)
    benchmark_1y = Column(Float, nullable=False)
    benchmark_5y = Column(Float, nullable=False)


class StockData(Base):
    __tablename__ = "stock_data"
    id              = Column(Integer, primary_key=True)
    snapshot_id     = Column(Integer, ForeignKey("snapshots.id"), nullable=False)
    code            = Column(String(10), nullable=False)
    name            = Column(String(100), nullable=False)
    market_cap      = Column(Float, nullable=True)   # 億 TWD
    market_cap_rank = Column(Integer, nullable=False)
    roi_1y          = Column(Float, nullable=True)   # NULL if listed < 1yr
    roi_5y          = Column(Float, nullable=True)   # NULL if listed < 5yr
    industry        = Column(String(50), nullable=True)


Base.metadata.create_all(engine)

# ── Fetch helpers ─────────────────────────────────────────────────────────────

def _goodinfo_cookie():
    tz_offset = -480  # UTC+8
    day_val = time.time() / 86400 - tz_offset / 1440
    return f"2.3|43102.1607891414|46435.4941224747|{tz_offset}|{day_val}|{day_val}"


def _strip_tags(s):
    return re.sub(r'<[^>]+>', '', s).replace('\xa0', '').strip()


def _fetch_goodinfo_top300():
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Accept-Language": "zh-TW,zh;q=0.9",
        "Referer": "https://goodinfo.tw/tw/StockList.asp",
    })
    session.cookies.set("CLIENT_KEY", _goodinfo_cookie(), domain="goodinfo.tw")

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
        timeout=30,
    )
    r.encoding = 'utf-8'

    stocks = []
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', r.text, re.DOTALL):
        cells = [_strip_tags(c) for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row, re.DOTALL)]
        if len(cells) >= 12 and cells[0].isdigit() and re.match(r'^\d{4,6}[A-Z]?$', cells[1]):
            try:
                market_cap = float(cells[11].replace(',', ''))
            except ValueError:
                market_cap = None
            stocks.append({
                "rank":       int(cells[0]),
                "code":       cells[1],
                "name":       cells[2],
                "market_cap": market_cap,
                "industry":   cells[20] if len(cells) > 20 else "",
            })
    return stocks


def _compute_roi(prices, divs_sum):
    if prices is None or len(prices) < 2:
        return None
    return (float(prices.iloc[-1]) - float(prices.iloc[0]) + float(divs_sum)) / float(prices.iloc[0]) * 100


def _stock_roi(ticker_str, now_utc):
    try:
        obj = yf.Ticker(ticker_str)
        hist = obj.history(period="5y", auto_adjust=True)
        if hist.empty:
            return None, None
        prices = hist["Close"].dropna()
        if len(prices) < 2:
            return None, None

        # Use the prices index's own timezone for all comparisons
        p_tz = prices.index.tz
        cutoff_1y = pd.Timestamp(now_utc - timedelta(days=365)).tz_convert(p_tz)
        cutoff_5y = pd.Timestamp(now_utc - timedelta(days=365 * 5)).tz_convert(p_tz)

        divs = obj.dividends.copy()
        if divs.index.tz is None:
            divs.index = divs.index.tz_localize("UTC")
        divs.index = divs.index.tz_convert(p_tz)

        p1y = prices[prices.index >= cutoff_1y]
        p5y = prices[prices.index >= cutoff_5y]
        d1y = divs[divs.index >= cutoff_1y].sum()
        d5y = divs[divs.index >= cutoff_5y].sum()

        return _compute_roi(p1y, d1y), _compute_roi(p5y, d5y)
    except Exception:
        return None, None


# ── Fetch job ─────────────────────────────────────────────────────────────────

_fetch_lock = threading.Lock()
_fetch_running = False


def fetch_and_store():
    app.logger.info("fetch_and_store: starting")

    # 1. GoodInfo top 300
    stocks = _fetch_goodinfo_top300()
    app.logger.info(f"fetch_and_store: got {len(stocks)} stocks from GoodInfo")

    # 2. TAIEX benchmark
    twii_raw = yf.download("^TWII", period="5y", auto_adjust=True, progress=False)
    if isinstance(twii_raw.columns, pd.MultiIndex):
        twii = twii_raw["Close"]["^TWII"].dropna()
    else:
        twii = twii_raw["Close"].dropna()

    bench_1y = float((twii.iloc[-1] - twii.iloc[-252]) / twii.iloc[-252] * 100)
    bench_5y = float((twii.iloc[-1] - twii.iloc[0])   / twii.iloc[0]   * 100)
    app.logger.info(f"fetch_and_store: TAIEX 1Y={bench_1y:.2f}% 5Y={bench_5y:.2f}%")

    now_utc = datetime.now(timezone.utc)

    # 3. Per-stock ROI (individual calls — batch download has multi-level column issues)
    stock_rows = []
    for i, s in enumerate(stocks):
        ticker_str = s["code"] + ".TW"
        roi_1y, roi_5y = _stock_roi(ticker_str, now_utc)
        stock_rows.append(StockData(
            code=s["code"],
            name=s["name"],
            market_cap=s["market_cap"],
            market_cap_rank=s["rank"],
            roi_1y=roi_1y,
            roi_5y=roi_5y,
            industry=s["industry"],
        ))
        if (i + 1) % 50 == 0:
            app.logger.info(f"fetch_and_store: processed {i+1}/{len(stocks)} stocks")

    # 4. Insert snapshot + stock rows in one transaction
    with Session(engine) as session:
        snap = Snapshot(
            captured_at=datetime.now(timezone.utc),
            benchmark_1y=bench_1y,
            benchmark_5y=bench_5y,
        )
        session.add(snap)
        session.flush()
        for row in stock_rows:
            row.snapshot_id = snap.id
        session.add_all(stock_rows)
        session.commit()

    app.logger.info(f"fetch_and_store: committed snapshot id={snap.id} with {len(stock_rows)} stocks")


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/api/status")
def status():
    try:
        with Session(engine) as session:
            snap = session.query(Snapshot).order_by(Snapshot.captured_at.desc()).first()
            if not snap:
                return jsonify({"has_data": False, "captured_at": None, "stock_count": 0})

            count = session.query(StockData).filter_by(snapshot_id=snap.id).count()
            return jsonify({
                "has_data":    True,
                "captured_at": snap.captured_at.isoformat(),
                "stock_count": count,
                "benchmark_1y": snap.benchmark_1y,
                "benchmark_5y": snap.benchmark_5y,
            })
    except Exception as e:
        app.logger.exception("status error")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/data")
def data():
    try:
        with Session(engine) as session:
            snap = session.query(Snapshot).order_by(Snapshot.captured_at.desc()).first()
            if not snap:
                return jsonify({
                    "benchmark": None,
                    "stocks": [],
                    "captured_at": None,
                })

            stocks = (
                session.query(StockData)
                .filter_by(snapshot_id=snap.id)
                .order_by(StockData.market_cap_rank)
                .all()
            )

            return jsonify({
                "benchmark": {
                    "roi_1y": snap.benchmark_1y,
                    "roi_5y": snap.benchmark_5y,
                },
                "captured_at": snap.captured_at.isoformat(),
                "stocks": [
                    {
                        "rank":       s.market_cap_rank,
                        "code":       s.code,
                        "name":       s.name,
                        "market_cap": s.market_cap,
                        "roi_1y":     s.roi_1y,
                        "roi_5y":     s.roi_5y,
                        "industry":   s.industry,
                    }
                    for s in stocks
                ],
            })
    except Exception as e:
        app.logger.exception("data error")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/refresh", methods=["POST"])
def refresh():
    global _fetch_running
    with _fetch_lock:
        if _fetch_running:
            return jsonify({"status": "already_running", "message": "Fetch already in progress"})
        _fetch_running = True

    def run():
        global _fetch_running
        try:
            fetch_and_store()
        except Exception:
            app.logger.exception("fetch_and_store failed")
        finally:
            with _fetch_lock:
                _fetch_running = False

    threading.Thread(target=run, daemon=True).start()
    return jsonify({"status": "started", "message": "Data fetch started in background"})


if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    app.run(host="0.0.0.0", port=5001, debug=True)
