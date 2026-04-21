import os
import threading
from datetime import datetime, timezone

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

# ── Fetch job placeholder (Phase 3) ──────────────────────────────────────────

_fetch_lock = threading.Lock()
_fetch_running = False


def fetch_and_store():
    # Implemented in Phase 3
    pass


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
