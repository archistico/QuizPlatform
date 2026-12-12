# R09C5D2 — Disegno del percorso competitivo generale

## Stato e perimetro

Incremento diagnostico, non modifica la policy attiva `local-cold-v2`. Il collaudo locale degli incrementi H/C5B/C5C e successivi è differito su indicazione dell'utente, che al momento non può eseguirlo. Non interpretare la prosecuzione come approvazione delle nuove regole. Nessuna risposta libera, nuovo formato di quiz o nuova migrazione. Il prossimo lavoro può essere analitico (C5E1 prestazioni) senza attendere il collaudo; il gate di integrazione resta obbligatorio prima della beta.

## Problema e alternative

V2 usa la precisione aggregata per area con una penalità per pochi tentativi. I requisiti min(20,M) e min(2,T) non impongono una distribuzione dei tentativi fra tutti gli argomenti. Il giocatore sceglie il tema; `SessionEngine::start` seleziona fino a dieci quesiti casuali ancora non esposti per la competizione. Ogni sessione appartiene a un unico topic. L'allenamento consuma la prima esposizione e non produce evidenza competitiva.

| Modello | Pregio | Limite |
|---|---|---|
| V2 invariato | Continuità, libertà, premia moderatamente il volume | La classifica del libro misura il rendimento sui temi scelti, non una copertura uniforme |
| Quote minime e punteggio su tutti i tentativi | Più ampiezza alla qualificazione | Oltre le quote è ancora possibile diluire il peso dei temi difficili |
| Campione a quote fisse | Tutti i giocatori sono valutati su uguale distribuzione numerica; nessuna selezione del sottoinsieme migliore | Maggiore percorso, minore influenza del volume, differenze di difficoltà intra-topic non eliminate |
| Modello psicometrico calibrato | Potrebbe stimare abilità tenendo conto della difficoltà | Non stimabile dal campione attuale, richiede dati, validazione e controllo dell'autoselezione |

**Candidato preferito per ulteriori verifiche:** campione fisso per la classifica generale; classifica tematica e progressi liberi restano distinti e possono valorizzare tentativi aggiuntivi. È una proposta non approvata. Non chiamarla v3 attivo. Valutare se affiancare il nuovo indice alla classifica v2 anziché sostituirla: il valore generale a campione fisso non è direttamente comparabile con quello v2. Non usare classifiche generali sovrapposte senza etichetta e spiegazione. Prima di scegliere, valutare anche un percorso con checkpoint comuni e classifica distinta per checkpoint; non sommare o prendere il massimo retrospettivo.

## Contratto sperimentale di quote

Per ogni macroarea: `M_i` è la disponibilità eleggibile del topic i. `m` è il minimo per topic (1, 2, 5 nelle prove). La quota iniziale è `min(m,M_i)`. Il budget è `B=min(sum(M_i),max(20,sum(min(m,M_i))))`. Si distribuiscono le unità residue una per volta al topic non saturo con quota minore; i pari sono risolti nello stesso ordine canonico per tutti (ID topic in questa prova; in produzione persistere il piano). Le aree vuote bloccano la qualificazione. I topic piccoli saturano senza assegnare domande inesistenti. Si ottiene `sum(q_i)=B`, `0<=q_i<=M_i`, tutte le quote dei topic non vuoti sono positive. La scelta di 2 è un compromesso da validare, non una soglia statisticamente ottimale. Le quote non sono pesi di difficoltà: con capacità [100,3], per esempio, la distribuzione è [17,3].

Il campione per topic usa i primi `q_i` esiti competitivi validi in ordine di prima esposizione, anche se derivati da sessioni tematiche. Ordine `first_exposure.id` nel prototipo di sola lettura; in produzione fissare esplicitamente ordinamento, regole di revisione ed epoca di appartenenza. Omissioni = 0, risposte corrette = 1, non esposte/allenamento/ritirate = nessuna evidenza. Una esposizione competitiva pendente è potenziale, non un esito. Nessuna scelta retrospettiva dei migliori risultati. Dopo le quote, ulteriori risposte possono contribuire al percorso tematico ma non al campione generale. Il punteggio area sperimentale mantiene la funzione attuale `100*C/B*(1-2/(B+10))`; media non pesata delle aree e pubblicazione solo se tutte le quote sono raggiunte. La penalità resta costante per ciascuna area a campione concluso, quindi non premia ulteriori tentativi nella generale. Eventuali nuovi livelli basati su copertura vanno tenuti separati dall'indice; nessuna decisione sui livelli v2. Il prototipo non implementa una nuova graduatoria SQL.

## Fattibilità sul catalogo

