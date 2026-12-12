# R09C5D2A — Correzioni dopo il collaudo Windows

## Riscontro del collaudo locale (12 dicembre 2026)
Log fornito dall'utente: PHP 8.5.1, Symfony 7.4.26, 60 gruppi PASS, 2 FAIL, 1 SKIP facoltativo. Twig 27/27. Le due suite fallite sono `test-concurrency-dbal-r09c5b.php` e `test-security-http-r09c5c.php`. Il log non mostra l'esecuzione di `design-equity-r09c5d2.py`: non attribuire al collaudo la verifica della fase D2. Il nuovo pacchetto parte dalla baseline integrale D2, non retrocede a D1.

## Correzione applicativa: commit SQLite
Il test reale arriva alla contesa durante COMMIT in modalità DELETE journal. DBAL passa un SQLSTATE testuale (HY000) al costruttore dell'eccezione, che richiede un intero. Il TypeError interrompe il cleanup nel codice precedente; i warning di unlink sono coerenti con una connessione/transazione ancora aperta, ma la loro causa esatta su Windows resta da confermare.

`SqliteDriverFailure` conserva l'eccezione originale e lo SQLSTATE e separa il codice nativo SQLite (`PDOException::errorInfo[1]`). I codici primari BUSY (5) e LOCKED (6), compresi quelli estesi, diventano `LockWaitTimeoutException`; il solo HY000 non è sufficiente a identificare contesa. Gli altri errori driver sono normalizzati con codice intero e delegati al convertitore DBAL; gli errori DBAL già convertiti conservano identità, sottotipo e contesto. Nessuna modifica di vendor o lock.

`SqliteWrite` esegue rollback/chiusura prima della conversione dopo un commit fallito: il contatore DBAL può essere già a zero, ma la transazione PDO ancora attiva. Non ripete mai una mutazione avviata. Il retry resta limitato alla sola acquisizione del lock. Se il cleanup stesso fallisce, l'errore non autorizza replay; la connessione viene scartata. La prova DBAL reale mantiene tutti i controlli precedenti, verifica un writer indipendente dopo il commit fallito e aggiunge il caso di vincolo FK differito (non retryable). Cleanup dei file temporanei Windows con chiusura, rilascio riferimenti e attesa limitata; file residui non ignorati e causa primaria non mascherata.

Riferimenti tecnici consultati (sorgenti delle versioni pertinenti):
- https://github.com/doctrine/dbal/blob/3.10.7/src/Exception/DriverException.php
- https://github.com/doctrine/dbal/blob/3.10.7/src/Driver/API/SQLite/ExceptionConverter.php
- https://github.com/doctrine/dbal/blob/3.10.7/src/Driver/PDO/PDOException.php
- https://github.com/doctrine/dbal/blob/3.10.7/src/Connection.php
- https://github.com/php/php-src/blob/php-8.5.1/ext/pdo/pdo_dbh.c
- https://github.com/php/php-src/blob/php-8.5.1/ext/pdo_sqlite/sqlite_driver.c

## Correzione del test OpenSSL
Il test RSA non riusciva a generare la chiave perché l'openssl.cnf di Scoop rinviava alla sezione `v3_ca` mancante o non valida. Il nuovo helper di test genera una configurazione minima nel percorso temporaneo già isolato, passandola esplicitamente sia a `openssl_pkey_new` sia a `openssl_pkey_export`; nessuna modifica a PHP, Scoop, ambiente globale o codice OIDC. La chiave RSA 2048 bit è effimera, non viene salvata in archivio. I quattro controlli OIDC reali (token valido, nonce errato, firma alterata, algoritmo errato) non sono rimossi né sostituiti con stub. La nuova prova indipendente verifica la generazione e firma RSA reali anche con `OPENSSL_CONF` difettoso.

## Verifiche e limiti
- 611/611 hash della baseline prima delle modifiche.
- 21 controlli del confine DBAL mediante doubles isolati, usando il codice applicativo effettivo. Non equivalgono a PDO/DBAL reale.
- 8 controlli RSA reali; ripetuti avviando PHP con un openssl.cnf deliberatamente difettoso. Senza configurazione esplicita, la generazione di chiave fallisce; con helper passa.
- Runner indipendente interrotto per timeout del container all'inizio del 23° gruppo Python. Primi 22 gruppi positivi, rimanenti 7 Python + self-test soglie + 15 gruppi PHP eseguiti separatamente (45 gruppi complessivi, senza fallimenti). Lint 105/105 separato. Evidenze in `evidence/r09c5d2a/`.
- DB, `.env.local`, `composer.lock`, schema, ranking e contenuti invariati byte per byte; integrità SQLite OK, 0 violazioni FK, 7 migrazioni già registrate, v2 attivo.
- Container PHP 8.4.24, senza pdo_sqlite e vendor; 16 suite di integrazione e 2 controlli console/Twig della nuova release non eseguiti qui. Il log utente precedente conferma i gruppi non falliti di quella release, non il successo della correzione. Il gate resta aperto per le due suite corrette e il collaudo cumulativo.

## Collaudo
Estrarre il pacchetto completo in una nuova cartella, conservare l'eventuale database locale più recente (backup a sito fermo), installare le dipendenze dal lock se necessario. Nessuna nuova migrazione o attivazione del ranking.

`python tools/test-all.py --full`

Sono previsti 65 gruppi eseguibili e uno skip facoltativo EPUB nel runner attuale. Non si presume che siano passati fino a riscontro. Non serve cambiare openssl.cnf per il test. Il pacchetto sorgente produzione C5C precedente è superato dalla correzione applicativa: rigenerarlo con il builder quando necessario, senza usarlo come beta.

## Prossimo incremento
R09C5E1 (audit prestazioni) dopo conferma delle correzioni; D3 resta sospeso in attesa di decisione esplicita, esercizi aperti sospesi. A02/A07/A08: collaudo locale parziale, commit rollback in attesa di riconferma; A12: suite HTTP/OIDC in attesa di completamento. Nessuna nuova funzionalità.
