# Procedure operative correnti — R09C6C1

## Sviluppo e aggiornamenti

Usare il README corrente, sezioni 1–5, come procedura canonica per installazione, creazione SQLite, migrazioni, configurazione `.env.local` e Google OpenID Connect. Un nuovo DB migrato non contiene automaticamente il catalogo; non esiste ancora un bootstrap integrale dei nove libri. Conservare `composer.lock`, `.env.local` e il database locale più recente. Fare backup coerente a server e worker fermi, verificare eventuali sidecar SQLite; preferire backup SQLite verificato. Il DB incluso ha già 7 migrazioni, ranking v2, 9 libri. I test non devono scrivere su quel DB. Non distribuire lo ZIP dev a terzi o sul server web.

Solo per un DB effettivamente precedente, dopo backup, verificare `php bin/console doctrine:migrations:status` e applicare le migrazioni mancanti con `php bin/console doctrine:migrations:migrate --no-interaction`. Non rieseguire import o attivazione ranking sul DB incluso. In un DB nuovo, l'attivazione esplicita del ranking avviene dopo predisposizione del catalogo mediante `php bin/console app:ranking:activate local-cold-v2`. Il comando ricostruisce atomicamente i libri pubblicati. Il ritorno a v1 ricalcola dai dati correnti; non ripristina lo storico di un backup. Vedi `QUALIFICAZIONE_R09C3A2.md`.

## Verifiche

- `python tools/test-all.py`: verifiche indipendenti; `--full` aggiunge integrazioni DBAL, Symfony e Twig in copia temporanea senza DB, credenziali o cache di sviluppo. Richiede vendor e PDO SQLite. Per includere i nove gruppi storici aggiungere `--archive ../QuizPlatform_R09C6B1B_ARCHIVIO.zip`: verifica degli hash e ripristino in copia temporanea; fermare il server prima del collaudo. Senza archivio i nove gruppi sono indicati esplicitamente come SKIP. `--epub PERCORSO_EPUB` aggiunge l'audit R05 opzionale, non obbligatorio per il gate ordinario.
- `python tools/audit-browser-ux06.py --adaptive`: audit browser reale su DB sintetico e runtime isolato, con Playwright e Chromium (`python -m pip install playwright`, `python -m playwright install chromium` se mancanti). Inviare l'archivio prodotto in `artifacts/` anche se il test fallisce. Non dichiarare superato se interrotto o non eseguito.
- `python tools/audit-consolidation-r09c6a.py`: inventario statico e integrità del DB, output aggregato, senza modifica dei file. Non è un audit di sicurezza o di copertura funzionale.
- `composer audit --locked --no-dev`: audit vulnerabilità online, non sostituisce test o pentest. `composer check-platform-reqs --no-dev`: compatibilità estensioni/versioni.

## Redazione

Autorizzare soltanto redattori previsti tramite `EDITOR_GOOGLE_SUBJECTS`. Accedere a `/redazione`. Il salvataggio crea una nuova revisione; pubblicazione e ritiro richiedono conferma. L'editor illustrato è incompleto, non forzare l'approvazione testuale. Consultare `REDAZIONE.md`, `RITIRI_R09C3C.md`, `IMMAGINI_R09C4G1.md` e il registro gate corrente. La correzione sostanziale delle soluzioni rimane A05.

Import R09C4D: già applicato al DB incluso. I JSON sono ora nell’archivio storico, non nella cartella operativa: eventuali replay in una copia separata del progetto. Solo per un DB precedente senza i tre libri, `python tools/load-books-r09c4d.py` (anteprima) e, se approvato in sviluppo, `python tools/load-books-r09c4d.py --apply --publish-development`. Stop server/backup; il loader rifiuta duplicazioni. Vedi `IMPORTAZIONE_R09C4D.md`. Nessun nuovo import Vacanza/Cinema aperto.

Tipografia: recuperare `evidence/r09c4f2/candidates.json` dall’archivio in una directory privata esterna al progetto e passare il relativo percorso al comando. L’esempio seguente è riferito a una copia storica. Anteprima non mutante `php bin/console app:catalog:recover-multi-typography evidence/r09c4f2/candidates.json`. Al D2B 769 ready, 186 hold; rigenerare il piano sul DB corrente, non riusare digest vecchi. `--apply` crea bozze; `--publish` richiede un digest distinto e autorizzazione esplicita. Non applicare finché non approvato; vedere `PUBBLICAZIONE_TIPOGRAFIA_R09C4H.md`. Evitare il vecchio comando monolibro per aggirare gli hold.

