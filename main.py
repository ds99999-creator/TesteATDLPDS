from flask import Flask, render_template, request, jsonify, g, Response
import sqlite3
from datetime import datetime
import os

app = Flask(__name__)

DB_NAME = "database.db"
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "1234")


# ---------------- DB ----------------
def get_db():
    db = getattr(g, "_db", None)
    if db is None:
        db = g._db = sqlite3.connect(DB_NAME)
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_db(exception):
    db = getattr(g, "_db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            satisfacao TEXT NOT NULL,
            data TEXT NOT NULL,
            hora TEXT NOT NULL,
            dia_semana TEXT NOT NULL
        );
    """)
    db.commit()


@app.before_request
def before_request():
    init_db()


# -------- Helpers --------
DOW_PT = {
    "Monday": "Segunda-feira",
    "Tuesday": "Terça-feira",
    "Wednesday": "Quarta-feira",
    "Thursday": "Quinta-feira",
    "Friday": "Sexta-feira",
    "Saturday": "Sábado",
    "Sunday": "Domingo",
}


def _check_admin_pw() -> str | None:
    """Devolve a password (pw) se estiver correta, senão None."""
    pw = request.args.get("pw", "")
    if pw == ADMIN_PASSWORD:
        return pw
    return None


def _fetch_rows_for_export():
    db = get_db()
    data_filtro = request.args.get("data")

    if data_filtro:
        rows = db.execute(
            "SELECT * FROM feedback WHERE data = ? ORDER BY id ASC",
            (data_filtro, )).fetchall()
    else:
        rows = db.execute("SELECT * FROM feedback ORDER BY id ASC").fetchall()

    return rows, data_filtro


def _fetch_rows_for_admin(data_filtro: str | None):
    db = get_db()
    if data_filtro:
        rows = db.execute(
            "SELECT * FROM feedback WHERE data = ? ORDER BY data DESC, hora DESC",
            (data_filtro, )).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM feedback ORDER BY data DESC, hora DESC").fetchall()

    return [dict(r) for r in rows]


def _fetch_daily_totals():
    db = get_db()
    daily = db.execute("""
        SELECT data, COUNT(*) AS total
        FROM feedback
        GROUP BY data
        ORDER BY data ASC
    """).fetchall()
    return [dict(d) for d in daily]


# ---------------- Public ----------------
@app.route("/")
def index():
    return render_template("index.html", page_css="index.css")


@app.route("/enviar", methods=["POST"])
def enviar():
    payload = request.get_json(silent=True) or {}
    satisfacao = payload.get("satisfacao")

    if not satisfacao:
        return jsonify({"ok": False, "erro": "satisfacao em falta"}), 400

    agora = datetime.now()
    data_str = agora.strftime("%Y-%m-%d")
    hora_str = agora.strftime("%H:%M:%S")
    dia_semana_pt = DOW_PT.get(agora.strftime("%A"), agora.strftime("%A"))

    db = get_db()
    db.execute(
        "INSERT INTO feedback (satisfacao, data, hora, dia_semana) VALUES (?, ?, ?, ?)",
        (satisfacao, data_str, hora_str, dia_semana_pt))
    db.commit()

    return jsonify({"ok": True})


# ---------------- Admin Login page (apenas visual) ----------------
@app.route("/admin_login")
def admin_login():
    # esta página apenas mostra o formulário que envia pw para /admin_2026
    return render_template("admin_login.html", erro=None, page_css="admin.css")


# ---------------- Admin (protegido por pw na URL) ----------------
@app.route("/admin_2026")
def admin():
    pw = _check_admin_pw()
    if not pw:
        return render_template("admin_login.html",
                               erro=None,
                               page_css="admin.css")

    data_filtro = request.args.get("data")
    now_date = datetime.now().strftime("%Y-%m-%d")

    rows = _fetch_rows_for_admin(data_filtro)
    daily = _fetch_daily_totals()

    return render_template("admin.html",
                           rows=rows,
                           data_filtro=data_filtro,
                           now_date=now_date,
                           daily=daily,
                           pw=pw,
                           page_css="admin.css")


# ---------------- Export (protegido por pw na URL) ----------------
@app.route("/export/csv")
def export_csv():
    pw = _check_admin_pw()
    if not pw:
        return render_template("admin_login.html",
                               erro="Sem acesso.",
                               page_css="admin.css")

    rows, data_filtro = _fetch_rows_for_export()

    lines = ["id,satisfacao,data,hora,dia_semana"]
    for r in rows:
        lines.append(
            f'{r["id"]},{r["satisfacao"]},{r["data"]},{r["hora"]},{r["dia_semana"]}'
        )

    filename = "feedback.csv" if not data_filtro else f"feedback_{data_filtro}.csv"
    return Response(
        "\n".join(lines),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"})


@app.route("/export/txt")
def export_txt():
    pw = _check_admin_pw()
    if not pw:
        return render_template("admin_login.html",
                               erro="Sem acesso.",
                               page_css="admin.css")

    rows, data_filtro = _fetch_rows_for_export()

    lines = []
    for r in rows:
        lines.append(
            f'#{r["id"]} | {r["satisfacao"]} | {r["data"]} {r["hora"]} | {r["dia_semana"]}'
        )

    filename = "feedback.txt" if not data_filtro else f"feedback_{data_filtro}.txt"
    return Response(
        "\n".join(lines),
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment; filename={filename}"})


# ---------------- Run (Replit) ----------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
