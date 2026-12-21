# Studio Meridiano - Sito istituzionale con API, MCP server e client

**Tema:** studio di consulenza strategica e digitale per imprese e professionisti.
**Lingua:** italiano. **Repository:** privato.

## Deliverable (path relativi alla radice del progetto)

| Cartella | Contenuto | Come avviare |
|----------|-----------|--------------|
| `sito/` | Sito multipagine (HTML/CSS/JS): Home, Chi siamo, Servizi, Preventivo, Contatti. Form di contatto e preventivo compilabili e funzionanti end-to-end. | Apri i file `.html` in un browser (o servi la cartella, es. `python3 -m http.server 8000` da `sito/`). |
| `api/` | Backend API Flask + SQLite (`data/richieste.db`). Endpoint: `/api/health`, `/api/contatti` (GET/POST), `/api/preventivi` (GET/POST). Porta 5001. | `source .venv/bin/activate && python api/server.py` |
| `mcp-server/` | Server MCP stdio JSON-RPC 2.0 che espone le funzioni del sito come tool reali (`invia_contatto`, `invia_preventivo`, `lista_contatti`, `lista_preventivi`, `stato_salute`). Condivide lo stesso DB SQLite dell'API. | `source .venv/bin/activate && python mcp-server/server.py` |
| `client/` | Client eseguibile Python che chiama davvero l'API REST e i tool MCP e stampa l'esito. | `source .venv/bin/activate && python client/main.py --api-url http://127.0.0.1:5001` |

## Requisiti
- Python 3 (venv già configurato in `.venv/`)
- Pacchetti Python (già installati in `.venv/`): `flask`, `flask-cors`, `requests`
- Nessuna dipendenza dal pacchetto `mcp` (non installabile su Python 3.15 per via di `cryptography`): il server MCP implementa il protocollo stdio JSON-RPC 2.0 con la sola libreria standard.

## Avvio rapido (4 parti)

1. **API** (in un terminale):
   ```
   source .venv/bin/activate
   python api/server.py
   # ascolta su http://127.0.0.1:5001
   ```

2. **Sito** (in un altro terminale, o apri direttamente i file HTML):
   ```
   cd sito
   python3 -m http.server 8000
   # apri http://127.0.0.1:8000/index.html
   ```

3. **Server MCP** (in un altro terminale):
   ```
   source .venv/bin/activate
   python mcp-server/server.py
   # ascolta su stdin/stdout (protocollo MCP stdio)
   ```

4. **Client** (esegue i test end-to-end API + MCP):
   ```
   source .venv/bin/activate
   python client/main.py --api-url http://127.0.0.1:5001
   ```

## Form e persistenza
- `sito/contatti.html` → POST `/api/contatti` (nome, email, telefono, messaggio)
- `sito/preventivo.html` → POST `/api/preventivi` (nome, email, azienda, servizio, budget, messaggio)
- Validazione lato client e lato server; esito visibile all'utente (alert + messaggio a pagina).
- I dati vengono salvati su SQLite (`data/richieste.db`, creata automaticamente) e sono leggibili tramite `GET /api/contatti`, `GET /api/preventivi` e i tool MCP `lista_contatti` / `lista_preventivi`.

## Immagini
Tutte le immagini sono URL diretti da `images.unsplash.com` (verificate: caricano nel render).

## Repository GitHub
- URL: https://github.com/ppprimal/studio-meridiano
- Visibilità: **privato**
- Account: `ppprimal`

## Note tecniche
- Il server MCP è stato implementato manualmente in Python stdlib (protocollo MCP stdio JSON-RPC 2.0: `initialize`, `tools/list`, `tools/call`, `ping`) perché il pacchetto PyPI `mcp` non si compila su Python 3.15 (dipendenza rotta `cryptography`, nessuna wheel disponibile). È comunque un server MCP reale che espone tool funzionanti.
- API e MCP server operano sullo stesso database SQLite condiviso (`data/richieste.db`), quindi i dati inviati via form, via API e via MCP convergono in un unico archivio.
