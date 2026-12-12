# R09C3A1 — studio comparativo delle soglie di qualificazione

> Nota R09C3A2: il presente documento descrive le decisioni storiche. La policy pubblica è ora selezionabile tramite il database; le soglie, la paginazione attuale e la procedura di attivazione sono documentate in `QUALIFICAZIONE_R09C3A2.md`. La versione v1 rimane il default fino all'attivazione esplicita di v2.

Baseline UX06A. Il 12/12/2026 l'utente ha riferito «tutti i test passati» dopo la richiesta di ripetere il runner full e l'audit browser; report e screenshot non allegati. Lo stato è quindi collaudo locale positivo dichiarato dall'utente, non riesecuzione indipendente. La valutazione estetica resta aperta.

## Perimetro

Lo studio non modifica il runtime, il modello di indice, i dati, le versioni ranking o lo schema. Il programma `tools/simulate-qualification-r09c3a.py` apre SQLite in sola lettura, usa le CTE `eligible` ed `evidence` della query di produzione `database/ranking/center.sql` e verifica SHA-256 prima/dopo. Output riproducibile `evidence/qualification-r09c3a.json`. Il catalogo è quello dello ZIP UX06A, non un'eventuale copia locale aggiornata. Nessun identificativo utente, risposta testuale o credenziale nel rapporto.

6 libri pubblicati, 22 macroaree, 219 argomenti con almeno una domanda valida, 7.910 domande eleggibili su 7.912 registrate. Un solo giocatore con evidenze competitive: non sufficiente per calibrazione empirica.

## Modelli confrontati

M = domande eleggibili nel perimetro, T = argomenti con almeno una domanda eleggibile nella macroarea. N = esiti competitivi distinti (incluse omissioni secondo il contratto attuale); argomenti rappresentati = almeno un esito valido. Qualificazione generale richiede tutte le macroaree; nessuna soglia minima di correttezza.

| Modello | Macroarea (domande, argomenti) | Argomento (domande) |
|---|---|---|
| current | 20, 2 | min(M,10) |
| bounded | min(M,20), min(T,2) | min(M,10) |
| sqrt | min(M,20), min(T,2) | min(M,max(10,ceil(sqrt(M)))) |
| percent | min(M,20), min(T,2) | min(M,max(10,min(50,ceil(M/10)))) |

Per tutti i candidati adattivi, una macroarea senza domande valide resta bloccante; libro senza macroaree non qualificabile. Una soglia numericamente pari a zero non implica qualificazione. Argomenti vuoti non hanno classifica. La raggiungibilità strutturale è riferita a un giocatore nuovo: chi ha già esposto domande in allenamento o ha evidenze invalidate potrebbe non disporre di abbastanza prime esposizioni residue. Questo problema non è risolto modificando le soglie; va trattato separatamente nella politica di prima esposizione e revisioni. Non confondere soglie minime con numero di sessioni: ciascuna sessione usa un singolo argomento, solitamente fino a 10 quesiti.

## Risultati strutturali

| Libro | Domande valide | Soglia minima attuale del libro | Candidato adattivo (domande/argomenti) |
|---|---:|---|---|
| Italiano in dieci domande | 10 | 20, impossibile | 10/1 |
| 501 quiz sulla lingua italiana | 501 | 60 | 60/6 |
| 501 quiz per veri amanti dei libri | 501 | 20 | 20/2 |
| Il grande libro dei quiz sul cinema | 1629 | 200 | 200/20 |
| Allievi Carabinieri 2020, vol. 2 | 4272 | 80, impossibile | 80/7 |
| Quiz concorso MiC | 997 | 60 | 60/6 |

Il libro breve ha una macroarea con 10 domande e un argomento. Scienze (Carabinieri) ha 483 domande ma un solo argomento. Tutti e sei i libri diventano strutturalmente qualificabili. Tutti gli altri requisiti di macroarea restano identici.

| Argomento | M | current/bounded | sqrt | percent |
|---|---:|---:|---:|---:|
| Matematica | 1370 | 10 | 38 | 50 |
| Ragionamento numerico | 792 | 10 | 29 | 50 |
| Storia 1940–1979 | 534 | 10 | 24 | 50 |
| Scienze | 483 | 10 | 22 | 49 |
| Storia 1900–1939 | 458 | 10 | 22 | 46 |
| Storia 1980–2020 | 323 | 10 | 18 | 33 |
| Storia dell'Arma | 292 | 10 | 18 | 30 |

