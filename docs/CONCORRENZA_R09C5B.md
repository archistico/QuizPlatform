# R09C5B — Concorrenza e integrità transazionale

Baseline R09C5A (574 hash verificati). Il perimetro di gioco resta immutato: risposte chiuse, esercizi aperti sospesi. Il codice non cambia punteggi, soglie, contenuti o politiche di invalidazione.

## A02 — Connessioni

`SqliteMiddleware` riconosce la piattaforma del driver DBAL 3 invece di dipendere dalla presenza della chiave `driver` nei parametri di connect. Imposta e verifica `foreign_keys=1` e `busy_timeout=5000` per ogni apertura; se la verifica fallisce interrompe l'apertura. Non impone WAL in produzione: la scelta del journal resta da misurare in C5E, anche per la compatibilità con hosting e backup.

## A07 — Mutazioni

`SqliteWrite::run` è il punto comune delle mutazioni di Accounts, SessionEngine, RankingEngine (solo scritture), EditorialCatalog, DraftCatalogImporter, RevisionMedia, TypographyRecovery e MultiTypographyRecovery. L'UPDATE senza righe `UPDATE app_user SET id=id WHERE 0` acquisisce il writer lock prima di letture mutabili, senza modificare record. Il lock è globale per il file SQLite, non per singolo utente. Le letture pure mantengono le transazioni di lettura. I permessi editoriali sono verificati dopo il lock, inclusa pubblicazione del libro. Registrazioni con medesimo sub rimangono idempotenti; nickname concorrenti restano soggetti al vincolo di unicità. La chiusura/cambio sessione e lo snapshot competitivo partecipano alla stessa transazione.

Un errore DBAL retryable durante la sola acquisizione iniziale, dopo rollback, permette un secondo tentativo dopo 50 ms; ciascun tentativo può attendere fino a 5 secondi per il lock. Nessun replay del callback dopo acquisizione, nessun retry indipendente all'interno di transazioni annidate. Un errore al commit richiede cleanup; DBAL 3 può decrementare il contatore di nesting anche se SQLite ha ancora una transazione nativa aperta. Il ramo di errore tenta rollback nativo se necessario e scarta la connessione. Non è garantito che ogni errore di I/O sia retryable: nessun replay per errori non classificati. I conflitti di dominio e unicità non sono retryati. Il subscriber DatabaseBusyResponse restituisce HTTP 503 generico e Retry-After 2 per RetryableException non già gestite dai controller; non ritenta POST automaticamente. Rimangono da verificare errori HTTP concorrenti effettivi in C5C/C5E e le race lato sessione PHP, nonché l'eventuale cancellazione account tra il controllo del controller e una successiva lettura. Gli strumenti offline Python conservano i propri confini transazionali, non sono il runtime web.

Riferimenti tecnici della versione bloccata 3.10.7: https://github.com/doctrine/dbal/blob/3.10.7/src/Connection.php (transactional, commit, rollback); https://github.com/doctrine/dbal/blob/3.10.7/src/Driver/API/SQLite/ExceptionConverter.php (classificazione database locked). Verifica statica di compatibilità, non esecuzione DBAL.

## A08 — Vincolo persistente

Migrazione `Version20261212000907`: prima crea `one_open_session` (indice unico parziale su user_id WHERE status='open'), poi rimuove `one_open_competitive`, ridondante. La creazione dell'indice è anche la verifica atomica dei duplicati: se fallisce non scegliere arbitrariamente una sessione da eliminare o chiudere. La migrazione è transazionale e non ha downgrade distruttivo. Per controllare una copia più recente prima della migrazione:

```sql
SELECT user_id, COUNT(*) AS open_count FROM quiz_session
WHERE status='open' GROUP BY user_id HAVING COUNT(*) > 1;
```

Se sono presenti duplicati fermarsi e concordare una risoluzione esplicita, senza modificare lo storico. Il database incluso è già migrato attraverso gli stessi statement SQLite e registrazione della versione in una transazione; nessun eseguibile Doctrine l'ha migrato in questo ambiente. Tutte le 17 tabelle applicative e sqlite_sequence sono state confrontate integralmente; solo indice/schema e metadati delle migrazioni sono cambiati. Policy v2 conservata. Nessun nuovo contenuto importato/pubblicato. Se il database locale è più recente, non sovrascriverlo: fermare il server, backup coerente, controllare duplicati e `php bin/console doctrine:migrations:migrate --no-interaction`.

## Gate

- 25/25 controlli SQLite indipendenti, comprese due connessioni reali DELETE/WAL, attesa del writer e lettura dei dati appena committati, rollback, contesa al commit, tutte le combinazioni di modalità e migrazione non distruttiva in caso di duplicati. Non sono test PHP/DBAL.
- 41 gruppi cumulativi indipendenti passati, 0 falliti, 18 saltati (17 integrazione/console/Twig più EPUB facoltativo); lint PHP 94/94. Test DBAL nuovo predisposto: due connessioni e processo PHP concorrente, registrazioni/rename/cancellazione, lock e mancato replay, sessioni, permessi, commit in DELETE e subscriber 503. Non eseguito qui per assenza di vendor/Composer e pdo_sqlite. Richiede proc_open per il processo sintetico. `python tools/test-all.py --full` sul computer utente, in copia isolata. A02/A07/A08 implementate ma gate DBAL/HTTP aperti; non dichiararle chiuse in produzione. C5A è evidenza storica; le osservazioni dei vecchi difetti su fixture non sono test della nuova migrazione.
- Evidenze: `evidence/r09c5b/migration.json`, `concurrency.txt`, `regression.txt`. `.env.local` e `composer.lock` conservati. Prossimo C5C (sicurezza), poi C5D (equità), C5E (prestazioni), C6/C7.
