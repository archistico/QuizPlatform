# QuizPlatform — R09C5D2B (sviluppo)

R09C5D2B: adottato il nuovo app.db ricevuto dopo l’importazione R09C4D, 9 libri, 12.474 quesiti, 12.454 revisioni pubblicate, 7 migrazioni e v2. Collaudo locale R09C5D2A confermato dall’utente: 65 PASS, 0 FAIL, 1 SKIP facoltativo. Cinque regressioni mirate sul nuovo DB passate. Proposta editoriale Vacanza: adattamenti a scelta multipla con alternative create e verificate, nessun motore aperto; nessuna domanda importata in questa release. Vedi `docs/VACANZA_ADATTAMENTI.md` e `evidence/r09c5d2b/`.

R09C5D2A: correzione di due failure del collaudo Windows (60 PASS, 2 FAIL, 1 SKIP): normalizzazione dei codici nativi SQLite e rollback prima della conversione DBAL; configurazione OpenSSL isolata per le fixture RSA. DB/lock/config invariati, 7 migrazioni e v2. Verifiche indipendenti in gruppi separati; collaudo PDO/DBAL/Symfony reale da ripetere. Vedi `docs/COLLAUDO_R09C5D2A.md`. Prossimo C5E1 dopo verifica.

R09C5D2: progetto sperimentale del percorso generale a quote fisse (min 1/2/5 per topic), 30.000 repliche, 306 controlli sul DB distribuito; nessuna nuova policy, migrazione o modifica runtime. Confronto su 6 libri reali e 3 importati solo in memoria, limiti delle sessioni monotema e delle prime esposizioni, politica di invalidazione proposta. Vedi `docs/EQUITA_R09C5D2.md`. Collaudo locale differito per indisponibilità utente, non concluso. Prossimo C5E1 audit prestazioni in sola lettura; D3 resta condizionato all’approvazione del modello.

R09C5D1: audit sintetico di equità, 10.000 repliche appaiate, parità PHP/SQL su fixture, riproduzione A05/A10. Nessun cambio runtime, DB o ranking. Vedi `docs/EQUITA_R09C5D1.md`. Prossimo C5D2: disegno e decisioni sulla qualificazione e sulle correzioni sostanziali.

R09C5C: throttling di autenticazione e account, controllo HTTPS/host di produzione, hardening del callback Google e generatore separato di archivio sorgente prod. Vedi `docs/PRODUZIONE_R09C5C.md`. Nessuna migrazione o modifica dei dati; DB v2, `.env.local` e `composer.lock` conservati. **Non pubblicare questo ZIP dev**. Il pacchetto sorgente prod non è una beta: audit Composer, hosting, contenuti approvati e collaudo Symfony/OAuth restano aperti. Prossimo C5D equità competitiva.

R09C5B: lock SQLite prima delle letture mutabili, retry della sola acquisizione, gestione 503 e vincolo di una sessione aperta per giocatore. Database incluso già migrato (7/7), ranking v2, record conservati. Collaudo locale DBAL/HTTP da eseguire. Vedi `docs/CONCORRENZA_R09C5B.md`. Prossimo C5C: sicurezza applicativa.

R09C5A: audit trasversale delle 17 criticità R09C1 (4 chiuse, 4 parziali, 9 aperte), 12 riproduzioni SQL isolate, nuovo gate A18 per la separazione del pacchetto di produzione. Nessuna modifica runtime o migrazione; DB e configurazione invariati. Registro operativo: `docs/AUDIT_R09C5A.md`. Prossimo C5B: concorrenza e unicità delle sessioni. Non distribuire questo ZIP di sviluppo pubblicamente.

R09C4H: consolidamento editoriale. Su decisione utente non sviluppare risposte libere, adattamenti degli esercizi aperti o cruciverba; mantenere lo staging privato, senza attivazione. Pubblicazione tipografica cumulativa esplicita con `--publish=HASH_PUBBLICAZIONE`, distinto da `--apply` (sole bozze); 729 candidate pronte nel DB distribuito, 186 hold alternative, 40 assenti (Docente). Nessuna pubblicazione effettuata, nessuna migrazione. Vedi `docs/PUBBLICAZIONE_TIPOGRAFIA_R09C4H.md`.

