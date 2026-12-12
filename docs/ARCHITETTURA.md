# Architettura applicativa corrente — R09C6C1

Symfony 7.4 / PHP ^8.4 / Twig / SQLite. Applicazione server-rendered, CSS e JavaScript nativi; non richiede un frontend Node in produzione. L'inventario statico storico è in `evidence/r09c6b1/inventory.json` nell’archivio separato. Questo documento descrive responsabilità attuali, non certifica l'assenza di difetti.

## Mappa dei componenti

| Area | Componenti principali | Persistenza e interfaccia |
|---|---|---|
| Catalogo | `src/Catalog/PublicCatalog.php`, `src/Controller/HomeController.php` | `database/catalog/`, `templates/catalog/` e home; solo pubblicati validi. |
| Identità/account | `src/Identity/`, `src/Controller/IdentityController.php`, `src/Controller/AccountController.php` | Account identificato da Google sub, nickname pubblico, sessione PHP, CSRF, timeout e cancellazione. |
| Quiz | `src/Quiz/SessionEngine.php`, `src/Quiz/QuizPlay.php`, `src/Controller/QuizController.php` | `database/quiz/`, `templates/quiz/`; assegnazioni, esposizioni, risposte, correzione, ripasso e abbandono. |
| Ranking | `src/Ranking/`, `src/Controller/RankingController.php` | `database/ranking/`, `templates/ranking/`; score e qualificazione versionati, snapshot libro e temi live. |
| Progressi | `src/Progress/PersonalProgress.php`, `src/Controller/ProgressController.php` | `database/progress/`, `templates/progress/`; ultima risposta effettiva, recupero errori, storico paginato. |
| Redazione/import | `src/Editorial/`, `src/Import/DraftCatalogImporter.php`, `src/Controller/EditorialController.php`, `src/Command/` | Bozze, approvazione esplicita, ritiro, audit, import locali; `templates/editorial/`. |
| Contenuto | `src/Content/`, `src/Twig/InlineTextExtension.php`, `src/Controller/QuizMediaController.php` | Markup inline validato; PNG/JPEG privati associati alla revisione, query `database/media/visible.sql`; recupero tipografico. |
| Infrastruttura | `src/Infrastructure/`, `config/` | PRAGMA, transazioni writer-first, sicurezza HTTP, rate limit locale, policy produzione. |
| Schema | `database/schema-*.sql`, `migrations/`, `src/Entity/` | SQL canonico; mapping ORM limitato a Book/MacroArea/Topic, operazioni applicative DBAL. |
| Presentazione | `templates/`, `public/assets/style.css`, `public/assets/editorial-options.js`, `src/Twig/ActiveQuizExtension.php` | Form HTML e rendering Twig; prototipo `prototype/` non è il runtime. |

## Flussi e invarianti da preservare nel refactoring

```text
HTTP -> controlli infrastrutturali -> controller + CSRF/identità
     -> servizio applicativo -> DBAL / SQL -> SQLite
     -> Twig + asset pubblici (nessuna soluzione anticipata)
```

Il quiz assegna revisioni precise; l'assegnazione non è esposizione. La prima esposizione si registra prima di mostrare la domanda; il refresh GET non la duplica. Una risposta confermata è immutabile; l'abbandono conta solo le omissioni delle domande già esposte. La sessione è monotematica; esiste un solo open per utente, garantito anche dall'indice `one_open_session`. Il ripasso non genera nuove evidenze competitive. Il ritiro neutralizza le evidenze senza cancellare lo storico; la diversa politica per correzioni sostanziali è A05, non risolta.

Il ranking usa le evidenze ammissibili, non tutte le risposte; la policy v2 cambia le soglie rispetto a v1, non la formula. Le classifiche tematiche sono live e gli snapshot per libro versionati. QuizPlay coordina aggiornamento del ranking e mutazione del quiz tramite i servizi nella stessa transazione; non separare arbitrariamente i due passaggi. Preservare la parità centro/dettaglio e la gestione dei pari merito a sei decimali.

