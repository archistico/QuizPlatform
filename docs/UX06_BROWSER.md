# UX06 / UX06A — Gate browser Symfony

## Stato UX06A
Primo collaudo locale UX06 ricevuto: PHP 8.5.1, Symfony 7.4.26, 27 gruppi passati, 1 fallito (autotest SQLite Windows), 1 opzionale saltato (EPUB); lint Twig 27/27. Migrazioni, PRAGMA foreign_keys=1 e busy_timeout=5000, rebuild e pagine pubbliche/private fino alla classifica generale verificati. L’audit HTTP è fallito su GET /classifiche/audit-ux06; il log incollato non indica lo status HTTP. Ciclo quiz browser non raggiunto.

UX06A corregge il mancato close delle connessioni sqlite3 (contextlib.closing mantiene commit/rollback con il context manager della connessione) e il confronto tra topic_id sintetico intero 0 e parametri stringa in RankingCenter. Difetto SQL riprodotto localmente; conferma HTTP ancora necessaria. Il runner include la classifica generale anche da anonimo e stampa status effettivo/atteso. Test aggiunti per chiusura connessione e selezione delle graduatorie con binding stringa; tre verifiche DBAL nuove da eseguire localmente. Nessuna migrazione.

## Stato storico UX06
UX06 introduce il runner di collaudo; non dichiara superato il gate HTTP. Nell'ambiente di preparazione mancano `vendor/autoload.php` e `pdo_sqlite`. Inoltre Chromium del container blocca le navigazioni HTTP di loopback (ERR_BLOCKED_BY_ADMINISTRATOR rilevato durante l'autotest); i controlli geometrici sono stati verificati con HTML sintetico e CSS in linea. Nessuna modifica applicativa, migrazione nuova o correzione UX non verificata in questa fase.

## Esecuzione Windows
Dalla radice QuizPlatform, con PHP 8.4+, pdo_sqlite, Composer e Python 3 disponibili:

```powershell
composer install
python -m pip install playwright
python -m playwright install chromium
python tools/test-all.py --full
python tools/audit-browser-ux06.py
```

Il server di sviluppo non è richiesto. Per ottenere un confronto hash stabile, chiudere eventuali sessioni di gioco sul database locale durante il test. Il runner avvia e termina un server PHP temporaneo su 127.0.0.1, porta libera. Per Chromium già installato è possibile impostare `CHROMIUM_PATH` al percorso dell'eseguibile. Non è necessario accedere con Google. Non usare il runner contro un ambiente pubblico o produttivo.

## Isolamento
Copia temporanea di sorgenti, config, template, assets e vendor; nessuna copia di `.env.local`, del database di sviluppo o delle evidenze editoriali. Segreto casuale, ambiente test, database `var/audit.db`, directory sessioni PHP dedicata. Si applicano tutte le migrazioni reali tramite console Symfony (tre da R09C3A2). Le sessioni sintetiche (due account) sono create offline con PHP CLI e sono utilizzabili solo nella copia locale: nessuna route di login di test aggiunta al progetto. Il formato di sessione Symfony effettivo resta da verificare in integrazione. Le richieste browser fuori dal server di audit sono bloccate. La copia temporanea viene eliminata al termine; viene controllata l'identità byte per byte di `var/app.db`, eventuali sidecar SQLite, `.env.local` e `composer.lock` del progetto originale. Se il sito locale modifica questi file durante il test, il gate fallisce anche se la modifica è esterna al runner.

Fixture: un libro, una macroarea, tre argomenti, 21 quesiti, una domanda con 15 alternative; 32 utenti sintetici, 30 già qualificati nella classifica tematica con 300 risposte. Il primo utente di audit può raggiungere il 31° posto con nove risposte corrette. Il secondo esegue un percorso mobile e verifica l'isolamento. Nessun contenuto originale dei libri o dato Google è utilizzato.

## Copertura prevista
- Boot HTTP, migrazioni, verifica PRAGMA via connessione Doctrine, lint Twig, rebuild ranking.
- Homepage, biblioteca, libro, login anonimo, profilo, impostazioni, progressi, storico, percorso competitivo, redazione, dettaglio editoriale e classifiche.
- Avvio diretto, refresh, ripresa, conflitto di sessione, correzione PRG, avanzamento fino ai risultati, switch fallito (rollback), switch riuscito, domanda da 15 alternative, ripasso, abbandono, isolamento utenti.
- R09C3B: editor di 15 alternative, spostamento, rimozione della risposta corretta, aggiunta, salvataggio e approvazione esplicita; verifica della revisione storica immutata.
- Ricerca e filtri combinati, posizione personale oltre la prima pagina, salto alla propria riga, navigazione mobile effettiva.
- Screenshot full page a 320/375/768/1440 px; controllo overflow, etichette dei campi, altezza dei comandi, spazio nei form a stack, struttura principale, CSS e skip link da tastiera. Non sostituisce WCAG, revisione visiva umana o test di sicurezza completi.

## Esito e consegna
`artifacts/ux06-browser-<timestamp UTC>/` contiene `report.json`, `report.md`, log di migrazione/PRAGMA/Twig/rebuild/server, screenshot e, se possibile, screenshot del punto di errore. Accanto viene creato uno ZIP con lo stesso nome. Usare `--output` con una nuova cartella per scegliere il percorso. Stati: `passed` (exit 0), `failed` (exit 1), `blocked` (exit 2). Un blocco prerequisiti non viene presentato come esecuzione browser. Un fallimento interrompe le azioni dipendenti, mantenendo le evidenze raccolte. Il report include solo dati sintetici. Inviare lo ZIP del rapporto, non credenziali, cookie o il database locale. 

## Verifica manuale aggiuntiva sul catalogo reale
Dopo il runner, avviare normalmente la propria installazione e verificare con il proprio account di sviluppo: titolo dei sei libri, argomenti lunghi, ricerca delle 225 classifiche, filtro Le mie, gestione di una sessione già aperta, visualizzazione della domanda con molte alternative, storico e impostazioni. Il login Google reale e gli aspetti specifici del catalogo reale non sono esercitati dal runner isolato. Non è richiesto cancellare o ricreare il database di sviluppo.

## Autotest del runner
`python tools/test-audit-ux06.py` (fixture SQLite, isolamento, sessione nativa, report); `python tools/test-audit-ux06.py --browser` aggiunge i controlli geometrici su fixture HTML, anche con difetti intenzionali. L'autotest non avvia Symfony. UX06 resta aperto fino all'esecuzione locale del runner reale e alla revisione degli screenshot.
