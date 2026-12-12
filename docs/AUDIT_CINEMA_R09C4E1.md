# R09C4E1 — Secondo passaggio di riconciliazione delle fonti

## Perimetro e baseline
L'utente ha riferito 42 gruppi passati, zero falliti e un audit EPUB facoltativo saltato per R09C4E. Questo incremento è di sola analisi. Il database distribuito rimane quello di riferimento (sei libri); i tre nuovi volumi sono caricabili con la procedura R09C4D. Non è confermata l'effettiva importazione nell'installazione locale. Nessun aggiornamento automatico delle soluzioni, nessuna migrazione o modifica runtime. Le fonti devono corrispondere agli hash registrati; gli EPUB originali non vengono duplicati nel pacchetto.

## Cinema: 1.629/1.629 record abbinati
Il secondo estrattore riconcilia tutti i 1.629 record, confrontando argomento, testo normalizzato, alternative ordinate e chiave. Non usa similarità semantica o conoscenze cinematografiche per ricostruire risposte. Sono 1.499 quesiti standard (su 1.500 chiavi stampate), 15 vero/falso, 15 intrusi e 100 associazioni (30 ruoli, 15 frasi di lancio, 15 traduzioni, 10 B-movie, 15 luoghi, 15 spoiler). Le associazioni sono state trasformate in quesiti autonomi con tutte le alternative; i vincoli originari di abbinamento globale non sono simulati. La parità strutturale non prova l'equivalenza pedagogica o l'esattezza fattuale.

La prima estrazione non riconosceva paragrafi fusi, numerazioni spezzate, testo collocato in div e chiavi degli esercizi speciali. I 181 ID precedentemente non abbinati sono ora riconciliati. Il registro precedente resta come evidenza storica; per il Cinema prevale `evidence/r09c4e1/cinema-questions.csv`. 1.623 record senza flag; sei da rivedere. In particolare:

| Argomento / numero nella sezione | Numero DB | Anomalia | Decisione proposta, non applicata |
|---|---:|---|---|
| Il grande Lebowski 14 | 149 | La cifra 1 della domanda successiva è finita nell'ultima alternativa | Rimuovere la cifra estranea con nuova revisione dopo verifica |
| Il grande Lebowski 15 | 150 | Numero 15 spezzato fra paragrafi; chiave e alternative coincidono | Nessun cambio di chiave |
| Cate Blanchett 12 | 446 | Cifra 1 della domanda successiva nell'ultima alternativa | Nuova revisione dopo verifica |
| Cate Blanchett 13 | 447 | Numero 13 spezzato; chiave della posizione 13 = C, DB = A | Priorità editoriale, nessuna correzione automatica; verificare anche la fonte fattuale |
| A Tutto Gossip! 15 | 1209 | Etichetta 13 ripetuta; sequenza e chiave della posizione 15 coerenti con DB | Confermare associazione posizionale |
| Pixar 7 | 1441 | Etichette A/B/B, chiave A e testi coincidono | Correggere solo etichetta nella fonte/editoria se necessario |

Il numero 2 della sezione Sophia Loren ha una chiave B nella pagina delle soluzioni, ma il testo del quesito e le alternative sono assenti dalla pagina delle domande (sequenza 1,3,...,15). Non inventare contenuto.

## Altri riscontri
Nel libro *501 quiz per veri amanti dei libri*, 445 e 447, la lettera stampata è A, mentre il testo della soluzione coincide univocamente con B e C rispettivamente, esattamente come nel DB. Conservare le chiavi attuali in attesa di decisione editoriale; la discordanza è interna alla fonte, non prova un errore del database.

MiC, capitolo 9/14: chiave B confermata nella sezione soluzioni, quattro opzioni, nessuna immagine nel paragrafo né nella pagina del capitolo. Il quesito chiede una figura che completa una sequenza di rotazioni, ma non specifica la figura/sequenza concreta. Non importare automaticamente; richiede una decisione sulla completezza del testo e un'eventuale fonte integrativa. Non generare figure arbitrarie.

## Media e contenuti non ancora rappresentati
70/70 riferimenti immagini del Cinema risolti nello ZIP EPUB, incluso il riferimento SVG della copertina; hash e dimensione per ogni riferimento in `cinema-media.csv`. Non tutti sono risorse didattiche: non vanno esposti indiscriminatamente come immagini dei quesiti. Dieci esercizi di riconoscimento illustrato (18 riferimenti alle immagini nelle pagine dei quesiti: due esercizi con cinque immagini, otto con una) e un cruciverba con griglia e soluzione separata. Per nove esercizi è individuata una pagina soluzione candidata; per quello del capitolo Film per ragazze e ragazzi non è stata individuata una pagina soluzione. Nessuna immagine è estratta nel runtime, nessun quesito illustrato aggiunto; non trasformare automaticamente il cruciverba in scelta singola. I riconoscimenti richiedono anche alternative affidabili o una modalità di risposta testuale; il cruciverba richiede un modello separato.

## Riepilogo aggiornato per gli otto volumi
Sostituendo esclusivamente il risultato Cinema di R09C4E, si ottengono 12.464/12.464 record del catalogo abbinati alla fonte/estrazione, 12.346 senza flag e 118 con segnalazioni (37 lingua italiana, 55 amanti dei libri, 18 Difesa, 2 MiC, 6 Cinema). Non si includono i dieci quesiti demo, i contenuti illustrati/cruciverba non importati, il quesito Sophia Loren senza testo e quello MiC mancante. Per i tre nuovi libri la parità continua a riferirsi all'estrazione R09C4D, non a una seconda estrazione indipendente. I flag sono strutturali, non attestazioni di correttezza fattuale.

## Riproduzione e collaudo
`python tools/audit-cinema-r09c4e1.py CARTELLA_EPUB artifacts/audit-r09c4e1` legge Cinema.epub, MIC.epub e 501-libri.epub e il DB in sola lettura. `--db PERCORSO` per un DB diverso (il risultato può variare in presenza di revisioni locali). `python tools/test-cinema-audit-r09c4e1.py` verifica la coerenza del registro congelato; `--sources CARTELLA_EPUB` ripete l'analisi e confronta i file byte per byte (richiede lo stesso DB di riferimento, non il DB locale migrato/aggiornato). `python tools/test-all.py --full` per il gate locale. Eseguiti 22 controlli del nuovo audit con replay effettivo, 34 gruppi cumulativi indipendenti con EPUB opzionale incluso e 76 lint PHP. I 13 gruppi DBAL/console non sono eseguiti nel container.

Prossimo R09C4F: recupero tipografico multi-libro su associazioni sicure, escludendo i quesiti segnalati; R09C4G supporto immagini; R09C4H pubblicazione cumulativa. La decisione editoriale sui quesiti con chiave discordante resta separata dalla tipografia. Non distribuire contenuti prima della verifica delle autorizzazioni.