Una mutazione deve ottenere il writer lock prima di letture mutabili; `SqliteWrite` coordina le transazioni e non ripete mutazioni già avviate. Ogni connessione ha foreign key e busy timeout. Non imporre WAL senza misura/decisione. Le migrazioni esplicite rappresentano lo schema; vietati `doctrine:schema:update --force` e `doctrine:migrations:diff` automatici.

Il markup autorizzato è separato dal testo semplice. Le immagini BLOB sono legate a revisioni e slot, autorizzate per assegnazione esposta/risposta confermata. L'editor testuale blocca la modifica/approvazione delle revisioni illustrate per non perdere asset: è una limitazione conosciuta, non un editor completo. Il registro `config/editorial-review-r05.json` è la sola risorsa trasferita dalle evidenze al runtime redazionale e al pacchetto produzione. Le directory storiche data/evidence non sono più dipendenze runtime.

## Priorità per C6B

C6B1 ha introdotto `App\Infrastructure\SqlQuery`, enum delle 14 query operative esterne: unico loader, SQL invariati, nessuna cache. La ricognizione e le attività residue sono in `REVISIONE_CODICE_R09C6B1.md`.

Revisionare responsabilità e accoppiamento di SessionEngine/QuizController, RankingEngine/Leaderboard/RankingCenter e query, poi redazione/tipografia, identità/infrastruttura. Misurare complessità e duplicazione effettiva; distinguere duplicazioni intenzionali (versioni di policy, test storici, migrazioni) da duplicazioni pericolose. Preferire cambi piccoli, con test mirati e gate cumulativo; nessuna riscrittura generale. Verificare che ogni servizio e risorsa classificati come candidati alla rimozione non siano usati da container DI, route, CLI, Twig, strumenti, test, SQL o generatore produzione. Non cancellare sulla sola base di una ricerca testuale.

## Coordinamento dei casi d’uso (R09C6B2)

`QuizController` gestisce HTTP, autenticazione, CSRF, esposizione POST e redirect GET. `QuizPlay` coordina le mutazioni attraverso `SessionEngine` e `RankingEngine`, mantenendo le stesse transazioni e gli stessi callback di prima. Il cambio di sessione conserva la transazione esterna di `SessionEngine`: chiusura, omissione, aggiornamento dello snapshot e apertura del nuovo quiz sono atomici. `EditorialAudit::record` scrive nella connessione e transazione del chiamante; non verifica i ruoli né apre o committa transazioni. I quattro servizi redazionali mantengono le autorizzazioni originali. I tool Python offline mantengono la loro procedura distinta.

## Contratto delle query (R09C6B3)

La selezione delle domande nuove usa `database/quiz/select-questions.sql` tramite `SqlQuery::QuizSelectQuestions`, quindicesima risorsa. Il testo SQL base è identico alla stringa precedente; filtro competitivo, filtro ripasso, ordine casuale e limite 10 restano in SessionEngine. La parità della popolazione ammissibile è verificata con catalogo, progressi, ranking evidence e centro classifiche, senza equiparare le risposte storiche alle revisioni correnti. La rimozione ORM è solo una candidata: le tre entità non sono referenziate nei servizi, ma configurazione/migrazioni/CLI dipendono dall'infrastruttura Doctrine. Nessun cambiamento a Composer o schema senza collaudo con vendor.

## Frontend (R09C6C1)

23 pagine con layout base e titolo specifico, tre frammenti e un layout (27 file Twig). I link e i pulsanti ripetuti in catalogo, profilo e classifiche hanno nomi accessibili contestuali; testo visibile e payload HTTP invariati. Il titolo della domanda espone soltanto posizione e totale. Il registro editoriale dichiara lo scope delle intestazioni. Il CSS unico mantiene token, tipografia, layout e breakpoint; rimosse due regole di una progress bar non nativa inutilizzata e il selettore di un pulsante aria-pressed non utilizzato. Stili media e aiuto editoriale riportati nelle sezioni pertinenti. Nessuna modifica al JavaScript o ai servizi. Non rimuovere frammenti o selettori potenzialmente usati senza verifica; le duplicazioni di markup con significati diversi restano separate.
