# Procedure operative correnti — R09C6A

## Sviluppo e aggiornamenti

Usare il README corrente. Conservare `composer.lock`, `.env.local` e il database locale più recente. Fare backup coerente a server e worker fermi, verificare eventuali sidecar SQLite; preferire backup SQLite verificato. Il DB incluso ha già 7 migrazioni, ranking v2, 9 libri. I test non devono scrivere su quel DB. Non distribuire lo ZIP dev a terzi o sul server web.

Solo per un DB effettivamente precedente, dopo backup, verificare `php bin/console doctrine:migrations:status` e applicare le migrazioni mancanti con `php bin/console doctrine:migrations:migrate --no-interaction`. Non rieseguire import o attivazione ranking sul DB incluso. In un DB nuovo, l'attivazione esplicita del ranking avviene dopo predisposizione del catalogo mediante `php bin/console app:ranking:activate local-cold-v2`. Il comando ricostruisce atomicamente i libri pubblicati. Il ritorno a v1 ricalcola dai dati correnti; non ripristina lo storico di un backup. Vedi `QUALIFICAZIONE_R09C3A2.md`.

## Verifiche

- `python tools/test-all.py`: verifiche indipendenti; `--full` aggiunge integrazioni DBAL, Symfony e Twig in copia temporanea senza DB, credenziali o cache di sviluppo. Richiede vendor e PDO SQLite. `--epub PERCORSO_EPUB` aggiunge l'audit R05 opzionale, non obbligatorio per il gate ordinario.
- `python tools/audit-browser-ux06.py --adaptive`: audit browser reale su DB sintetico e runtime isolato, con Playwright e Chromium (`python -m pip install playwright`, `python -m playwright install chromium` se mancanti). Inviare l'archivio prodotto in `artifacts/` anche se il test fallisce. Non dichiarare superato se interrotto o non eseguito.
- `python tools/audit-consolidation-r09c6a.py`: inventario statico e integrità del DB, output aggregato, senza modifica dei file. Non è un audit di sicurezza o di copertura funzionale.
- `composer audit --locked --no-dev`: audit vulnerabilità online, non sostituisce test o pentest. `composer check-platform-reqs --no-dev`: compatibilità estensioni/versioni.

## Redazione

Autorizzare soltanto redattori previsti tramite `EDITOR_GOOGLE_SUBJECTS`. Accedere a `/redazione`. Il salvataggio crea una nuova revisione; pubblicazione e ritiro richiedono conferma. L'editor illustrato è incompleto, non forzare l'approvazione testuale. Consultare `REDAZIONE.md`, `RITIRI_R09C3C.md`, `IMMAGINI_R09C4G1.md` e il registro gate corrente. La correzione sostanziale delle soluzioni rimane A05.

Import R09C4D: già applicato al DB incluso. Solo per un DB precedente senza i tre libri, `python tools/load-books-r09c4d.py` (anteprima) e, se approvato in sviluppo, `python tools/load-books-r09c4d.py --apply --publish-development`. Stop server/backup; il loader rifiuta duplicazioni. Vedi `IMPORTAZIONE_R09C4D.md`. Nessun nuovo import Vacanza/Cinema aperto.

Tipografia: anteprima non mutante `php bin/console app:catalog:recover-multi-typography evidence/r09c4f2/candidates.json`. Al D2B 769 ready, 186 hold; rigenerare il piano sul DB corrente, non riusare digest vecchi. `--apply` crea bozze; `--publish` richiede un digest distinto e autorizzazione esplicita. Non applicare finché non approvato; vedere `PUBBLICAZIONE_TIPOGRAFIA_R09C4H.md`. Evitare il vecchio comando monolibro per aggirare gli hold.

## Produzione: gate ancora aperto

`python tools/build-production-r09c5c.py ../QuizPlatform_PROD_SOURCE.zip` genera un archivio sorgente separato (destinazione non esistente, fuori progetto). Non è un deploy pronto. Seguire `PRODUZIONE_R09C5C.md`: PHP/estensioni e lock, audit online, HTTPS/origine canonica, callback Google, DocumentRoot `public/`, segreti dedicati, DB nuovo con soli contenuti approvati, protezione dei percorsi privati, protezioni reverse proxy, sessioni e rate limit, backup/ripristino. Non trasferire dati di test, fonti grezze, credenziali o DB dev. Nessun rilascio pubblico senza diritti e informativa definiti. Lo stato dei gate è in `STATO_PROGETTO.md`.