R09C4G2: dieci esercizi Cinema originali a risposta libera, nove soluzioni testuali, 20 PNG privati ricodificati senza perdita di pixel (incluse griglia e soluzione del cruciverba). Nessun nuovo quiz giocabile: caricatore offline di sole bozze per otto adattamenti a scelta chiusa esplicitamente approvati. Risposte libere e integrazione degli esercizi aperti sospese per decisione utente; vedi `docs/CINEMA_ILLUSTRATO_R09C4G2.md`. DB già migrato (6/6), ranking v2, invariato rispetto a G1.

R09C4G1: immagini PNG/JPEG associate alle revisioni, archivio BLOB privato, autorizzazione per sessione e fase, rendering responsivo. Nuova migrazione 20261212000906 già applicata alla copia del DB utente tramite SQL SQLite (6/6; ranking v2 preservato). Nessun esercizio illustrato ancora importato. Vedi `docs/IMMAGINI_R09C4G1.md`. Eseguire full e audit browser locali; se il DB locale è più recente, conservarlo e migrare dopo backup.

R09C4F2: 130 allineamenti Cinema risolti, 1.297 spiegazioni confrontate, 955 candidate/1.511 campi (149 spiegazioni); 186 hold alternative, 729 ready nel DB distribuito e ulteriori 40 dopo import Docente. Nuovo comando `app:catalog:recover-multi-typography` con anteprima, digest e staging autorizzato di sole bozze; nessuna applicazione o migrazione. Vedi `docs/TIPOGRAFIA_MULTILIBRO_R09C4F2.md`.

Inventario tipografico multi-libro: 808 quesiti candidati, 1.364 campi di enfasi, 4.798 campi di grassetto uniforme separati, 138 allineamenti da approfondire. Nessuna applicazione di bozze, migrazione o modifica runtime. Consultare `docs/TIPOGRAFIA_MULTILIBRO_R09C4F1.md`. Il DB aggiornato R09C4E2A è conservato integralmente.

Acquisizione di tre nuove fonti: RIPAM (800 quiz identici alla Difesa), Scuola (supplemento esterno non incluso), Vacanza (166 gruppi e 188 immagini in staging privato, non ancora giocabile). Nessuna modifica runtime/DB o migrazione. Vedi `docs/ACQUISIZIONE_R09C4E2.md`.

Secondo audit Cinema e discrepanze delle fonti: 1.629/1.629 abbinati, 1.623 senza flag. Consultare `docs/AUDIT_CINEMA_R09C4E1.md`. Nessuna modifica runtime o migrazione; conservare il database locale più recente. R09C4E ha superato 42 gruppi di test secondo il log utente. Per la presente release ripetere `python tools/test-all.py --full`. Per caricare i tre nuovi volumi rimane valida la procedura R09C4D riportata sotto.

## Database di sviluppo aggiornato (R09C5D2B)

`var/app.db` è identico al nuovo file ricevuto dall’utente dopo l’importazione dei tre libri R09C4D. Include 9 libri, 12.474 domande, 12.454 revisioni pubblicate, 20 in bozza, 11 sessioni, 82 risposte e 82 prime esposizioni. Ranking `local-cold-v2` attivo e 7 migrazioni registrate. Nessuna migrazione, riattivazione o nuova importazione necessaria per questa copia. I test isolati creano il proprio DB. Conservare sempre il DB locale più recente se sono state effettuate ulteriori partite o importazioni.

La procedura R09C4D riportata nello storico serve soltanto a installazioni che non hanno ancora i tre volumi. Non eseguirla nuovamente su questo DB. Le evidenze dei precedenti audit rimangono riferite ai rispettivi database storici.

## Storico R09C4B1

