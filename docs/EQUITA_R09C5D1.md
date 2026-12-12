# R09C5D1 — Diagnosi di equità competitiva

## Perimetro e riproduzione

Baseline R09C5C. Nessuna modifica runtime, schema, policy, snapshot o DB. Le verifiche di C5B/C5C sul computer dell'utente non sono ancora confermate. L'audit è una diagnosi, non una calibrazione psicometrica. Il DB distribuito ha un solo utente e 62 risposte (tutte le modalità): non è un campione empirico utilizzabile per stimare difficoltà o discriminazione dei quesiti. Le analisi di catalogo usano l'insieme eleggibile della query runtime, non i totali delle fonti non importate.

`python tools/audit-equity-r09c5d1.py --output evidence/r09c5d1/summary.json` esegue 99 verifiche; legge il DB in sola lettura, genera fixture SQL in memoria e richiama la vera classe PHP LocalRanking tramite un adapter CLI. Il seed è 20261212; 10.000 repliche di due macroaree, due argomenti per area con 100 quesiti ipotetici ciascuno, esiti Bernoulli indipendenti. Le strategie nella stessa replica condividono le estrazioni uniformi, per confronti appaiati. I punteggi Monte Carlo usano una formula Python equivalente verificata in casi limite PHP, non invocano PHP per ogni replica. Le differenze riguardano il modello ipotetico, non le prestazioni osservate di lettori reali. I percentili 5/95 descrivono la distribuzione simulata dei punteggi; non sono intervalli di confidenza delle medie. Il registro incluso è riferito al DB distribuito; un DB locale diverso può produrre altri conteggi del catalogo.

## Formula effettiva

Per macroarea, n = prime esposizioni competitive con esito valido, c = corrette, M = disponibilità. Il punteggio è `100 * c/n * (1 - 2/(n+10))`; la media delle macroaree ha pesi uguali. La precisione interna pubblica è a sei decimali. Una omissione dopo esposizione è un tentativo non corretto; una domanda mai esposta non è un tentativo. Il v2 qualifica per area con min(20,M) domande e min(2,T) argomenti distinti disponibili. La classifica del singolo argomento ha soglia min(M,max(10,ceil(sqrt(M)))); v1 usa min(10,M) per argomento e soglie fisse di 20 domande/2 argomenti per macroarea. Nessuna soglia minima di correttezza per qualificarsi. I punteggi di esempio sono per una macroarea, supponendo soddisfatte le condizioni di ampiezza: 20/20 = 93,333333; 95/100 = 93,272727; 90/100 = 88,363636; 900/1000 = 89,821782. Il modello non premia soltanto il volume, ma la penalità di affidabilità è deliberatamente moderata.

## A06 — scenari e risultati

| Scenario | Risposte per area | P corrette facile/difficile | Media |
|---|---:|---|---:|
| Equilibrato | 10+10 | 90%/50% | 65,390033 |
| Selettivo | 19+1 | 90%/50% | 82,206600 |
| Selettivo minimo 5 | 15+5 | 90%/50% | 74,743433 |
| Equilibrato assiduo | 50+50 | 90%/50% | 68,689915 |
| Più abile equilibrato | 10+10 | 95%/70% | 76,991833 |
| Meno abile selettivo | 19+1 | 80%/40% | 72,874667 |

Il vantaggio appaiato a pari abilità del 19+1 è +16,816567 punti; vince nel 99,61% delle repliche. Il minimo 5 limita ma non elimina il problema (+9,353400). Il meno abile selettivo supera il più abile equilibrato nel 23,41%, pari nel 10,85%. Con probabilità uguale al 70% su entrambi gli argomenti, 100 domande/area contro 20 produce +3,323170 punti medi, con deviazione standard 3,147196 contro 6,779180. L'effetto numerico del volume è quindi distinto dall'eterogeneità tematica.

Strategia praticabile: giocare blocchi bilanciati di 20 per area e fermarsi al primo checkpoint 20/40/60/80/100 con punteggio libro >=75, altrimenti a 100. Vantaggio medio +0,561402 rispetto al completamento fisso a 100; 10,34% vittorie, 89,12% pari, media 93,002 tentativi per area. Un oracolo che sceglie retrospettivamente il miglior checkpoint *per macroarea* ottiene +3,160852; è un limite illustrativo con informazione futura, non una strategia praticabile. L'omissione di una delle 20 risposte esposte (una per area) non migliora mai il punteggio a parità di tentativi; la perdita media è 3,268067.

