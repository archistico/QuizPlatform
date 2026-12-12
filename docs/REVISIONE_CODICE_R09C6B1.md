# R09C6B1 — Revisione del codice: accesso alle query SQL

Baseline R09C6A, ultimo full locale D2A 65/0/1. Primo lotto C6B; non è una certificazione dell'intero codice. Nessuna modifica delle regole o del perimetro del prodotto.

| Area | Riscontro nel sorgente | Decisione |
|---|---|---|
| Catalogo | `PublicCatalog` carica tre risorse SQL con un helper locale. | Loader comune; query e parametri invariati. |
| Quiz | `SessionEngine` combina selezione, stato, persistenza e proiezioni; `QuizController` coordina anche il ranking in `answer`, `abandon`, `switchQuiz`. | Centralizzare due risorse esterne; estrarre orchestrazione in un lotto successivo dopo test di rollback. |
| Ranking | `RankingEngine`, `Leaderboard`, `RankingCenter` leggono file separatamente. Dettaglio costruito dalla CTE del board e dal suffisso `board-detail.sql`; `context()` usa una transazione di lettura. | Loader unico; preservare marker, concatenazione, parametri, snapshot, policy e formule. |
| Progressi | `PersonalProgress` ha helper analogo e aggrega statistiche in PHP. | Loader unico; mantenere distinzione apprendimento/competizione. |
| Media | `RevisionMedia` riutilizza `visible.sql` per metadati e bytes, con verifica contestuale dei permessi. | Loader unico; invariati query autorizzativa, filtro di fase, validazione contenuto. |
| Redazione/tipografia | `EditorialCatalog`, `TypographyRecovery`, `MultiTypographyRecovery`, `RevisionMedia` ripetono inserimenti audit. I due recovery hanno contratti e digest differenti; il legacy non prefiltra esplicitamente le revisioni con media, ma il trigger `revision_media_guard_successor` impedisce il successore. | Centralizzare `close-withdrawn.sql`; valutare audit comune e guardia preventiva legacy in C6B2. Non eliminare la CLI legacy. |
| Identità | `CurrentAccount::requireId` aggiorna last_seen; `ActiveQuizExtension::active` e controller possono chiamarlo nella stessa richiesta. `Accounts` usa `SqliteWrite`. | Non introdurre cache identità senza definire durata e revoca; misurare chiamate duplicate in C5E. |
| Infrastruttura | `SecurityHeaders` imposta no-store e no-referrer globalmente, alcuni controller anche localmente; `SqliteWrite` gestisce lock e rollback già collaudati. | Non rimuovere difese HTTP locali né modificare lock in questo lotto. |
| Importazione | `DraftCatalogImporter` e loader offline hanno contratti distinti; il registro R05 è una dipendenza del runtime redazionale. | Non eliminare strumenti per sola somiglianza testuale. |

## Intervento eseguito

`App\Infrastructure\SqlQuery` è un enum di 14 risorse SQL operative. `read()` restituisce il contenuto senza trasformazioni. Non introduce cache, accessi a path forniti dal client, dipendenze esterne o configurazione DI. La gestione di file mancanti mantiene il messaggio previsto dal chiamante. Il caricamento dei file JSON, dei contatori rate limiting e delle migrazioni resta separato. Gli otto servizi modificati mantengono firme pubbliche, parametri DBAL, transazioni e statement SQL. Gli helper privati di `Leaderboard` e `PersonalProgress` ora accettano l'enum, mentre l'helper di `PublicCatalog` è stato eliminato.

## Duplicazioni SQL da non confondere

- Catalogo pubblico e selezione delle nuove domande usano l'ultima revisione **pubblicata** e verificano almeno due alternative e una chiave univoca.
- Redazione e recupero tipografico devono invece osservare anche le bozze e l'ultima revisione in assoluto.
- Una sessione già assegnata conserva il riferimento alla revisione esposta; le evidenze ritirate sono neutralizzate. Non sostituire quella revisione con l'ultima pubblicata in fase di correzione.
- Ranking e progressi non hanno la stessa popolazione: ranking usa prima esposizione competitiva e risultati validi; apprendimento usa l'ultima risposta effettiva. Confrontare con fixture di parità prima di estrarre qualsiasi CTE comune.

