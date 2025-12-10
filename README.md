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

Posso aggiungere un backend (Node, Flask, Django) per persistenza dati, autenticazione e API se vuoi.

Management of DPI
