# R09C1 — Audit trasversale e gate di collaudo

Baseline R09B: 154 hash verificati; nessuna modifica applicativa in questo incremento. L'audit è statico e parziale, non un penetration test. Priorità P0 = blocca beta; P1 = da risolvere prima del lancio; P2 = miglioramento. I rischi indicati come ipotesi necessitano di riproduzione integrata.

| ID | Priorità | Stato | Evidenza / rischio | Criterio di chiusura |
|---|---|---|---|---|
| A01 | P0 | Ambiente | composer assente, pdo_sqlite assente; composer.lock assente. | Installazione riproducibile, lock versionato, composer audit, boot e migrazioni reali. |
| A02 | P0 | Rischio da verificare | SqliteMiddleware::connect condiziona PRAGMA al parametro driver; il driver potrebbe ricevere parametri senza tale chiave. | Attraverso il container Symfony verificare foreign_keys=1 e busy_timeout=5000 su ogni connessione; correggere se necessario. |
| A03 | P0 | Confermato staticamente | SessionEngine::current/answer rifiutano revisione ritirata; pending non la salta. L'abbandono è disponibile ma chiude anche i quesiti validi residui. | Ritiro durante quiz: uscita o sostituzione neutrale, nessuna penalità per quesito invalidato, storico coerente. |
| A04 | P0 | Confermato staticamente | DraftCatalogImporter conserva solo testo; prompt_html e HTML alternative restano nello staging. | Conservare markup ristretto, roundtrip EPUB/DB/Twig; test XSS e 113 domande con corsivi. |
| A05 | P0 | Politica aperta | EditorialCatalog::publishRevision lascia precedenti revisioni published; evidence.sql le considera valide. Una modifica sostanziale può mantenere esiti non comparabili; dopo ritiro e ripubblicazione first_exposure impedisce nuovo tentativo competitivo. | Distinguere refuso e invalidazione sostanziale; definire politica per prime esposizioni e ricalcolo; test di transizione. |
| A06 | P0 | Gate statistico | LocalRanking cold-start misura correttezza, non difficoltà. La selezione libera può premiare scelta strategica dei temi. | Simulazioni mirate con difficoltà eterogenea, omissione e scelta opportunistica; decisione esplicita sul rischio residuo. |
| A07 | P1 | Rischio da verificare | Accounts::register legge prima di acquisire writer lock; collisioni SQLite in registrazioni concorrenti. EditorialCatalog::write verifica permessi prima del lock. | Test con due connessioni e retry controllato; nessun account duplicato o errore non gestito. |
| A08 | P1 | Confermato | Unicità sessione aperta nel servizio, indice DB solo competitive. | Vincolo coerente con politica adottata, migrazione e test concorrenti. |
| A09 | P1 | Confermato | EditorialCatalog::questions lega segnalazioni a slug e file R05; nessun esito persistente per anomalia. | Registro per libro/domanda/import, risoluzione esplicita e tracciabile. |
| A10 | P1 | Confermato | Account cancellato: nuova registrazione con stesso sub consente nuovo percorso. | Decisione privacy/antielusione, senza conservare identificativi senza base e durata definite. |
| A11 | P1 | Confermato | book-board e topic-board LIMIT 100 possono troncare pari merito. | Paginazione stabile, posizione condivisa e accesso alla propria posizione. |
| A12 | P1 | Gate operativo | GoogleOidc, cookie prod, CSRF, header, backup e rate limiting non verificati end-to-end. | Test reali OIDC, sessione scaduta, replay, CSRF, isolamento, HTTPS e proxy; limitazione richieste. |
| A13 | P1 | Confermato | QuizEngine::results conta competitiveEvidence senza filtrare revisioni ritirate, diversamente da evidence.sql. | Distinguere esiti storici da evidenze attualmente valide nell'interfaccia. |
| A14 | P1 | Gate editoriale | 37 difformità, 10 soluzioni sospese; diritti di diffusione e approvazione di tutti i contenuti da verificare. | Approvazione dell'autore e autorizzazione alla pubblicazione documentate. |
| A15 | P1 | Gate privacy | Informativa, retention, backup, account deletion e registro redattori non ancora consolidati. | Definire responsabilità, conservazione, ripristino e verifica cancellazione. |
| A16 | P2 | Confermato | Mapping ORM parziale; schema SQL canonico. | Vietare schema:update e migrations:diff automatici; chiarire ruolo ORM. |
| A17 | P2 | Confermato | Classifica tematica formula SQL fissa non vincolata alla versione PHP; rischio divergenza futura. | Parità formula PHP/SQL e versione esplicita prima di evolvere algoritmo. |

## Sequenza di lavoro

R09C2: preflight e runner riproducibile, dipendenze/lock e database di test isolato. R09C3: boot, migrazioni, integrazione reale e correzioni A02/A03/A05/A07/A08/A13. R09C4: navigazione browser, markup e accessibilità (A04). R09C5: sicurezza, concorrenza, equità e prestazioni (A06/A10/A12). R09C6: documentazione, decisioni editoriali e privacy. R09C7: beta solo dopo chiusura P0 e accettazione esplicita degli eventuali P1 residui. Nessun deploy pubblico prima dei gate editoriali e privacy.

## Verifiche di questo incremento

Vedi evidence/r09c1-regression.txt e r09c1-lint.txt. 179 controlli cumulativi precedenti più 13 controlli EPUB = 192 (non sommare le suite SQL richiamate internamente). 49 file PHP lintati. Le prove DBAL, Symfony, Twig e browser runtime non sono state eseguite. Nessuna correzione runtime in R09C1: baseline preservata per rendere misurabili le successive correzioni.

## Aggiornamento UX06A
Evidenza fornita dall’utente nel primo collaudo Windows: Symfony 7.4.26/PHP 8.5.1 avviato, migrazioni eseguite, PRAGMA foreign_keys=1 e busy_timeout=5000 letti dalla connessione Doctrine, 27 Twig validi; A02 verificato nella configurazione di test, non su ogni ambiente futuro. A01 parzialmente risolto (lock e runtime locale); audit dipendenze e deploy aperti. A11 paginazione implementata e test DBAL UX04 passati nella baseline UX06; difetto di selezione della classifica generale corretto in UX06A, conferma HTTP necessaria.

Aggiornamento R09C4A/A04: implementato il roundtrip ristretto import/editor/render con migrazione additiva e validazione PHP dei 2505 frammenti EPUB. Recupero dei dati esistenti, test DBAL e Twig/browser ancora aperti. Non dichiarare A04 chiuso.
