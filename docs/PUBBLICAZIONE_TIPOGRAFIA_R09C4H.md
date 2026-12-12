# R09C4H — Approvazione cumulativa della tipografia

## Perimetro e decisione

L'utente ha scelto di sospendere gli esercizi aperti e proseguire con il consolidamento. Il motore resta a risposta chiusa: nessun adattamento Cinema, nessun cruciverba, nessun rompicapo a risposta libera o integrazione del libro Vacanza aperto. Staging privato conservato integralmente. Nessuna modifica a quiz, ranking o media. I tre libri R09C4D sono ancora caricabili separatamente; non sono presenti nel database distribuito G2.

## Procedura

Usare solo l'inventario locale fidato `evidence/r09c4f2/candidates.json`. Le impronte verificano coerenza, non autenticità o autorizzazione dell'editore. Il nuovo percorso non approva bozze preesistenti: crea e pubblica soltanto le revisioni testuali risultanti `ready` dall'anteprima, dopo esplicita approvazione umana del piano. Le modifiche di enfasi possono influire sul significato: esaminare la fonte e il rendering prima di approvare. Diritti di diffusione e revisione contenutistica restano gate separati.

1. `python tools/test-all.py --full`.
2. Anteprima in sola lettura: `php bin/console app:catalog:recover-multi-typography evidence/r09c4f2/candidates.json`. L'output contiene `digest` (staging) e `publish_digest` (pubblicazione), conteggi e identificativi del piano.
3. Esaminare tutte le candidate ready e le esclusioni; fermare il sito, fare un backup coerente e conservare il DB locale più recente. Per approvare l'intero piano ready in un'unica transazione, senza un passaggio preliminare di staging: `php bin/console app:catalog:recover-multi-typography evidence/r09c4f2/candidates.json --actor=ID_REDAZIONE --publish=HASH_PUBBLICAZIONE`. Sostituire con ID utente già autorizzato mediante EDITOR_GOOGLE_SUBJECTS e valore esatto di `publish_digest`.
4. Il comando acquisisce writer lock, verifica autorizzazione e rigenera il piano. Hash di staging e pubblicazione non sono intercambiabili, opzioni mutuamente esclusive. La nuova revisione copia esattamente il testo, le alternative, le chiavi e l'ordine; modifica soltanto il markup del quesito e/o spiegazione. Audit save e publish_revision nella stessa transazione. Nessuna cancellazione o sostituzione delle revisioni precedenti, nessuna modifica a sessioni, risposte, prime esposizioni, policy o snapshot; nessun ricalcolo delle classifiche. Un errore annulla tutte le scritture. Una nuova anteprima dopo l'operazione non ripropone revisioni già formattate. Le bozze preesistenti (incluse quelle già formattate da F2) non sono pubblicate da questo comando; approvarle singolarmente dopo revisione. Il precedente `--apply` rimane staging soltanto. Non usare il recupero R09C4B precedente per aggirare gli hold delle alternative.

## Gate

Nel DB G2: 729 ready, 186 editorial_review, 40 missing (Docente). Media e bozze escluse. Prova su copia SQLite in memoria con planner PHP reale: 729 revisioni pubblicate mediante SQL di simulazione, 6 coppie utente/libro, 4 query centro (v1/v2, utente/anonimo), 450 query graduatoria (225 per versione), tutte identiche prima/dopo; snapshot e ogni record preesistente conservati. La simulazione non esegue il servizio DBAL e non scrive audit; il test DBAL dedicato verifica esplicitamente audit, autorizzazione, digest, rollback, sessione aperta e parità ranking. Nessuna applicazione effettiva sul DB distribuito. 21/21 controlli del rehearsal. Nessuna migrazione; DB, lock e configurazione invariati. Vedi evidence/r09c4h. Full Symfony/DBAL/Twig da eseguire in Windows (vendor e pdo_sqlite non disponibili nel container). Prossimo incremento R09C5A.
