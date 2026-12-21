# REPORT - Studio Meridiano (LIA-sito-progetto-20261221)

**Delegato da:** Pietro (2026-12-21 15:26 CET) tramite amministratore Ember.
**Eseguito da:** LIA (agente autonomo, da cima a fondo).
**Cartella di lavoro:** `/Users/apple/Desktop/LIA-sito-progetto-20261221`
**Repository GitHub:** https://github.com/ppprimal/studio-meridiano (**privato**)

---

## 1. Contesto verificato all'avvio

- `gh auth status`: account `ppprimal` loggato, scope `repo` presente → autorizzato a creare repository e fare push.
- `gh api user`: login `ppprimal`, piano free, private_repos disponibili.
- Cartella di lavoro esistente e vuota: `/Users/apple/Desktop/LIA-sito-progetto-20261221`.
- Nessun codice di LIA operativa (`/Users/apple/Desktop/LIA`) è stato modificato; tutto il progetto è stato creato solo nella cartella di lavoro.
- Nessuna credenziale scritta in file, commit o report.

---

## 2. Tema scelto e contenuti

**Tema:** "Studio Meridiano" — studio di consulenza strategica e digitale per imprese e professionisti.
**Lingua:** italiano, testi reali (nessuna pagina "esempio/demo").
**Pagine (multipagine, navigazione reale tra pagine):**
- `sito/index.html` — Home (hero, servizi, metodo, CTA)
- `sito/chi-siamo.html` — Chi siamo / valori
- `sito/servizi.html` — Servizi (analisi strategica, trasformazione digitale, affiancamento operativo, audit digitale) + come lavoriamo
- `sito/contatti.html` — Contatti con form compilabile funzionante
- `sito/preventivo.html` — Richiesta preventivo con form compilabile funzionante
- `sito/css/style.css`, `sito/js/app.js` — stile e logica condivisa

**Immagini:** URL diretti da `images.unsplash.com`, tutte verificate caricate nel render (sostituite 2 URL che restituivano 404 con URL a 200).

---

## 3. Skill e server MCP usati

- **GitHub (`gh` CLI, non un MCP server):** creazione repository privato `studio-meridiano`, verifica account, push del codice.
- **MCP server `cora-local`** (configurato in `mcp_config.json`): presente ma non usato per questa task.
- **Server MCP unsplash / github:** dichiarati come attivi nel contesto, ma non necessari: immagini prese come URL diretti `images.unsplash.com`; repository creato via `gh` CLI.
- **Nessun pacchetto PyPI `mcp` installabile:** su Python 3.15.3 il pacchetto `mcp` fallisce l'installazione per la dipendenza rotta `cryptography` (nessuna wheel, Rust presente ma metadata-generation fallito). Ho quindi implementato il server MCP **manualmente in Python stdlib** parlando il protocollo ufficiale MCP stdio JSON-RPC 2.0 (`initialize`, `initialized`, `ping`, `tools/list`, `tools/call`). È un server MCP reale che espone tool funzionanti.

---

## 4. Struttura creata (path relativi)

```
studio-meridiano/
├── README.md
├── REPORT.md
├── .gitignore
├── sito/
│   ├── index.html
│   ├── chi-siamo.html
│   ├── servizi.html
│   ├── contatti.html      (form /api/contatti, invio + validazione + esito)
│   ├── preventivo.html    (form /api/preventivi, invio + validazione + esito)
│   ├── css/style.css
│   └── js/app.js          (inviaForm: fetch POST, validazione, esito visibile)
├── api/
│   └── server.py          Flask + SQLite, porta 5001, CORS aperto
│      GET/POST /api/contatti, GET/POST /api/preventivi, GET /api/health
├── mcp-server/
│   └── server.py          MCP stdio JSON-RPC 2.0, 5 tool
├── client/
│   └── main.py            client eseguibile API + MCP, stampa esiti
├── .venv/                 (non committato)
└── data/                  (creato a runtime, non committato)
```

---

## 5. Test eseguiti ed esiti reali osservati

Tutti i test sono stati eseguiti davvero; gli esiti sotto sono quelli effettivamente ottenuti.

### 5.1 Sito (browser Chrome, server statico `python3 -m http.server 8000` da `sito/`)

| Test | Comando / azione | Esito osservato |
|------|------------------|-----------------|
| Caricamento home | `navigate http://127.0.0.1:8000/index.html` | status 200, titolo "Studio Meridiano - Consulenza strategica e digitale", nav 5 link, testi italiani |
| Immagini home | `eval` `document.querySelectorAll('img')` | entrambe `ok=true` (hero 1200px, about 900px) |
| Navigazione tra pagine | click link `contatti.html`, `preventivo.html`, ecc. | ogni pagina status 200, voce di nav attiva evidenziata |
| Form Contatti — invio OK | compilato nome/email/telefono/messaggio + submit | alert "Grazie! Il tuo messaggio è stato inviato." + esito a pagina "Ricevuto. Ti risponderemo al più presto." visibile |
| Form Contatti — persistenza | `GET http://127.0.0.1:5001/api/contatti` | contatto "Maria Test" presente con id 4 (inserito dal browser) |
| Form Contatti — validazione campi vuoti | submit con campi vuoti | esito rosso "Compila correttamente: Nome, Email, Email valida" |
| Form Preventivo (stessa logica `inviaForm`) | testato via client/API | POST 201, esito ok, persistito |