Baseline R09C4B, correzione dei runner dopo il collaudo Windows. Tipografia controllata per importazione, editor e quiz. Migrazione additiva 20261212000905 (tre colonne nullable). Testo e markup separati; revisioni precedenti immutate, database incluso non migrato. Vedi `docs/TIPOGRAFIA_R09C4.md`. Conservare vendor/, `.env.local` e il DB locale più recente. Fare un backup coerente a server fermo prima di migrare; non sovrascrivere un DB locale aggiornato.

## Collaudo e attivazione

Da PowerShell, nella radice (dopo `composer install` se necessario):

```powershell
python tools/test-all.py --full
python tools/audit-browser-ux06.py --adaptive
```

Entrambi usano copie temporanee senza cache Symfony, credenziali o database di sviluppo per le integrazioni; l'audit applica le migrazioni e attiva v2 soltanto nella copia isolata. I comandi seguenti sono necessari soltanto per installazioni con DB precedente, nuove migrazioni o cambio esplicito di policy. Sul DB R09C4E2A non occorrono. Se necessari, fermare il sito e fare backup del DB di sviluppo (inclusi eventuali file WAL/SHM, oppure backup SQLite coerente), quindi:

```powershell
php bin/console doctrine:migrations:migrate --no-interaction
php bin/console app:ranking:activate local-cold-v2
```

Riavviare il sito. Il comando ricostruisce atomicamente tutti i libri pubblicati e seleziona la policy solo alla fine. Per tornare alle regole precedenti: `php bin/console app:ranking:activate local-cold-v1` (ricalcola v1 dai dati correnti; non ripristina dati storici da backup). Il codice include entrambi i modelli, gli snapshot della versione inattiva non vengono modificati dalle partite. La classifica tematica resta un calcolo live, non un archivio storico. Vedi `docs/QUALIFICAZIONE_R09C3A2.md`.

Collaudo locale R09C4B del 12/12/2026: 40/41 gruppi superati, tutti i test DBAL passati, lint Twig locale 24/27 (probabile cache obsoleta), lint Twig isolato passato. Audit browser: tipografia, quiz, classifiche, ripasso e abbandono passati fino al blocco nell’editor dovuto allo script statico non servito dal router temporaneo. R09C4B1 corregge i runner; ripetere entrambi i comandi prima di proseguire con R09C4C. Nessuna modifica runtime o migrazione. Vedi `docs/COLLAUDO_R09C4B1.md`. Non pubblicare prima dei gate restanti.

## Storico UX06A
# QuizPlatform — UX06A (sviluppo)

Baseline UX06. Correzioni mirate dopo il primo collaudo Windows: chiusura esplicita SQLite nel runner/autotest e conversione a INTEGER dei parametri di selezione RankingCenter. Nessuna migrazione; DB, .env.local e composer.lock conservati. Conservare eventuali dati locali più recenti.

## Avvio e collaudo
- Conservare vendor/ e i file locali di sviluppo; eseguire composer install solo se necessario.
- `python tools/test-all.py --full`
- `python tools/audit-browser-ux06.py`
- Inviare lo ZIP del rapporto browser da artifacts/, anche in caso di fallimento. Il runner usa un DB isolato.
- Stato: primo collaudo Windows UX06 ricevuto (27 gruppi passati, 1 fallito, EPUB opzionale saltato); Symfony/Doctrine/Twig e PRAGMA verificati, browser interrotto sulla classifica generale. UX06A da ricollaudare; vedi docs/UX06_BROWSER.md.

## Note storiche (non istruzioni per la baseline attuale)
Le sezioni successive descrivono gli incrementi al momento della loro creazione. Le istruzioni iniziali per creare un nuovo DB e generare il lock non si applicano alla versione locale già funzionante.

