# QuizPlatform — R09C6A (sviluppo)

Piattaforma Symfony per quiz a scelta singola, catalogo per libro e argomento, allenamento, competizione, progressi personali e redazione. Il perimetro è congelato durante il consolidamento. Le immagini sono supportate a livello applicativo; le integrazioni di esercizi aperti (anche Vacanza) sono sospese. Non è una beta pubblicabile.

## Avvio locale

Requisiti: PHP ^8.4 (collaudo Windows su 8.5.1), Composer 2, PDO SQLite, estensioni richieste dal lock, Python 3 per gli strumenti di verifica. Symfony 7.4 LTS, Doctrine DBAL 3.x, Twig. Conservare il lock; non eseguire `composer update` per avviare il progetto.

Dalla cartella `QuizPlatform`, con server fermo:

1. Conservare la copia locale più recente di `var/app.db` e `.env.local`; effettuare un backup coerente SQLite (non copiare a caldo il solo file principale in presenza di WAL). Lo ZIP include i file di sviluppo ricevuti, non usarli in produzione. Non sovrascrivere eventuali nuove partite.
2. Se manca `vendor/`, eseguire `composer install`.
3. Avviare il server di sviluppo:

```powershell
php -S 127.0.0.1:8000 -t public
```

Aprire http://127.0.0.1:8000/. Per il login Google, usare l'origine e il callback corrispondenti alla configurazione locale già funzionante; non divulgare le credenziali. Il DocumentRoot è esclusivamente `public/`.

## Database incluso

| Dato | Valore |
|---|---:|
| Libri | 9 |
| Macroaree / argomenti | 34 / 247 |
| Domande / revisioni | 12.474 / 12.474 |
| Revisioni pubblicate / bozze | 12.454 / 20 |
| Alternative | 48.735 |
| Sessioni / risposte / prime esposizioni | 11 / 82 / 82 |
| Snapshot ranking | 11 |
| Migrazioni | 7 |
| Policy attiva | `local-cold-v2` |

Il DB distribuito è lo stesso di R09C5D2B, ricevuto dall’utente dopo l’importazione dei tre libri R09C4D. Non occorre ripetere importazioni, migrazioni o attivazione del ranking. Eventuali nuovi DB/DB più vecchi richiedono la procedura esplicita di migrazione e verifica descritta in `docs/OPERAZIONI.md`.

## Collaudo

```powershell
python tools/test-all.py --full
```

Ultimo full confermato dall’utente: R09C5D2A, 65 PASS, 0 FAIL, 1 SKIP (EPUB facoltativo). R09C5D2B: cinque regressioni mirate sul nuovo database. R09C6A non cambia il runtime; i nuovi controlli documentali e le regressioni mirate sono registrati in `evidence/r09c6a/`. Non equivale a un nuovo full Symfony.

Per l’audit browser reale isolato, installare Playwright/Chromium se necessario e usare `python tools/audit-browser-ux06.py --adaptive`. Vedi `docs/OPERAZIONI.md` per le altre procedure.

## Documentazione corrente

- `docs/ROADMAP.md`: priorità e fasi attive/sospese.
- `docs/STATO_PROGETTO.md`: registro A01–A18, decisioni e condizioni per la beta.
- `docs/ARCHITETTURA.md`: componenti e invarianti applicative.
- `docs/OPERAZIONI.md`: avvio, test, procedure editoriali e distribuzione.
- `docs/INDICE_DOCUMENTAZIONE.md`: collocazione dei dossier specialistici e delle evidenze storiche.

I dossier con identificativo di release conservano lo stato osservato a quella data; non sono istruzioni correnti. In caso di discordanza consultare i documenti correnti e il codice. Il prototipo R03B è un riferimento storico, non il sito Symfony.

**Non pubblicare questo ZIP di sviluppo.** Il pacchetto sorgente di produzione è separato e non contiene il DB di sviluppo né i segreti; l’audit delle dipendenze, il catalogo approvato, la privacy, le prestazioni e il collaudo hosting sono ancora gate aperti.
