# R09C4F2 — Recupero tipografico integrato e staging multi-libro

## Baseline e stato
Partenza R09C4F1 (503/503 SHA-256); il collaudo full locale di F1 non è stato ancora esplicitamente confermato. `var/app.db` resta la copia esatta fornita dall'utente, già migrata (5 migrazioni), policy `local-cold-v2`, 6 libri e 7.912 domande. Nessuna nuova migrazione o modifica alle partite. Difesa, Docente e Funzionari sono ancora da caricare nel DB distribuito con R09C4D. Non sostituire un DB locale più recente. Nessuna bozza creata o pubblicata nel DB distribuito.

## Completamento dell'inventario
`tools/complete-typography-r09c4f2.py` integra il registro congelato F1, verificando l'hash del DB di riferimento e delle otto fonti. Per Cinema Vero/Falso, Intruso e Matching riconcilia la parte originaria del prompt e le alternative ordinate, preservando il prefisso/suffisso applicativo. Per le alternative condivise verifica l'intero gruppo in ordine con le lettere della fonte (alfabeto che salta J/K), non associa per somiglianza. Recuperati 130 allineamenti, senza ulteriori campi tipografici significativi in questi esercizi. L'Intruso richiede un nome e una lista di alternative univoci nel documento; le chiavi rimangono quelle già verificate da E1. Restano 8 allineamenti non risolti: Cinema Hayao Miyazaki (1), Difesa 11/37 e 16/36, Funzionari amministrativo 204, 412, 826, 1032 e costituzionale 450. Non inferire la tipografia mancante.

Spiegazioni: recupero da MiC e Docente, esattamente dopo il marcatore numerato e la lettera della soluzione; capitolo 2 MiC contiene 100 soluzioni in due paragrafi, separati tramite marcatori espliciti. La spiegazione deve coincidere con il testo già registrato dopo normalizzazione degli spazi e la chiave deve coincidere. Tutte le 1.297 spiegazioni non flaggate (997 MiC + 300 Docente) corrispondono; 149 campi tipografici utili. Non importare nuove spiegazioni, non correggere quelle esistenti, non utilizzare le soluzioni testuali degli altri libri come spiegazioni in assenza di una corrispondenza esatta. Esclusi i tag che evidenziano soltanto spazi, nessun markup già esistente sovrascritto. Il grassetto uniforme di impaginazione resta escluso dal recupero. Non viene implementata una cascata CSS completa.

| Libro | Candidate | Di cui con enfasi alternativa (hold) | Senza hold |
|---|---:|---:|---:|
| 501 lingua italiana | 107 | 70 | 37 |
| 501 amanti dei libri | 206 | 115 | 91 |
| Carabinieri | 1 | 1 | 0 |
| MiC | 111 | 0 | 111 |
| Cinema | 490 | 0 | 490 |
| Docente (staging import) | 40 | 0 | 40 |
| Totale | 955 | 186 | 769 |

1.511 campi tipografici, inclusi 149 nelle spiegazioni. Due candidate F1 non sono più candidate perché i tag non contengono caratteri visibili. 186 domande con variazioni nelle alternative richiedono revisione umana per scongiurare suggerimenti involontari della soluzione: scelta prudenziale tecnica; non implica che tali alternative rivelino davvero la risposta. Il comando batch esclude l'intera domanda se modifica una qualsiasi alternativa, anche in assenza del flag. L'editor ordinario resta disponibile per revisionarle. La tipografia stessa potrebbe influire sul significato: anche le bozze create dal batch devono essere approvate esplicitamente prima della pubblicazione.