# QuizPlatform R09B
Baseline cumulativa R03B + scaffold Symfony 7.4 / PHP 8.4 / Doctrine / SQLite. Il prototipo R03B è invariato. Non è ancora un sito di quiz funzionante.
## Avvio locale (PowerShell)
Richiede PHP 8.4 aggiornato, Composer 2, estensioni pdo_sqlite, mbstring, xml, intl secondo le dipendenze. Eseguire dalla radice:
```powershell
composer install
php -r "echo bin2hex(random_bytes(32)), PHP_EOL;"
```
Creare `.env.local` con `APP_SECRET=<valore generato>` e `APP_ENV=dev`. Poi:
```powershell
New-Item -ItemType Directory -Force var
php bin/console about
php bin/console doctrine:migrations:migrate --no-interaction
php bin/console doctrine:query:sql "SELECT name FROM sqlite_master WHERE type='table'"
php -S 127.0.0.1:8000 -t public
```
Aprire http://127.0.0.1:8000/ (catalogo dinamico, inizialmente vuoto). Prototipo grafico: prototype/index.html. Non pubblicare in produzione. Composer e pdo_sqlite assenti nel container di sviluppo: installazione, boot, middleware e migrazione Doctrine non ancora eseguiti. Composer.lock verrà generato al primo install e va conservato. Test SQL indipendente: `python tools/test-schema-r04.py`; test contratto precedente: `php tools/test-session-r03a.php`. Non usare schema:update o migrations:diff. Vedi docs/DATABASE.md. R05 solo dopo gate locale R04.

## R05 — importazione in bozza
Dopo il gate R04, con Python 3 e lxml installato (`python -m pip install lxml`), dalla radice:
```powershell
python tools/import-epub-r05.py "C:\percorso\501 quiz sulla lingua italiana (Saro Trovato).epub" var/import-r05
python tools/test-import-r05.py "C:\percorso\501 quiz sulla lingua italiana (Saro Trovato).epub"
php bin/console app:catalog:import-draft var/import-r05/catalog.json
```
Consultare `var/import-r05/review.json`. Importare solo dati locali fidati. Non eseguire nuovamente sullo stesso libro: il comando rifiuta duplicati. Nessuna pubblicazione, nessun accesso alle bozze. R05: estrazione verificata, integrazione Symfony ancora da collaudare. Vedi docs/IMPORTAZIONE.md.

## R06A — catalogo pubblico
`python tools/test-catalog-r06a.py` verifica le query su dati sintetici. Dopo il gate locale, visitare `/`, `/libri` e `/libri/inesistente` (404). I libri importati in bozza non compaiono. Nessuna pubblicazione reale autorizzata. Consultare docs/CATALOGO.md.

## R06B — motore sessioni
Servizio interno predisposto, senza endpoint pubblici. Vedi docs/SESSIONI.md. Dopo Composer: `php tools/test-session-r06b.php`. Test nuovo non eseguito nel container.

## R06C — risposte e ripasso
Dopo Composer: `php tools/test-session-r06c.php`. Suite predisposta, non eseguita nel container. Nessuna route quiz pubblica. Consultare docs/SESSIONI.md.

## R07A — Google OIDC
Vedi docs/IDENTITA.md per configurazione e limiti. `php tools/test-identity-r07a.php` esegue i controlli puri. Il login reale e il runtime Symfony non sono collaudati; Composer e pdo_sqlite mancanti nel container.

## R07B — interfaccia quiz autenticata
Dopo il gate Composer, migrazioni e login Google, aprire un libro pubblicato, scegliere la modalità per argomento e giocare. Il profilo permette di riprendere la sessione. Vedi docs/INTERFACCIA_QUIZ.md. Test predisposti: `php tools/test-correction-r07b.php`, `php tools/test-web-r07b.php`, `php bin/console lint:twig templates`. Non eseguiti nel container. R08A prossimo: ranking cold-start.

## R08A — Ranking Engine
`php tools/test-ranking-r08a.php` e `python tools/test-ranking-sql-r08a.py` per test indipendenti. Dopo gate locale Composer/Doctrine e pubblicazione autorizzata del libro, `php bin/console app:ranking:rebuild 1` (sostituire 1 con ID effettivo). Nessuna classifica pubblica ancora. Vedi docs/RANKING_ENGINE.md. Non eseguito il comando nel container.

## R08B — classifiche
Percorsi `/classifiche`, `/classifiche/{slug}`, `/percorso/{slug}`. Test SQL: `python tools/test-ranking-r08b.py`. Test DBAL dopo composer install: `php tools/test-ranking-dbal-r08b.php`. Per ricalcolo dopo intervento editoriale, usare `php bin/console app:ranking:rebuild ID_LIBRO`; vedi docs/CLASSIFICHE.md. Nessun deploy prima del collaudo integrale.