## Produzione: gate ancora aperto

`python tools/build-production-r09c5c.py ../QuizPlatform_PROD_SOURCE.zip` genera un archivio sorgente separato (destinazione non esistente, fuori progetto). Non è un deploy pronto. Seguire `PRODUZIONE_R09C5C.md`: PHP/estensioni e lock, audit online, HTTPS/origine canonica, callback Google, DocumentRoot `public/`, segreti dedicati, DB nuovo con soli contenuti approvati, protezione dei percorsi privati, protezioni reverse proxy, sessioni e rate limit, backup/ripristino. Non trasferire dati di test, fonti grezze, credenziali o DB dev. Nessun rilascio pubblico senza diritti e informativa definiti. Lo stato dei gate è in `STATO_PROGETTO.md`.

## Pulizia del pacchetto

`data/` e `evidence/` sono escluse dal progetto operativo; archivio separato privato con manifest. `var/` contiene solo `app.db` nello ZIP, ma cache e stato di sicurezza possono essere ricreati durante l’esecuzione. Non cancellarli a server attivo.

Verifiche R09C6B1B: gate indipendente ordinario 40 PASS / 0 FAIL / 28 SKIP (18 integrazioni, 9 gruppi storici, 1 EPUB opzionale); tutti i 9 gruppi storici eseguiti separatamente in una copia con i 386 file verificati dell’archivio, 9/9 PASS. Nuovo test di pulizia 12/12, produzione 17/17, PHP lint 107/107. Il full Symfony/DBAL rimane aperto.

R09C6B2: `php tools/test-use-cases-r09c6b2.php` verifica le collaborazioni con test double; `php tools/test-use-cases-dbal-r09c6b2.php` richiede vendor e PDO SQLite, usa un DB in memoria e verifica rollback, snapshot, cambio sessione e audit. Il secondo gruppo è incluso in `--full`. Nessuna migrazione.

Esito R09C6B2 nel container: runner ordinario 41 PASS / 0 FAIL / 29 SKIP (19 integrazioni, 9 gruppi storici, 1 EPUB opzionale); nuovo gruppo di collaborazione 13/13, lint PHP 111/111. Integrazioni effettive non eseguite: vendor e PDO SQLite assenti. Full previsto 60/0/10, oppure 69/0/1 con archivio, da confermare localmente.

R09C6B3: `python tools/test-query-contract-r09c6b3.py` controlla la parità delle popolazioni e legge il DB di sviluppo in sola lettura. Il runner stampa versione e cartella. Full atteso 61/0/10 (70/0/1 con archivio); il riepilogo utente 58/0/10 non conferma B2. Le regressioni B2 sono ancora incluse.

Esito C6B3: 42 PASS / 0 FAIL / 29 SKIP nel runner ordinario; 11/11 contratto SQL, 20/20 loader, 17/17 produzione e contesa, lint PHP 111/111. Inventario statico verificato. Nessun full locale o replay storico eseguito in questo incremento.

R09C6C1: `python tools/test-interface-r09c6c1.py` verifica i contratti statici; full atteso 62/0/10 (71/0/1 con archivio). Per i controlli Chromium su fixture, usare `python tools/test-ui-ux05.py --browser`, `python tools/test-editorial-ui-r09c3b.py --browser` e `python tools/test-media-ui-r09c4g1.py --browser`. Per il sito reale usare `python tools/audit-browser-ux06.py --adaptive`, che verifica anche i titoli delle pagine. Non confondere fixture CSS/JS con il runtime effettivo; C6C2 richiede il report reale. Non conservare gli screenshot nel pacchetto operativo.

Esito C6C1: 23 gruppi Python e self-test completati nel runner (interrotto dal limite temporale prima dei PHP), 17 gruppi PHP eseguiti separatamente, lint 111/111 e parità file protetti. Totale equivalente 43 gruppi indipendenti verificati in due esecuzioni; non un singolo runner concluso. Il full reale e i nove gruppi storici non sono stati eseguiti.
