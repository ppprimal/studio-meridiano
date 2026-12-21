"""Client eseguibile dello Studio Meridiano.

Chiama davvero:
  - l'API REST (health, invio contatti/preventivi, liste)
  - i tool MCP del server mcp-server/server.py (via stdio JSON-RPC)

Stampa l'esito di ogni chiamata a standard output.

Avvio:  source .venv/bin/activate && python client/main.py
        opzionali:  --api-url http://127.0.0.1:5000
"""
import argparse
import json
import subprocess
import sys
import time

import requests

API_URL_DEFAULT = "http://127.0.0.1:5001"
MCP_SERVER = os_mcp_server = None  # placeholder, sistemato sotto

import os  # noqa: E402

MCP_SERVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mcp-server", "server.py")
MCP_SERVER = os.path.abspath(MCP_SERVER)


class McpClient:
    """Client minimale MCP stdio JSON-RPC."""

    def __init__(self, server_path):
        self.proc = subprocess.Popen(
            [sys.executable, server_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )

    def _send(self, payload):
        self.proc.stdin.write(json.dumps(payload) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("MCP server ha chiuso stdout")
        return json.loads(line)

    def initialize(self):
        return self._send({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "studio-meridiano-client", "version": "1.0.0"}},
        })

    def tools_list(self):
        return self._send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})

    def tools_call(self, name, arguments):
        return self._send({
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        })

    def close(self):
        try:
            self.proc.stdin.close()
        except Exception:
            pass
        try:
            self.proc.terminate()
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()


def req(method, path, payload=None, api_url=API_URL_DEFAULT):
    url = api_url.rstrip("/") + path
    if method == "GET":
        r = requests.get(url, timeout=10)
    else:
        r = requests.post(url, json=payload, timeout=10, headers={"Content-Type": "application/json"})
    try:
        body = r.json()
    except Exception:
        body = r.text
    return r.status_code, body


def stampa(titolo, status, body):
    print(f"\n### {titolo}")
    print(f"HTTP/status: {status}")
    print(json.dumps(body, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description="Client Studio Meridiano (API + MCP)")
    parser.add_argument("--api-url", default=API_URL_DEFAULT, help="URL base dell'API")
    args = parser.parse_args()

    print("=" * 60)
    print("CLIENT STUDIO MERIDIANO - test end-to-end API + MCP")
    print("=" * 60)

    # --- 1. Health API ---
    status, body = req("GET", "/api/health", api_url=args.api_url)
    stampa("GET /api/health", status, body)
    assert status == 200 and body.get("status") == "ok", "health fallita"

    # --- 2. POST contatto via API ---
    contatto = {
        "nome": "Laura Bianchi",
        "email": "laura.bianchi@esempio.it",
        "telefono": "+39 02 1234567",
        "messaggio": "Vorrei fissare una consulenza strategica per il prossimo trimestre.",
    }
    status, body = req("POST", "/api/contatti", contatto, api_url=args.api_url)
    stampa("POST /api/contatti (API)", status, body)
    assert status == 201 and body.get("esito") == "ok", "invio contatto API fallito"
    contatto_id = body["id"]

    # --- 3. GET contatti via API ---
    status, body = req("GET", "/api/contatti", api_url=args.api_url)
    stampa("GET /api/contatti (API)", status, body)
    assert status == 200 and any(c["id"] == contatto_id for c in body), "contatto non trovato in lista API"

    # --- 4. MCP server ---
    mcp = McpClient(MCP_SERVER)
    init_resp = mcp.initialize()
    print("\n### MCP initialize")
    print(json.dumps(init_resp, ensure_ascii=False, indent=2))
    assert "result" in init_resp and init_resp["result"].get("serverInfo", {}).get("name") == "studio-meridiano-mcp"

    tools_resp = mcp.tools_list()
    print("\n### MCP tools/list")
    print(json.dumps(tools_resp, ensure_ascii=False, indent=2))
    assert "result" in tools_resp and len(tools_resp["result"].get("tools", [])) > 0
    tool_names = [t["name"] for t in tools_resp["result"]["tools"]]
    print(f"Tool disponibili: {tool_names}")

    # --- 5. MCP invia_contatto ---
    mcp_contatto = {
        "nome": "Marco Rossi",
        "email": "marco.rossi@esempio.it",
        "telefono": "+39 06 9876543",
        "messaggio": "Richiesta di consulenza inviata tramite protocollo MCP.",
    }
    mcp_resp = mcp.tools_call("invia_contatto", mcp_contatto)
    print("\n### MCP tools/call invia_contatto")
    print(json.dumps(mcp_resp, ensure_ascii=False, indent=2))
    assert "result" in mcp_resp
    payload = json.loads(mcp_resp["result"]["content"][0]["text"])
    assert payload.get("ok") is True, "invio contatto MCP fallito"

    # --- 6. MCP lista_contatti ---
    mcp_list = mcp.tools_call("lista_contatti", {})
    print("\n### MCP tools/call lista_contatti")
    print(json.dumps(mcp_list, ensure_ascii=False, indent=2)[:1500])
    assert "result" in mcp_list

    # --- 7. POST preventivo via API ---
    preventivo = {
        "nome": "Giulia Verdi",
        "email": "giulia.verdi@azienda.it",
        "azienda": "Azienda Esempio Srl",
        "servizio": "Consulenza strategica",
        "budget": "10000-20000",
        "messaggio": "Siamo interessati a un piano annuale di affiancamento.",
    }
    status, body = req("POST", "/api/preventivi", preventivo, api_url=args.api_url)
    stampa("POST /api/preventivi (API)", status, body)
    assert status == 201 and body.get("esito") == "ok", "invio preventivo API fallito"

    # --- 8. MCP invia_preventivo ---
    mcp_prev = {
        "nome": "Alessio Neri",
        "email": "alessio.neri@esempio.it",
        "azienda": "Studio Neri",
        "servizio": "Audit digitale",
        "budget": "5000-10000",
        "messaggio": "Valutazione sicurezza e prestazioni del sito istituzionale.",
    }
    mcp_prev_resp = mcp.tools_call("invia_preventivo", mcp_prev)
    print("\n### MCP tools/call invia_preventivo")
    print(json.dumps(mcp_prev_resp, ensure_ascii=False, indent=2))
    assert "result" in mcp_prev_resp
    payload_prev = json.loads(mcp_prev_resp["result"]["content"][0]["text"])
    assert payload_prev.get("ok") is True, "invio preventivo MCP fallito"

    # --- 9. MCP lista_preventivi ---
    mcp_prev_list = mcp.tools_call("lista_preventivi", {})
    print("\n### MCP tools/call lista_preventivi")
    print(json.dumps(mcp_prev_list, ensure_ascii=False, indent=2)[:1500])
    assert "result" in mcp_prev_list

    # --- 10. MCP stato_salute ---
    mcp_health = mcp.tools_call("stato_salute", {})
    print("\n### MCP tools/call stato_salute")
    print(json.dumps(mcp_health, ensure_ascii=False, indent=2))
    assert "result" in mcp_health

    mcp.close()

    print("\n" + "=" * 60)
    print("TUTTI I TEST END-TO-END SUPERATI")
    print("=" * 60)


if __name__ == "__main__":
    main()