## R08C — Progressi personali
Profilo, progressi per libro e storico paginato: vedi docs/PROGRESSI.md. `python tools/test-progress-r08c.py` verifica le query effettive; il rendering e l'integrazione DBAL/HTTP restano da collaudare. Nessuna modifica allo schema.

## R09A — Redazione
Configurare in `.env.local` la lista `EDITOR_GOOGLE_SUBJECTS` dei subject Google autorizzati (vuota = nessun redattore), quindi accedere a `/redazione` dopo il login. Consultare `docs/REDAZIONE.md` per approvazione, pubblicazione e ritiro. Test puri: `php tools/test-editorial-r09a.php`; test DBAL: `php tools/test-editorial-dbal-r09a.php` (non eseguito nel container). Nessuna pubblicazione automatica dei contenuti importati.

## R09B — Sicurezza e account
Eseguire la nuova migrazione prima dell'avvio; ora 15 tabelle applicative. Impostazioni in `/profilo/impostazioni`. Vedi docs/SICUREZZA_PRIVACY.md. Test `php tools/test-security-r09b.php` e `python tools/test-security-r09b.py`. Non distribuire in produzione prima di R09C.

## R09C1
Audit trasversale: leggere `docs/AUDIT_R09C1.md`. Nessuna modifica runtime; 192 controlli indipendenti e 49 lint PHP eseguiti. Gate integrazione aperto.

## UX06 — Audit browser reale (gate aperto)
Dalla radice, `composer install`, `python -m pip install playwright`, `python -m playwright install chromium`, quindi `python tools/test-all.py --full` e `python tools/audit-browser-ux06.py`. Il runner browser crea una copia isolata temporanea e usa solo dati sintetici, senza alterare il database di sviluppo. Inviare lo ZIP del rapporto generato in `artifacts/`. Vedi `docs/UX06_BROWSER.md`. Il gate reale non è stato eseguito nel container; l'autotest del runner non equivale a un collaudo HTTP.

## R09C4B — Recupero tipografico controllato
La release non altera il DB incluso. Dopo il collaudo full e le migrazioni pendenti, consultare `docs/TIPOGRAFIA_R09C4.md` per estrazione dell'EPUB, anteprima del comando `app:catalog:recover-typography`, applicazione esplicita con digest e ID redattore. Sono create soltanto nuove bozze: nessuna pubblicazione, nessun ritiro delle revisioni precedenti. Sul catalogo di riferimento 109 candidate (317 campi), sette da rivedere manualmente. Il comando usa JSON locale fidato; non reimportare il libro. Test DBAL nuovo da eseguire in locale.

## R09C4D — Importazione nuovi volumi (sviluppo locale)
Tre nuovi EPUB normalizzati (4.562 quesiti; 4.544 strutturalmente validi, 18 in revisione), cinque volumi già presenti conservati. Vedi `docs/IMPORTAZIONE_R09C4D.md`. Conservare il database locale, fermare il sito, eseguire le migrazioni e `python tools/load-books-r09c4d.py` (anteprima), quindi `python tools/load-books-r09c4d.py --apply --publish-development` per caricare e rendere giocabili i nuovi quesiti validi esclusivamente nell'installazione di sviluppo. `--apply` senza flag di pubblicazione importa solo bozze. Backup automatico. Non autorizza pubblicazione pubblica. Il DB distribuito resta invariato.

## R09C4E — Audit del catalogo
Registro puntuale delle otto fonti in `evidence/r09c4e/`; leggere `docs/AUDIT_CATALOGO_R09C4E.md`. Nessuna modifica runtime, né correzione dei contenuti, né migrazione. L'importazione locale resta quella di R09C4D; il database distribuito non contiene ancora i tre nuovi libri. Audit riproducibile con `python tools/audit-catalog-r09c4e.py CARTELLA_EPUB artifacts/audit-r09c4e`.