## Comando amministrativo (solo locale, nessun endpoint web)
Usa esclusivamente `evidence/r09c4f2/candidates.json`, inventario fidato locale derivato dalle fonti (le impronte non sono una firma dell'editore). Il file va mantenuto privato, così come i DB, le fonti e le soluzioni. Non usare dati forniti da utenti del sito. Verificare diritti prima della pubblicazione.

1. Eseguire `python tools/test-all.py --full`. Per il nuovo DB distribuito non occorrono migrazioni o riattivazione ranking. Se si conserva un DB locale diverso, verificare che abbia già le migrazioni fino a 00905.
2. Anteprima: `php bin/console app:catalog:recover-multi-typography evidence/r09c4f2/candidates.json`. Su DB di riferimento: 729 ready, 186 editorial_review, 40 missing (Docente assente). Dopo caricamento dei tre volumi R09C4D: 769 ready, 186 editorial_review, a parità di contenuti. Non è obbligatorio caricare i tre volumi per ottenere l'anteprima dei cinque esistenti.
3. Fermare il sito e fare backup coerente di SQLite; conservare il DB locale più recente. Solo dopo esame del report e conferma esplicita, usare `php bin/console app:catalog:recover-multi-typography evidence/r09c4f2/candidates.json --actor=ID_REDAZIONE --apply=HASH_PIANO` (sostituire valori). L'attore deve essere già autorizzato mediante EDITOR_GOOGLE_SUBJECTS. Il comando acquisisce lock di scrittura, verifica l'autorizzazione, rigenera il piano e confronta l'hash prima delle scritture. Le bozze e gli audit sono in una transazione unica. I report non mostrano soluzioni, ma restano privati. Il digest è un controllo di coerenza, non una firma o un'autorizzazione editoriale.
4. Solo nuove bozze: testo, spiegazione, alternative, ordinamento, chiave e markup preesistente conservati; nessuna modifica a utenti, assegnazioni, esiti, esposizioni, ranking e revisioni precedenti. Nessuna pubblicazione automatica. `already_formatted` indica che i campi richiesti coincidono già, anche in una bozza; `editorial_review`, `missing`, `ambiguous`, `draft_conflict`, `not_published`, conflitti di testo, chiave, revisione o markup sono esclusi. Non si sovrascrivono bozze. L'ID revisione è fissato solo per libri già presenti in F1, quelli in staging usano identità logica e hash. In caso di conflitti non modificare l'inventario manualmente per aggirare le verifiche. La procedura F1/F2 congelata è riproducibile con DB di riferimento identico; per un diverso catalogo servono una nuova riconciliazione e una revisione delle discrepanze. Il comando R09C4B precedente resta compatibile ma non è necessario eseguire entrambi i recuperi.

## Collaudo e limiti
`php tools/test-multi-typography-plan-r09c4f2.php`: 22 controlli, incluse identità ambigue, revisione obsoleta, chiave/ordine, testo, markup, non sovrascrittura, hold alternative, idempotenza. `python tools/test-multi-typography-r09c4f2.py --sources <cartella>`: 16 controlli incluso replay byte per byte; usa planner PHP effettivo su DB originale in memoria e su memoria con tre nuovi libri. La simulazione scrive 769 bozze in memoria tramite SQL, non tramite il servizio DBAL; verifica tutti i record precedenti, contatori storici, integrity/FK e idempotenza. Il servizio DBAL reale ha suite separata `test-multi-typography-dbal-r09c4f2.php` (autorizzazione, rollback cross-book, stale digest, audit, esiti), inclusa nel full, non eseguita qui per assenza di vendor e pdo_sqlite. 35 gruppi indipendenti e lint PHP 82/82 superati; 14 gruppi di integrazione/console/Twig più audit EPUB opzionale non eseguiti nel gate cumulativo (replay F2 eseguito separatamente). Consultare `evidence/r09c4f2/`.

## Seguito
R09C4F2 consegna inventario/staging, non applica il recupero al DB distribuito. R09C4G1 infrastruttura media, G2 Cinema, G3/G4 rompicapi Vacanza, H approvazione batch e parità competitiva (include C4C); 186 hold e 8 allineamenti rimangono nel registro. R09C5–7 invariati.


**Aggiornamento R09C4H:** è ora disponibile l’approvazione esplicita del piano di nuove revisioni testuali con `--publish=HASH_PUBBLICAZIONE` (digest separato da quello di staging). Vedere `PUBBLICAZIONE_TIPOGRAFIA_R09C4H.md`; non eseguire prima `--apply` se si intende usare il nuovo percorso cumulativo.
