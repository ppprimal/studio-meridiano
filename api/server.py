"""Backend API del sito Studio Meridiano.

Persistence: SQLite (api/data/richieste.db).
Endpoint:
  GET    /api/health
  POST   /api/contatti
  GET    /api/contatti
  POST   /api/preventivi
  GET    /api/preventivi

Avvio:  source .venv/bin/activate && python api/server.py
        (o da radice: source .venv/bin/activate && python -m api.server) sulla porta 5001.
"""
import os
import sqlite3
from datetime import datetime, timezone

from flask import Flask, request, jsonify
from flask_cors import CORS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, ".."))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
DB_PATH = os.path.join(DATA_DIR, "richieste.db")

app = Flask(__name__)
# CORS aperto: il sito puo' essere aperto come file:// o servito su qualsiasi porta.
CORS(app, resources={r"/api/*": {"origins": "*"}})


def get_conn():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS contatti (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                email TEXT NOT NULL,
                telefono TEXT,
                messaggio TEXT NOT NULL,
                creato_il TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS preventivi (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                email TEXT NOT NULL,
                azienda TEXT,
                servizio TEXT NOT NULL,
                budget TEXT,
                messaggio TEXT NOT NULL,
                creato_il TEXT NOT NULL
            );
            """
        )
        conn.commit()


init_db()


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "servizio": "studio-meridiano-api", "ora": datetime.now(timezone.utc).isoformat()})


@app.post("/api/contatti")
def crea_contatto():
    data = request.get_json(silent=True) or {}
    nome = (data.get("nome") or "").strip()
    email = (data.get("email") or "").strip()
    telefono = (data.get("telefono") or "").strip()
    messaggio = (data.get("messaggio") or "").strip()

    if not nome or not email or not messaggio:
        return jsonify({"errore": "nome, email e messaggio sono obbligatori"}), 400
    if "@" not in email:
        return jsonify({"errore": "email non valida"}), 400

    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO contatti (nome, email, telefono, messaggio, creato_il) VALUES (?, ?, ?, ?, ?)",
            (nome, email, telefono, messaggio, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        nuovo_id = cur.lastrowid

    return jsonify({"esito": "ok", "id": nuovo_id, "tipo": "contatto", "messaggio": "Ricevuto. Ti risponderemo al piu presto."}), 201


@app.get("/api/contatti")
def lista_contatti():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, nome, email, telefono, messaggio, creato_il FROM contatti ORDER BY id DESC"
        ).fetchall()
    return jsonify(
        [
            {
                "id": r["id"],
                "nome": r["nome"],
                "email": r["email"],
                "telefono": r["telefono"],
                "messaggio": r["messaggio"],
                "creato_il": r["creato_il"],
            }
            for r in rows
        ]
    )


@app.post("/api/preventivi")
def crea_preventivo():
    data = request.get_json(silent=True) or {}
    nome = (data.get("nome") or "").strip()
    email = (data.get("email") or "").strip()
    azienda = (data.get("azienda") or "").strip()
    servizio = (data.get("servizio") or "").strip()
    budget = (data.get("budget") or "").strip()
    messaggio = (data.get("messaggio") or "").strip()

    if not nome or not email or not servizio or not messaggio:
        return jsonify({"errore": "nome, email, servizio e messaggio sono obbligatori"}), 400
    if "@" not in email:
        return jsonify({"errore": "email non valida"}), 400

    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO preventivi (nome, email, azienda, servizio, budget, messaggio, creato_il) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (nome, email, azienda, servizio, budget, messaggio, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        nuovo_id = cur.lastrowid

    return jsonify({"esito": "ok", "id": nuovo_id, "tipo": "preventivo", "messaggio": "Richiesta di preventivo ricevuta. La esamineremo entro 24 ore."}), 201


@app.get("/api/preventivi")
def lista_preventivi():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, nome, email, azienda, servizio, budget, messaggio, creato_il FROM preventivi ORDER BY id DESC"
        ).fetchall()
    return jsonify(
        [
            {
                "id": r["id"],
                "nome": r["nome"],
                "email": r["email"],
                "azienda": r["azienda"],
                "servizio": r["servizio"],
                "budget": r["budget"],
                "messaggio": r["messaggio"],
                "creato_il": r["creato_il"],
            }
            for r in rows
        ]
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)
