# R09C4E — Audit strutturale delle otto fonti EPUB

Baseline R09C4D. Obiettivo: confronto per quesito, non revisione fattuale e non pubblicazione. Tutti gli otto hash SHA-256 coincidono con l'inventario R09C4D. Il database distribuito rimane immutato; i tre nuovi volumi sono caricati in una copia in memoria, se assenti. L'importazione locale dell'utente non è ancora confermata.

## Metodo e perimetro

- Confronto della revisione più recente (anche bozza), non della sola revisione pubblica. Il volume dimostrativo da dieci domande è escluso.
- Normalizzazione Unicode NFC e spazi; non sono rimossi segni di punteggiatura o modificati testi/chiavi. Per Cinema è rimosso solo il prefisso contestuale di una riga aggiunto nel DB. Per 501 lingua italiana, 501 libri e Carabinieri è usato il numero progressivo; per MiC e Cinema corrispondenza testuale univoca, con confronto separato dell'ordine delle alternative. Le corrispondenze dubbie non autorizzano una riparazione automatica.
- Fonti: lingua italiana tramite adapter R05; libri tramite 48 coppie di sezioni domanda/soluzione (lettera e testo); Carabinieri tramite otto gruppi di tabelle e chiavi numerate; MiC tramite dieci capitoli con chiavi numerate; tre nuovi volumi tramite adapter R09C4D riprodotti e confrontati integralmente con i JSON distribuiti. Per Cinema è usata una mappa specifica dell'edizione e le chiavi per gruppo, con tentativo di separazione dei paragrafi fusi. Le numerazioni ambigue sono lasciate aperte.
- L'audit non certifica la correttezza fattuale, la completezza delle spiegazioni, la tipografia o l'equivalenza semantica delle domande trasformate. Per le domande nuovi volumi il confronto verifica la parità del caricamento con la stessa estrazione, non costituisce un secondo estrattore indipendente.

## Risultati

| Fonte | Quesiti DB | Abbinati | Senza flag | Note |
|---|---:|---:|---:|---|
| 501 lingua italiana | 501 | 501 | 464 | 37 segnalazioni fonte R05, 10 chiavi non risolvibili univocamente |
| 501 amanti dei libri | 501 | 501 | 446 | 55 segnalazioni; chiavi discordanti 445 e 447, anche testo soluzione discordante dalla lettera |
| Carabinieri | 4272 | 4272 | 4272 | Testo, alternative, chiavi normalizzati coincidenti |
| MiC | 999 | 999 | 997 | Due bozze con alternative duplicate; fonte con 1000 quesiti, candidato assente capitolo 9/14 |
| Cinema | 1629 | 1448 | 1430 | 181 record DB non abbinati; 18 abbinati con flag; un record fonte senza match; 1449 standard estratti su 1500 chiavi standard |
| Difesa | 800 | 800 | 782 | 18 bozze intenzionali, chiave fonte conservata nel JSON ma non attribuita in DB |
| Docente | 300 | 300 | 300 | Parità con estrazione R09C4D |
| Funzionari | 3462 | 3462 | 3462 | Parità con estrazione R09C4D |
| Totale | 12464 | 12283 | 12153 | 311 record DB con flag o non abbinati |

Il CSV ha 12466 righe dati (12464 record DB e due record fonte non abbinati). I flag possono sovrapporsi. Un record non abbinato non è necessariamente errato. Nel Cinema non sono ancora auditati sistematicamente gli esercizi speciali; nove gruppi standard hanno numerazioni incomplete/ambigue (vedi JSON). Inventario immagini: 70 riferimenti nel Cinema includendo SVG oltre a img (non equivale a 70 domande visive). Nessuna immagine importata.

## Priorità

1. Verificare le chiavi 445/447 di 501 libri, le 10 chiavi R05 non risolvibili e il quesito MiC capitolo 9/14; non pubblicare automaticamente correzioni. Le discrepanze tra lettera e testo della soluzione richiedono decisione editoriale.
2. Cinema: completare parsing dei 51 standard non estratti e dei 181 record DB non abbinati (insiemi non additivi); verificare separatamente vero/falso, associazioni, intrusi, immagini, cruciverba e altri formati non equivalenti alla risposta singola.
3. R09C4F: recupero tipografico multi-libro solo dove prompt, alternative e chiave sono verificati. R09C4G: immagini con associazione verificata e diritti. R09C4H: pubblicazione cumulativa controllata (include R09C4C). Poi R09C5-C7. Nessuna correzione di contenuti effettuata in R09C4E.

## Riproduzione

Installare lxml (`python -m pip install lxml`) se necessario. Con gli otto EPUB originali in una cartella, da QuizPlatform:

```
python tools/audit-catalog-r09c4e.py "E:\fonti-epub" artifacts/audit-r09c4e
```

Opzionale `--db PATH` per audit di una copia coerente del database locale. Il confronto congelato è `evidence/r09c4e/summary.json` e `questions.csv` (ID DB e chiave, senza testi); le prove di riproducibilità usano il DB originale distribuito, non una copia già modificata.

```
python tools/test-catalog-audit-r09c4e.py
python tools/test-catalog-audit-r09c4e.py --sources "E:\fonti-epub"
```

Il secondo comando verifica esatta riproducibilità del registro sul DB distribuito; se il DB locale è cambiato, eseguire il primo comando di audit in una nuova directory e valutare le differenze. Gli EPUB non sono inclusi nello ZIP. Il CSV può contenere identificativi di revisioni nuove assegnati nella copia in memoria, non necessariamente quelli dell'installazione locale. La chiave stabile per il confronto è il libro e la posizione fonte; non usare il registro per UPDATE automatici.

## Gate

17/17 controlli di registro e replay, 33 gruppi cumulativi indipendenti (incluso audit EPUB originale), 76/76 lint PHP. I 13 gruppi integrazione/console non sono stati eseguiti nel container. R09C4B1 collaudata secondo conferma utente; R09C4D importazione effettiva non confermata. Nessuna modifica runtime né migrazione nuova.
