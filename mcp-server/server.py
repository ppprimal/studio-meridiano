"""Server MCP dello Studio Meridiano.

Espone le funzioni del sito come tool MCP reali sullo stesso persistence layer
(SQLite) usato dall'API, cosi' i dati inviati via form, via API e via MCP
convergono in un unico archivio.

Protocollo: MCP stdio JSON-RPC 2.0 (una riga JSON per messaggio su stdin/stdout).
I log vanno su stderr per non inquinare il canale protocollo.

Avvio:  source .venv/bin/activate && python mcp-server/server.py
"""
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, ".."))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
DB_PATH = os.path.join(DATA_DIR, "richieste.db")


def log(msg):
    print(f"[mcp] {msg}", file=sys.stderr, flush=True)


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


TOOLS = [
    {
        "name": "invia_contatto",
        "description": "Invia un messaggio di contatto (form Contatti) e lo persiste.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "nome": {"type": "string", "description": "Nome del mittente"},
                "email": {"type": "string", "description": "Email del mittente"},
                "telefono": {"type": "string", "description": "Telefono (opzionale)"},
                "messaggio": {"type": "string", "description": "Testo del messaggio"},
            },
            "required": ["nome", "email", "messaggio"],
        },
    },
    {
        "name": "invia_preventivo",
        "description": "Invia una richiesta di preventivo (form Preventivo) e la persiste.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "nome": {"type": "string", "description": "Nome del richiedente"},
                "email": {"type": "string", "description": "Email del richiedente"},
                "azienda": {"type": "string", "description": "Azienda (opzionale)"},
                "servizio": {"type": "string", "description": "Servizio richiesto"},
                "budget": {"type": "string", "description": "Budget indicativo (opzionale)"},
                "messaggio": {"type": "string", "description": "Note aggiuntive"},
            },
            "required": ["nome", "email", "servizio", "messaggio"],
        },
    },
    {
        "name": "lista_contatti",
        "description": "Restituisce la lista dei messaggi di contatto ricevuti.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "lista_preventivi",
        "description": "Restituisce la lista delle richieste di preventivo ricevute.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "stato_salute",
        "description": "Restituisce lo stato del server MCP e del database.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
]


def _rows_contatti():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, nome, email, telefono, messaggio, creato_il FROM contatti ORDER BY id DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def _rows_preventivi():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, nome, email, azienda, servizio, budget, messaggio, creato_il FROM preventivi ORDER BY id DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def handle_tools_call(name, arguments):
    if name == "invia_contatto":
        nome = (arguments.get("nome") or "").strip()
        email = (arguments.get("email") or "").strip()
        telefono = (arguments.get("telefono") or "").strip()
        messaggio = (arguments.get("messaggio") or "").strip()
        if not nome or not email or not messaggio:
            return {"ok": False, "errore": "nome, email e messaggio sono obbligatori"}
        if "@" not in email:
            return {"ok": False, "errore": "email non valida"}
        with get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO contatti (nome, email, telefono, messaggio, creato_il) VALUES (?, ?, ?, ?, ?)",
                (nome, email, telefono, messaggio, datetime.now(timezone.utc).isoformat()),
            )
            conn.commit()
            nuovo_id = cur.lastrowid
        return {
            "ok": True,
            "id": nuovo_id,
            "tipo": "contatto",
            "messaggio": "Ricevuto. Ti risponderemo al piu presto.",
        }

    if name == "invia_preventivo":
        nome = (arguments.get("nome") or "").strip()
        email = (arguments.get("email") or "").strip()
        azienda = (arguments.get("azienda") or "").strip()
        servizio = (arguments.get("servizio") or "").strip()
        budget = (arguments.get("budget") or "").strip()
        messaggio = (arguments.get("messaggio") or "").strip()
        if not nome or not email or not servizio or not messaggio:
            return {"ok": False, "errore": "nome, email, servizio e messaggio sono obbligatori"}
        if "@" not in email:
            return {"ok": False, "errore": "email non valida"}
        with get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO preventivi (nome, email, azienda, servizio, budget, messaggio, creato_il) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (nome, email, azienda, servizio, budget, messaggio, datetime.now(timezone.utc).isoformat()),
            )
            conn.commit()
            nuovo_id = cur.lastrowid
        return {
            "ok": True,
            "id": nuovo_id,
            "tipo": "preventivo",
            "messaggio": "Richiesta di preventivo ricevuta. La esamineremo entro 24 ore.",
        }

    if name == "lista_contatti":
        return {"ok": True, "contatti": _rows_contatti()}

    if name == "lista_preventivi":
        return {"ok": True, "preventivi": _rows_preventivi()}

    if name == "stato_salute":
        n_contatti = len(_rows_contatti())
        n_preventivi = len(_rows_preventivi())
        return {
            "ok": True,
            "servizio": "studio-meridiano-mcp",
            "protocollo": "MCP stdio JSON-RPC 2.0",
            "database": DB_PATH,
            "contatti": n_contatti,
            "preventivi": n_preventivi,
            "ora": datetime.now(timezone.utc).isoformat(),
        }

    return {"ok": False, "errore": f"tool sconosciuta: {name}"}


def handle_initialize(params):
    return {
        "protocolVersion": "2024-11-05",
        "capabilities": {"tools": {}},
        "serverInfo": {"name": "studio-meridiano-mcp", "version": "1.0.0"},
    }


def handle_tools_list():
    return {"tools": TOOLS}


def process(line):
    try:
        msg = json.loads(line)
    except json.JSONDecodeError:
        return None
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return None
    msg_id = msg.get("id")
    method = msg.get("method")
    params = msg.get("params") or {}

    if method == "initialize":
        result = handle_initialize(params)
    elif method == "initialized":
        return None  # notifica, nessuna risposta
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = handle_tools_list()
    elif method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        result = {"content": [{"type": "text", "text": json.dumps(handle_tools_call(name, arguments), ensure_ascii=False)}]}
    else:
        if msg_id is not None:
            return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": "Method not found"}}
        return None

    if msg_id is not None:
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}
    return None


def main():
    log("server MCP avviato in attesa su stdin")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        resp = process(line)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
