# R09C3C — Ritiro editoriale e invalidazione

## Regola adottata
Il ritiro esplicito già presente nel pannello redazionale cambia lo stato delle revisioni published/draft della domanda in retired. Non elimina revisioni, opzioni, assegnazioni, risposte o prime esposizioni. L'esito pubblico `invalidated` è derivato dallo stato della revisione assegnata; non è un valore scritto in quiz_response. Una domanda ritirata non conta più come corretta, errata, omessa o non affrontata. Il totale originario della sessione rimane invariato, per rendere verificabile la partizione dei conteggi. La posizione dei quesiti mantiene la numerazione originaria e può saltare quelle annullate. Non vengono assegnati automaticamente quesiti sostitutivi.

| Situazione al ritiro | Comportamento |
|---|---|
| Quesito non esposto | Saltato senza registrare esposizione o risposta |
| Quesito esposto e non risposto | Saltato senza omissione; form obsoleto riceve correzione neutra senza soluzione |
| Risposta già confermata (inclusa omissione) | Dato originale conservato; esito pubblico annullato |
| Altri quesiti validi non risposti | Sessione resta aperta |
| Nessun quesito valido non risposto | Sessione completata automaticamente, anche se tutti annullati |
| Sessione già chiusa | Stato completata/abbandonata conservato |
| Ripubblicazione di nuova revisione | Non riattiva esiti invalidati; il nuovo contenuto può essere giocato in allenamento |

La prima esposizione resta legata alla domanda logica. Una revisione ripubblicata non azzera il contatore né consente un nuovo tentativo competitivo a chi l'aveva già vista, anche se l'evidenza è stata annullata. Questo evita riutilizzo di informazioni già conosciute, ma può impedire il completamento della qualificazione individuale; la politica di sostituzione delle evidenze è ancora da definire. Nessuna penalità diretta (errore/omissione) per il ritiro; il ricalcolo può comunque cambiare punteggio, copertura e qualificazione, anche al ribasso se viene rimossa una risposta corretta. Non promettere stabilità della posizione.

## Implementazione
`EditorialCatalog::retire` acquisisce il writer lock prima della verifica dell'autorizzazione, aggiorna gli stati, esegue `database/quiz/close-withdrawn.sql`, registra l'audit e ricostruisce gli snapshot della policy attiva del libro pubblicato, nella stessa transazione. Una failure fa rollback. Le versioni inattive conservano gli snapshot secondo R09C3A2; una riattivazione ricalcola con i dati correnti. La chiusura è idempotente e riguarda soltanto sessioni aperte con almeno una revisione ritirata e nessun quesito non ritirato privo di risposta. Il SQL è utilizzato anche nella migrazione di recupero 20261212000904, che non cambia lo schema. La migrazione non è reversibile automaticamente perché non riapriamo sessioni già chiuse; ripristino da backup.

`SessionEngine::pending` esclude retired; GET resta read-only. Il POST obsoleto richiede proprietario, domanda effettivamente esposta e opzione appartenente alla revisione; nessuna risposta aggiunta e nessuna soluzione restituita. La correzione GET usa una transazione di lettura. Abbandonare una sessione registra omissioni soltanto per quesiti validi esposti. `results.sql` allinea le evidenze con il catalogo pubblicato e il filtro ranking; storico e progressi distinguono gli annullamenti. Il ripasso ignora tentativi su revisioni ritirate. Le classifiche tematiche e l'attività escludevano già evidenze ritirate; il punteggio e le soglie v1/v2 non cambiano.

## Confini e test
Questo incremento tratta il ritiro esplicito, non l'archiviazione di libri, manomissioni dirette SQL o la classificazione automatica delle correzioni sostanziali: pubblicare una nuova revisione lasciando la precedente published mantiene le evidenze storiche, come prima. A05 (refuso vs correzione sostanziale, regole di nuova prima esposizione) resta aperto. Nessuna riscrittura retroattiva del risultato grezzo.

Test SQL sintetici effettivi: 16/16. Su copia in memoria del DB di sviluppo: 0 revisioni ritirate, 0 sessioni aperte, 0 chiusure di recupero; integrità ok, 0 violazioni FK. I test DBAL dedicati includono ritiro durante sessione, risposta obsoleta, rollback se audit fallisce, ripubblicazione e isolamento; predisposti ma non eseguiti senza vendor/pdo_sqlite. L'audit browser aggiunge un ritiro da una seconda scheda durante una domanda aperta. Gate cumulativo locale richiesto: `python tools/test-all.py --full`, `python tools/audit-browser-ux06.py --adaptive`.