Dati correnti: 6 libri, 7.910 quesiti eleggibili. Il loader R09C4D viene validato e invocato solo su copia in memoria per valutare i tre volumi mancanti: 4.544 eleggibili aggiuntivi, totale prospettico 12.454. I 20 draft complessivi restano esclusi. Non si presume che questi volumi siano stati importati dall'utente. Il libro demo è incluso. Le soglie sono per l'intero libro, sommando le aree.

| Libro | Topic | V2 | Min 1 | Min 2 | Min 5 | Sessioni min. monotema con min 2 | Sessioni min. miste teoriche con min 2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Demo italiano | 1 | 10 | 10 | 10 | 10 | 1 | 1 |
| Lingua italiana | 43 | 60 | 60 | 86 | 215 | 43 | 9 |
| Amanti dei libri | 48 | 20 | 48 | 96 | 240 | 48 | 10 |
| Cinema | 109 | 200 | 200 | 218 | 545 | 109 | 22 |
| Carabinieri | 8 | 80 | 80 | 80 | 80 | 9 | 8 |
| MiC | 10 | 60 | 60 | 60 | 65 | 10 | 6 |
| Difesa (simulato) | 20 | 80 | 80 | 80 | 100 | 20 | 8 |
| Docente (simulato) | 3 | 60 | 60 | 60 | 60 | 6 | 6 |
| Funzionari (simulato) | 5 | 100 | 100 | 100 | 100 | 10 | 10 |

Le sessioni sono limiti inferiori: monotema `sum(ceil(q_i/10))`, miste `ceil(sum(q_i)/10)`. La seconda colonna NON è un comportamento del motore attuale. Le sessioni attuali possono assegnare più quesiti di quelli mancanti alla quota e quindi richiedere più risposte rispetto al campione. Una futura sessione mista necessita di revisione di schema e contratti perché `quiz_session.topic_id` è obbligatorio e i flussi attuali si basano su quel campo; verificare selezione, autorizzazioni media, risultati, progressi, classifiche, ritorno alla sessione e abbandono. Non inserire sessioni con quesiti di topic estranei sotto un topic fittizio. In alternativa mantenere sessioni monotema brevi con navigazione guidata, ma l'attrito va verificato. Il percorso deve esplicitare quote mancanti senza mostrare soluzioni o identità dei quesiti prima dell'esposizione.

## Simulazioni (per singola area)

Tre scenari, 10.000 repliche ciascuno, seed 20261213. Risposte Bernoulli indipendenti, estrazioni comuni fra strategie; simulazioni non empiriche. Confronto tra selezione v2 a 20 domande (minimo due topic, con capacità permettenti), riferimento bilanciato e campione fisso min 2. Il modello 48 topic ha 24 facili/24 difficili, 10 quesiti per topic. Facili p=.9, difficili p=.5. I 30.000 confronti appaiati verificano che ulteriori esiti, senza invalidazioni o cambio piano, non alterino il punteggio del campione; controllo separato della media teorica. La variabilità dei punteggi non equivale a una stima empirica di incertezza sulla preparazione.

| Scenario | V2 selezione facile | V2 selezione difficile | V2 riferimento | Campione min 2 |
|---|---:|---:|---:|---:|
| 2 topic da 100 | 82,13 | 48,30 | 65,16 | 65,16 (20 quesiti) |
| 100 facili, 3 difficili | 82,07 | 78,30 | 78,30 | 78,30 (20 quesiti) |
| 48 topic | 84,06 | 46,62 | 65,27 | 68,73 (96 quesiti) |

Nel terzo scenario la deviazione standard scende da 8,66 (V2 riferimento, 20 quesiti bilanciati fra 10+10 topic) a 4,11 (96 quesiti). La media cresce anche per il fattore di affidabilità: non è una misura del guadagno di abilità. Nei primi due scenari il riferimento ha le stesse quote del campione. La quota fissa rimuove il vantaggio di scegliere la composizione del campione, non le differenze di difficoltà dei quesiti individuali, memorizzazione esterna, possibilità di abbandonare il percorso o selezione dei giocatori che decidono di qualificarsi. Nessuna calibrazione IRT è stata effettuata.

## Prime esposizioni e perdita di eleggibilità

Per topic calcolare `mancanti=max(0,q_i-validi_i)` e `potenziale=non_esposti_i+pendenti_validi_i`. Se mancanti > potenziale il percorso è bloccato; distinguere il blocco da una semplice quota incompleta. Non ridurre automaticamente la quota per il singolo, non trasferire punti da altri topic, non cancellare la prima esposizione. Nelle sei proiezioni account/libro sul DB corrente, nessun topic bloccato e un libro già qualificato (demo). Non sono test con un campione di utenti reali.