## Gate e seguito

Il test `tools/test-sql-query-r09c6b.php` è inserito nel runner cumulativo: enum completo, parità byte dei file, rifiuto di nomi inesistenti, nuova lettura dopo variazione, errore su risorsa mancante in una copia isolata. I log delle regressioni e l'inventario sono in `evidence/r09c6b1/`. Test PHP/SQL indipendenti e lint non sostituiscono le integrazioni DBAL/Symfony con vendor e pdo_sqlite, non disponibili nel container. Full locale aperto.

C6B2: orchestrazione delle mutazioni quiz/ranking e audit redazionale, con separazione delle responsabilità e test di rollback. C6B3: valutazione di ridondanze SQL, query di presentazione e codice non referenziato, misurando prima i rischi e i costi; possibile raccordo con C5E. Nessuna nuova funzionalità.

## R09C6B2 — casi d’uso e audit

Implementati `QuizPlay` e `EditorialAudit`. Il controller non dipende più dal ranking; i quattro casi d’uso delegano alle medesime funzioni precedenti. Otto inserimenti PHP redazionali passano per il writer comune; il timestamp UTC, i riferimenti e le azioni restano invariati. Le autorizzazioni e il rollback rimangono nel servizio chiamante; il writer rifiuta l’uso al di fuori della transazione. Nessuna modifica alle query, allo schema, alle route, ai template o alle regole competitive. Non sono stati unificati i loader offline Python o le procedure di pubblicazione diverse. I test double verificano i callback, non la persistenza effettiva. Il test DBAL dedicato richiede collaudo locale.

## R09C6B3 — contratti SQL e dipendenze

| Ambito | Riscontro | Decisione |
|---|---|---|
| Selezione nuove domande | Stesso predicato corrente in catalogo, selezione, progressi, ranking evidence, centro e tema. | Estratta la stringa base di SessionEngine in `database/quiz/select-questions.sql` senza variazioni. Test di popolazione su 247 temi e 12.454 domande ammissibili. |
| Storico | `results.sql` controlla revisione assegnata e revisione corrente per il flag competitivo; progressi contano ultima risposta effettiva non omissione. | Preservare i due significati. |
| Redazione | La query di pubblicazione del libro conta revisioni pubblicate valide, non necessariamente l'ultima pubblicata. La query di risposta verifica una chiave, non il numero di opzioni. | Differenze da valutare separatamente su dati anomali; nessuna correzione di policy implicita. |
| Ranking | Formula/threshold replicati tra query e LocalRanking; test preesistenti di parità. | Conservare policy e contratti; valutare viste/CTE condivise e indici in C5E con misurazioni e parità. |
| ORM | Book, MacroArea, Topic sono mapping di metadata; nessuna chiamata EntityManager/getRepository nei servizi. | Candidata rimozione dopo prova di installazione, comandi Doctrine e migrazioni da zero; non rimuovere ora. |
| Metodi | Ricerca lessicale: nessun metodo privato senza altra occorrenza locale; route, listener, middleware, media attach e helper pubblici hanno possibili consumatori dinamici o test. | Nessuna cancellazione non dimostrata; non è una call graph completa. |

`test-query-contract-r09c6b3.py` verifica gli edge case di revisioni, opzioni e visibilità, esposizione pratica, isolamento utente, parità con catalogo/progressi/evidence e centro sul DB effettivo. Il confronto non usa il campionamento casuale per poter osservare la popolazione completa. Non sostituisce le prove DBAL. Il test fissa l'hash della query estratta per rilevare modifiche accidentali: una futura variazione motivata richiede aggiornamento del contratto. Nessuna vista, migrazione o modifica alle dipendenze; costo e piano di esecuzione restano C5E.
