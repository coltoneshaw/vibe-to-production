"""Fleet readiness dashboard, brought up to the production standard in AGENTS.md."""
import json
import logging
import os
import signal
import sys
import time

import psycopg
from psycopg.rows import dict_row
from flask import Flask, g, jsonify, render_template, request

import checks
from seed import SHIPS, SHORTAGES

APP_VERSION = os.environ.get("APP_VERSION", "dev")
SHOW_AT_RISK = os.environ.get("SHOW_AT_RISK", "false").lower() == "true"
MIGRATIONS_DIR = os.path.join(os.path.dirname(__file__), "migrations")


class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "level": record.levelname, "msg": record.getMessage()}
        entry.update(getattr(record, "extra", {}))
        return json.dumps(entry)


handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
log = logging.getLogger("fleet")
log.addHandler(handler)
log.setLevel(os.environ.get("LOG_LEVEL", "INFO"))


def conninfo():
    # Every value comes from the environment; the password is injected from a Secret at runtime.
    return psycopg.conninfo.make_conninfo(
        host=os.environ["DB_HOST"],
        port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        connect_timeout=3,
    )


def get_db():
    if "db" not in g:
        g.db = psycopg.connect(conninfo(), row_factory=dict_row)
    return g.db


def migrate():
    """Apply versioned migrations in order, once each."""
    with psycopg.connect(conninfo(), autocommit=True) as conn:
        conn.execute("SELECT pg_advisory_lock(4242)")
        conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version TEXT PRIMARY KEY, applied_at TIMESTAMPTZ DEFAULT now())")
        done = {r[0] for r in conn.execute("SELECT version FROM schema_migrations")}
        for name in sorted(os.listdir(MIGRATIONS_DIR)):
            if name.endswith(".sql") and name not in done:
                with open(os.path.join(MIGRATIONS_DIR, name)) as f:
                    conn.execute(f.read())
                conn.execute("INSERT INTO schema_migrations (version) VALUES (%s)", (name,))
                log.info("migration applied", extra={"extra": {"migration": name}})
        if conn.execute("SELECT COUNT(*) FROM ships").fetchone()[0] == 0:
            with conn.cursor() as cur:
                cur.executemany("INSERT INTO ships (name, ship_class, status, readiness) VALUES (%s,%s,%s,%s)", SHIPS)
                cur.executemany("INSERT INTO shortages (ship, part, system, days_open) VALUES (%s,%s,%s,%s)", SHORTAGES)
            log.info("seeded synthetic data")
        conn.execute("SELECT pg_advisory_unlock(4242)")


def create_app():
    app = Flask(__name__)

    @app.teardown_appcontext
    def close_db(_exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @app.after_request
    def headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'"
        resp.headers["Referrer-Policy"] = "no-referrer"
        log.info("request", extra={"extra": {"method": request.method, "path": request.path, "status": resp.status_code}})
        return resp

    def load():
        db = get_db()
        ships = db.execute("SELECT name, ship_class, status, readiness FROM ships ORDER BY readiness DESC").fetchall()
        shortages = db.execute("SELECT ship, part, system, days_open FROM shortages ORDER BY days_open DESC").fetchall()
        return ships, shortages

    @app.get("/")
    def index():
        ships, shortages = load()
        avg = round(sum(s["readiness"] for s in ships) / len(ships)) if ships else 0
        fmc = sum(1 for s in ships if s["status"] == "FMC")
        at_risk = [s for s in ships if s["readiness"] < 70] if SHOW_AT_RISK else []
        ver = get_db().execute("SHOW server_version").fetchone()["server_version"].split()[0]
        app_rows, platform_rows = checks.collect(f"PostgreSQL {ver}, connected", True, True)
        return render_template("index.html", ships=ships, shortages=shortages, avg=avg, fmc=fmc,
                               at_risk=at_risk, version=APP_VERSION, where=checks.where_label(APP_VERSION), cluster="KUBERNETES_SERVICE_HOST" in os.environ,
                               checks=[("Built to the production standard", app_rows), ("Where it runs", platform_rows)],
                               footer="Served by pod " + os.environ.get("HOSTNAME", "local"))

    @app.get("/api/ships")
    def api_ships():
        ships, _ = load()
        return jsonify(ships)

    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}

    @app.get("/readyz")
    def readyz():
        try:
            get_db().execute("SELECT 1")
            return {"status": "ready"}
        except psycopg.Error:
            log.warning("database not ready")
            return {"status": "database unavailable"}, 503

    return app


def _graceful(_signum, _frame):
    log.info("shutdown signal received")
    sys.exit(0)


signal.signal(signal.SIGTERM, _graceful)
app = create_app()
