import sqlite3
from flask import Flask, render_template, request, Response
from config import API_KEY, ADMIN_USER, ADMIN_PASSWORD
from seed import SHIPS, SHORTAGES
import checks

app = Flask(__name__)
DB = "fleet.db"


def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def setup():
    conn = db()
    conn.execute("CREATE TABLE IF NOT EXISTS ships (name TEXT, ship_class TEXT, status TEXT, readiness INTEGER)")
    conn.execute("CREATE TABLE IF NOT EXISTS shortages (ship TEXT, part TEXT, system TEXT, days_open INTEGER)")
    if conn.execute("SELECT COUNT(*) FROM ships").fetchone()[0] == 0:
        conn.executemany("INSERT INTO ships VALUES (?,?,?,?)", SHIPS)
        conn.executemany("INSERT INTO shortages VALUES (?,?,?,?)", SHORTAGES)
    conn.commit()


@app.route("/")
def index():
    auth = request.authorization
    if not auth or auth.username != ADMIN_USER or auth.password != ADMIN_PASSWORD:
        return Response("Login required", 401, {"WWW-Authenticate": 'Basic realm="fleet"'})
    conn = db()
    ships = conn.execute("SELECT * FROM ships ORDER BY readiness DESC").fetchall()
    shortages = conn.execute("SELECT * FROM shortages ORDER BY days_open DESC").fetchall()
    avg = round(sum(s["readiness"] for s in ships) / len(ships))
    fmc = sum(1 for s in ships if s["status"] == "FMC")
    app_rows, platform_rows = checks.collect("SQLite file on local disk", False, False)
    return render_template("index.html", ships=ships, shortages=shortages, avg=avg, fmc=fmc,
                           checks=[("Built to the production standard", app_rows), ("Where it runs", platform_rows)],
                           at_risk=[], version="demo", where=checks.where_label("demo"), cluster=False, footer="API key: " + API_KEY[:8] + "...")


if __name__ == "__main__":
    setup()
    app.run(host="0.0.0.0", port=5000, debug=True)
