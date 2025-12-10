# DPI — Sito di gestione DPI (HSE Guardian)

Questo repository contiene una versione statica iniziale dell'interfaccia per la gestione dei Dispositivi di Protezione Individuale (DPI), ispirata allo stile dello screenshot fornito.

Struttura principale:

- `index.html` — pagina principale
- `css/style.css` — stili
- `js/app.js` — interazioni minime
- `assets/logo.svg` — logo di esempio

Vedere la sezione "Esecuzione" per aprire localmente il sito.

## Esecuzione

Per visualizzare la pagina in locale (modalità semplice), esegui dalla cartella del progetto:

```bash
cd /workspaces/DPI
python3 -m http.server 8000
# poi apri http://localhost:8000 nel browser
```

Ho aggiunto funzionalità successive: upload verbali, gestione utenti amministrativa, e note per esecuzione in produzione.

### Upload verbali

- Gli upload si effettuano dalla UI (card "ARCHIVIO VERBALI") o via API `POST /api/verbals/upload` (multipart/form-data, campo `file`).
- I file sono salvati in `data/uploads/` e registrati in `data/dpi.db`.

### Gestione utenti (admin)

- Endpoint REST: `GET /api/users`, `POST /api/users`, `PUT /api/users/<id>/password`, `DELETE /api/users/<id>` (solo admin).
- L'admin può creare nuovi utenti tramite API; l'interfaccia admin verrà mostrata quando sei loggato come admin.

### Esecuzione in produzione

Installare le dipendenze aggiornate e avviare con `gunicorn`:

```bash
pip install -r requirements.txt
cd /workspaces/DPI
# avvia con 4 worker (esempio)
gunicorn -w 4 -b 0.0.0.0:8000 server:app
```

Posso aggiungere un backend (Node, Flask, Django) per persistenza dati, autenticazione e API se vuoi.

### Esecuzione con backend Flask (API + sito dinamico)

1. Crea un virtualenv (opzionale ma consigliato):

```bash
cd /workspaces/DPI
python3 -m venv .venv
source .venv/bin/activate
```

2. Installa dipendenze e avvia il server:

```bash
pip install -r requirements.txt
python3 server.py
# poi apri http://localhost:5000 nel browser
```

Il server crea un database SQLite in `data/dpi.db` con dati di esempio e fornisce le API sotto `/api/*`.

### Credenziali di default

Al primo avvio viene creato un utente di default:

- Username: `admin`
- Password: `admin123`

Per motivi di sicurezza cambia la password in produzione.


Management of DPI