Nel DB effettivo (6 libri, 7.910 quesiti eleggibili, 219 argomenti eleggibili) 9/22 macroaree hanno almeno due argomenti e uno con >=19 domande. Sei di queste hanno anche almeno un terzo argomento. Questa è una condizione strutturale, non una classificazione di difficoltà. I tre libri R09C4D non sono ancora presenti nel DB di riferimento.

### Decisioni proposte per D2

1. Conservare scelta libera dell'argomento in allenamento e nelle classifiche tematiche. Valutare un percorso competitivo generale con quote minime tra argomenti, senza confondere partecipazione e punteggio. Una quota 5 non risolve da sola il problema; una ripartizione esattamente uniforme su due argomenti lo annulla soltanto in questo scenario. Con molti argomenti e 20 quesiti una copertura completa è impossibile. Progettare quote adattive alle disponibilità e numero di argomenti, verificare fattibilità su tutti i libri, esperienza utente e interazione con prime esposizioni. Non cambiare selezione attuale senza decisione esplicita.
2. In alternativa, mantenere la classifica generale come indice descrittivo di rendimento sui temi scelti, dichiarandone i limiti, e introdurre una qualificazione più ampia. Non attribuire etichette di abilità assoluta al v2. Non adottare media semplice dei topic con un solo tentativo: introdurrebbe grande varianza.
3. Per IRT/Rasch: raccogliere solo evidenze competitive valide, controllare copertura e autoselezione; stimare difficoltà con incertezza e verifica out-of-sample, con studio shadow. Nessun parametro calibrato disponibile ora. Non introdurre v3 prima del disegno, validazione e approvazione.

## A05 — correzione sostanziale

La query effettiva mantiene il risultato sulla vecchia revisione ancora pubblicata anche dopo una modifica della chiave. Fixture: 9 tentativi/9 corrette, nuova chiave opposta pubblicata: 9/9; ritirando la vecchia revisione: 8/8, stessa disponibilità 144 e first_exposure conservata. Lo storico non viene riscritto. Politica proposta: tipografia/refusi non sostanziali preservano evidenza; chiave, significato o alternative sostanzialmente differenti invalidano le revisioni incompatibili. Pubblicazione, ritiro incompatibili, chiusura sessioni esaurite e ricostruzione delle graduatorie nella stessa transazione. Una vecchia revisione già assegnata diventa neutra (nessuna risposta o omissione competitiva nuova); l'utente può allenarsi sulla nuova. Nessun nuovo tentativo competitivo automatico per una domanda già vista: evita vantaggio informativo, ma può ridurre qualificazione e rendere impossibile completare un libro dopo correzioni, soprattutto piccoli cataloghi. D2 deve valutare come compensare questi casi senza falsificare le prime esposizioni. La scelta non è implementata. Non ritirare tutte le revisioni indiscriminatamente se alcune sono compatibili; distinguere equivalente dimostrabile, correzione sostanziale e dubbio da bloccare. La pubblicazione tipografica H resta invariata.

## A10 — cancellazione e reset

Il test SQL riproduce la nuova registrazione con lo stesso subject sintetico dopo cancellazione; le prime esposizioni sono assenti. Non ripristinare dati cancellati, non introdurre hash identificativi persistenti o fingerprint senza scelta documentata di finalità, base, minimizzazione, durata e informativa. Per beta privata si propone di documentare il limite, monitorare solo dati aggregati consentiti e non promettere resistenza al reset. A10 aperta; non è una valutazione giuridica.

## A17 — parità effettiva

30 casi PHP sul punteggio di topic e 16 casi limite PHP sul punteggio per area; confronto con `topic-board.sql` per entrambe le versioni e `center.sql` per 15 giocatori per versione (30 confronti). Sono inclusi soglie 9/10/11/12 con M=144, omissioni, zeri, punteggi identici e RANK con salti. Parità osservata sulle fixture; non dimostrazione esaustiva di tutte le combinazioni né prova delle graduatorie generali materializzate attraverso DBAL. A17 resta parziale: le costanti 0.8/0.2/10 sono duplicate nelle query; prima di una nuova versione occorre formalizzare il contratto condiviso, i limiti di arrotondamento e test anche su board detail, snapshot e qualificazione. Non modificare SQL in D1.

## Gate

A05 e A06 aperti; A10 aperto; A17 parziale con nuova evidenza. Nessuna migrazione e nessuna modifica dei punteggi. Prossimo R09C5D2: definizione del percorso generale e della politica di invalidazione, verifica di fattibilità/compatibilità e implementazione solo dopo decisioni. Poi C5E prestazioni, C6 consolidamento, C7 beta. Esercizi aperti sospesi.