### 5.2 API (Flask, `python api/server.py`, porta 5001)

| Test | Comando | Esito osservato |
|------|---------|-----------------|
| Health | `curl http://127.0.0.1:5001/api/health` | `{"status":"ok","servizio":"studio-meridiano-api",...}` HTTP 200 |
| POST contatto | `curl -X POST /api/contatti ...` | `{"esito":"ok","id":1,"tipo":"contatto",...}` HTTP 201 |
| POST preventivo | `curl -X POST /api/preventivi ...` | `{"esito":"ok","id":1,"tipo":"preventivo",...}` HTTP 201 |
| GET liste | `GET /api/contatti`, `GET /api/preventivi` | restituisce array con i record appena inseriti |
| Validazione email non valida | POST email "noemail" | `{"errore":"email non valida"}` HTTP 400 |
| Validazione campi obbligatori | POST senza nome/email/messaggio | `{"errore":"nome, email e messaggio sono obbligatori"}` HTTP 400 |

### 5.3 Server MCP (stdio JSON-RPC 2.0, `python mcp-server/server.py`)

| Test | Comando | Esito osservato |
|------|---------|-----------------|
| initialize | JSON-RPC `initialize` | `serverInfo.name=studio-meridiano-mcp`, protocolVersion 2024-11-05 |
| tools/list | JSON-RPC `tools/list` | 5 tool: invia_contatto, invia_preventivo, lista_contatti, lista_preventivi, stato_salute |
| invia_contatto | JSON-RPC `tools/call` invia_contatto | `{"ok":true,"id":3,"tipo":"contatto",...}` |
| invia_preventivo | JSON-RPC `tools/call` invia_preventivo | `{"ok":true,"id":2,"tipo":"preventivo",...}` |
| lista_contatti | JSON-RPC `tools/call` lista_contatti | array contatti (incl. inseriti via API → cross-persistence OK) |
| lista_preventivi | JSON-RPC `tools/call` lista_preventivi | array preventivi |
| stato_salute | JSON-RPC `tools/call` stato_salute | `{"ok":true,"contatti":3,"preventivi":2,"database":.../data/richieste.db}` |

### 5.4 Client end-to-end (`python client/main.py --api-url http://127.0.0.1:5001`)

Eseguito per intero. Output: "TUTTI I TEST END-TO-END SUPERATI".
Il client ha chiamato davvero: GET /api/health, POST /api/contatti, GET /api/contatti, MCP initialize, MCP tools/list, MCP invia_contatto, MCP lista_contatti, POST /api/preventivi, MCP invia_preventivo, MCP lista_preventivi, MCP stato_salute. Ogni assert passato.

### 5.5 Cross-persistence API ↔ MCP

Un contatto inserito via API (`POST /api/contatti`) è risultato visibile tramite `lista_contatti` del server MCP (stesso file `data/richieste.db`). Confermato.

---

## 6. Come avviare le quattro parti

Vedere `README.md` sezione "Avvio rapido (4 parti)". Sintesi:

1. API: `source .venv/bin/activate && python api/server.py` → `http://127.0.0.1:5001`
2. Sito: apri `sito/*.html` in un browser oppure `cd sito && python3 -m http.server 8000`
3. MCP server: `source .venv/bin/activate && python mcp-server/server.py` (stdio)
4. Client: `source .venv/bin/activate && python client/main.py --api-url http://127.0.0.1:5001`

---

## 7. Cosa manca / blocchi eventuali

- **Nessun blocco funzionale.** Tutte le quattro parti (sito, API, MCP server, client) sono state avviate, testate e verificate realmente.
- **Limite noto documentato:** il pacchetto PyPI `mcp` non è installabile su Python 3.15.3 (dipendenza `cryptography` rotta, nessuna wheel). Il server MCP è stato quindi implementato manualmente in Python stdlib implementando il protocollo MCP stdio JSON-RPC 2.0. È un server MCP reale e funzionante, ma non usa la libreria ufficiale `mcp`.
- Il database `data/richieste.db` viene creato automaticamente al primo avvio di API o MCP server; non è committato (in `.gitignore`). I record di test creati durante la verifica sono stati rimossi prima del push (`rm -rf data`).
- Immagini da Unsplash: URL esterni, soggetti a disponibilità del servizio Unsplash; al momento del test tutte caricano.

---

## 8. Conclusione

Progetto completo e funzionante, non un prototipo dichiarato tale. Sito multipagine interattivo con due form compilabili end-to-end (compilazione, validazione, invio, persistenza SQLite, esito visibile all'utente), backend API coerente, server MCP reale che espone le funzioni del sito come tool, client eseguibile che chiama API e tool MCP, tutto pubblicato su repository GitHub privato https://github.com/ppprimal/studio-meridiano.