Gli altri 212 argomenti non cambiano. Somma soglie tematiche (non requisito globale): 2190, 2190, 2291, 2428. Su dati esistenti: 5 iscrizioni tematiche in tutti i modelli, 0 iscrizioni generali attuali contro 1 nei candidati adattivi, ricalcolate ipoteticamente dalle evidenze. Nessuna modifica effettiva delle classifiche.

## Simulazione accoppiata

Seed 20261212, 300 repliche per ciascuno dei 219 argomenti (65.700 confronti per modello; 2.100 nei 7 argomenti grandi). Campionamento uniforme senza reinserimento dall'insieme dei quesiti eleggibili, mantenendo il numero reale di alternative. Stesso ordine e stessi esiti sintetici per tutti i modelli nella replica. Esperto occasionale: probabilità di risposta corretta 90%, si ferma alla soglia minima. Giocatore assiduo: 70%, affronta min(M,max(100,4*soglia)) quesiti. Risposte indipendenti; indovino uniforme: probabilità 1/numero alternative. I due profili sono ipotesi e non utenti osservati. Stesso indice di produzione: 100*C/N*(0.8+0.2*N/(N+10)), senza cambiare peso o livelli. Confronto di vittorie strette; tolleranza 1e-10 per le parità numeriche. Ogni argomento ha uguale peso, non ciascuna domanda.

| Modello | Vittorie esperto nei 7 grandi | Vittorie esperto complessive | Somma soglie tematiche |
|---|---:|---:|---:|
| current/bounded | 1885/2100 (89,76%) | 56250/65700 | 2190 |
| sqrt | 2054/2100 (97,81%) | 56419/65700 | 2291 |
| percent | 2089/2100 (99,48%) | 56454/65700 | 2428 |

Il modello sqrt riduce sensibilmente la variabilità del campione minimo negli argomenti grandi, con onere minore rispetto alla percentuale. L'indovino raggiunge almeno il 90% di accuratezza 14/65700 volte per tutti i candidati in questo esperimento; nei sette argomenti grandi nessun caso osservato. Questo non significa probabilità nulla. Non misura difficoltà reale, abilità eterogenee, selezione opportunistica dei temi, omissioni, ranking del libro o probabilità di qualificazione (la qualificazione è indipendente dalla correttezza). I profili sintetici non giustificano una garanzia di equità. Nessuna calibrazione IRT o comparabilità tra libri.

## Raccomandazione e prossima implementazione (non attiva)

Adottare i requisiti adattivi per macroarea come correzione strutturale. Preferire sqrt per le classifiche tematiche: per il catalogo attuale richiede da una a quattro sessioni da 10 domande, preserva i 212 argomenti più piccoli e non impone una quota fissa proporzionale al volume. Su cataloghi futuri molto grandi, decidere se introdurre un tetto; il modello simulato non lo prevede. Per i libri molto estesi la soglia per macroarea resta minima, non misura copertura rappresentativa: i livelli di copertura restano separati. Non aumentare automaticamente i requisiti minimi di ogni macroarea fino alla soglia dei singoli temi.

R09C3A2: implementare una policy centralizzata e versionata (`local-cold-v2` candidato, parametri nuovi senza sovrascrivere v1), mantenendo formula numerica e livelli; coordinare PHP, SQL centro/dettaglio e percorso Twig, evitare soglie divergenti o stringhe hardcoded. Per il tema calcolare ceil(sqrt(M)) senza dipendere da funzioni SQLite opzionali, oppure usare una funzione/strategia portabile verificata. Ricalcolo degli snapshot per tutti i libri pubblicati mediante comando esplicito, atomicità e verifica prima dell'attivazione; conservare storico v1 e prevedere rollback della selezione della versione. Non sovrascrivere DB locali più recenti. Verificare utenti già qualificati che potrebbero perdere temporaneamente la posizione con soglie tematiche più alte, e relativa comunicazione. Test di raggiungibilità, pari merito, parità centro/dettaglio, quote di macroarea, libro vuoto, dati reali, DBAL, browser e revisione. R09C3B alternative variabili, R09C3C invalidazioni, R09C4 tipografia, R09C5 equità statistica e sicurezza restano aperti.

## Riproduzione

`python tools/simulate-qualification-r09c3a.py --output artifacts/qualification.json` (creare prima la directory artifacts, se mancante).

`python tools/simulate-qualification-r09c3a.py --self-test` (40.013 controlli di soglie, inclusi monotonia e raggiungibilità fino a 10.000 domande).

`python tools/test-all.py --full` per la suite completa locale. Nessuna migrazione o ricostruzione delle classifiche richiesta in R09C3A1.