Studio di sensibilità: si assume che ogni quesito sia già stato visto in allenamento con probabilità indipendente p e che non esistano esiti competitivi precedenti. Probabilità di qualificazione ancora raggiungibile = prodotto sui topic di P(Binomiale(M_i,1-p)>=q_i). Non descrive utenti reali o scelte mirate. Con p=.1 nel libro demo da 10 servono tutte le domande ancora intatte: 0,9^10 = 34,867844%; con p=.5 scende a 0,097656%. Per Amanti dei libri con p=.5, probabilità 61,144503%; Cinema 93,802835%. In presenza di allenamento mirato anche una sola quota critica può diventare impossibile. Le percentuali vicinissime allo zero sono arrotondate a sei decimali nel JSON, non significano impossibilità matematica assoluta.

Scelta da approvare: informare l'utente prima di consumare domande in allenamento, mostrare disponibilità competitiva residua; mantenere libertà di allenarsi ma non promettere qualificazione a chi ha esaurito le prime esposizioni. Non introdurre riserve segrete o blocchi all'allenamento senza approvazione. Un reset delle prime esposizioni non è una soluzione equa. A10 (nuova registrazione dopo cancellazione) resta distinta, nessun nuovo identificatore conservato.

## A05 — correzione editoriale e contratto di invalidazione

| Situazione | Trattamento candidato |
|---|---|
| Equivalenza dimostrata (tipografia, refuso non sostanziale) | Conservare evidenze e revisioni compatibili |
| Chiave o significato sostanzialmente modificati | Pubblicare nuova revisione e ritirare le incompatibili atomicamente, senza riscrivere esiti |
| Revisione assegnata non ancora risolta e poi ritirata | Neutralizzare, non contare come omissione, chiudere solo sessione esaurita secondo C3C |
| Campione incompleto dopo invalidazione | Primi esiti validi successivi nello stesso topic, già registrati o ancora ottenibili da quesiti mai esposti |
| Nessun sostituto | Stato bloccato, nessun tentativo sulla stessa domanda già conosciuta |
| Modifica dubbia | Bloccare pubblicazione automatica; revisione umana |

Esempio: quota 2, esiti cronologici [errata,corretta,corretta]. Prima della correzione il campione è 1/2, dopo il ritiro della revisione incompatibile della prima domanda è 2/2. Questo aumento è una conseguenza della neutralizzazione editoriale, non del replay scelto dal giocatore. Se la domanda ritirata era corretta, il punteggio può anche diminuire. Nel libro demo da dieci, un giocatore con tutte le prime esposizioni consumate e un esito invalidato può rimanere a 9/10 senza sostituti. La perdita di qualificazione è esplicita, non un errore da nascondere con un denominatore individuale. Le prove sono del modello in memoria, non della pubblicazione DBAL.

Proposta di versionamento: il piano delle quote e l'insieme dei quesiti eleggibili devono essere legati a una versione/epoca del catalogo, condivisa da tutti. Le modifiche equivalenti preservano il piano. Nuovi quesiti, ritiri permanenti e cambi di capacità richiedono un criterio comune di sostituzione o nuova epoca; non ricalcolare silenziosamente le quote per ogni giocatore o ogni richiesta. Una nuova epoca non ripristina automaticamente le prime esposizioni. Conservare storia, esiti e identificazione delle graduatorie; per pubblicazione/ritiro e aggiornamento dei punteggi, transazione unica e test di rollback. Il modello non decide ancora la data di chiusura dell'epoca, il modo di migrare o l'equità dopo variazioni strutturali del catalogo. Non attivare alcuna nuova policy finché questi aspetti non sono approvati.

## Gate e prossimo passo

- A05: politica e casi limite progettati, implementazione ancora aperta.
- A06: alternativa misurata; decisione sul compromesso fra ampiezza e durata ancora aperta.
- A10: limite documentato, nessun identificatore anti-reset introdotto.
- A17: 219 confronti di evidenza per topic sul DB corrente, oltre alle prove D1; nessuna nuova implementazione PHP/SQL del punteggio. Il prototipo è Python offline.
- Gate successivo D3, da eseguire dopo approvazione del modello: contratto di epoca, selezione sessioni, comportamento con invalidazioni, prova shadow, parità PHP/SQL, UX e collaudo locale. Nessuna modifica runtime prima di tale gate. C5E1 può proseguire ora con analisi query/indici in sola lettura e fixture; C6 e C7 restano condizionati al collaudo cumulativo, alle decisioni editoriali, diritti e sicurezza/hosting.

Riproduzione: `python tools/design-equity-r09c5d2.py --output evidence/r09c5d2/summary.json`. Richiede Python e PHP CLI per la validazione del loader, non vendor/DBAL. Il DB originale è aperto in sola lettura, l'import è in memoria. 306 controlli sul riferimento distribuito, 30.000 repliche, JSON e stdout identici in due esecuzioni. Il numero di controlli per topic varia se il database locale ha dati diversi. Non inviare dati identificativi nei registri.
