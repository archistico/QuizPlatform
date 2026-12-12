# R09C4F1 — Inventario tipografico multi-libro

## Baseline e perimetro
R09C4E2 è collaudata secondo conferma dell'utente; R09C4E2A distribuisce il DB utente aggiornato (5 migrazioni applicate, `local-cold-v2`, 6 libri e 7.912 domande). R09C4F1 conserva `var/app.db`, `.env.local`, `composer.lock`, codice applicativo e template byte per byte. Nessuna nuova migrazione, nessun caricamento o scrittura di bozze. I tre libri R09C4D, assenti dal riferimento ricevuto, sono valutati su una copia SQLite in memoria; il piano non usa i loro ID temporanei. Non occorre ripetere migrazioni/attivazione per questa copia. Se il DB locale è più recente, conservarlo.

## Metodo
`tools/audit-typography-r09c4f.py` verifica SHA-256 delle otto edizioni in `data/imports/inventory.json`. Riprende gli estrattori e le riconciliazioni R09C4E/E1; verifica su una copia in memoria la corrispondenza del quesito, delle alternative ordinate, della soluzione e della revisione. Per 501 lingua italiana riusa l'adattatore R05. Per 501 libri e Carabinieri usa le strutture HTML dei singoli elementi o celle. Per MiC, Cinema standard, Difesa e Funzionari richiede un gruppo intero, con numero, testo e alternative ordinate A/B/... univocamente riconducibili al documento corretto. Per Docente verifica il markup estratto in R09C4D. Per Cinema il prefisso contestuale presente nel DB viene conservato, non ricostruito; gli esercizi speciali non sono ancora allineati tipograficamente.

Conserva testo e markup separatamente. Riconosce tag inline semantici e regole CSS semplici per classi di `span`, comprese proprietà di corsivo, grassetto, sottolineatura, maiuscoletto, pedice e apice. Non è un motore CSS generale: non risolve selettori complessi, stili di blocco, attributi style, cascade completa o font che simulano stili. Gli spazi sono normalizzati, gli attributi originali non vengono copiati. Non vengono inferiti markup mancanti, soluzioni, formule o immagini. Il parser effettivo PHP `InlineText::verified` controlla ogni frammento proposto; il fallimento di un campo sospende l'intero quesito. I conflitti con markup già presente e le segnalazioni editoriali sono esclusi dalle proposte automatiche.

Per decisione tecnica prudenziale, il grassetto uniforme dell'intero prompt (`layout_bold`) è distinto dall'enfasi tipografica (`inline_emphasis`); il primo è spesso già reso dalla gerarchia del template e non dovrebbe generare nuove revisioni per conto proprio. Si conserva comunque nel registro. Un grassetto parziale, corsivo, sottolineatura, maiuscoletto, apice/pedice o stile di un'alternativa resta candidato a revisione; l'enfasi non costituisce approvazione semantica. La verifica editoriale deve anche accertare che la formattazione delle alternative non suggerisca involontariamente la soluzione.

## Risultati
| Libro | Quesiti fonte | Candidati con enfasi | Campi enfasi | Campi solo grassetto uniforme prompt | Già formattati | Sospesi editoriali | Allineamento tipografico irrisolto |
|---|---:|---:|---:|---:|---:|---:|---:|
| 501 lingua italiana | 501 | 109 | 317 | 0 | 0 | 37 | 0 |
| 501 amanti dei libri | 501 | 206 | 554 | 346 | 0 | 55 | 0 |
| Carabinieri | 4272 | 1 | 1 | 0 | 0 | 0 | 0 |
| MiC | 1000 | 2 | 2 | 995 | 0 | 3 | 0 |
| Cinema | 1629 | 490 | 490 | 0 | 0 | 6 | 131 |
| Difesa (staging) | 800 | 0 | 0 | 0 | 0 | 18 | 2 |
| Docente (staging) | 300 | 0 | 0 | 0 | 288 | 0 | 0 |
| Funzionari (staging) | 3462 | 0 | 0 | 3457 | 0 | 0 | 5 |
| Totale | 12465 | 808 | 1364 | 4798 | 288 | 119 | 138 |

12.465 record della fonte comprendono il MiC 9/14 mancante nel catalogo; non includono il libro demo, Sophia Loren 2 privo di quesito, gli esercizi illustrati non importati o Vacanza. 4.798 campi `layout_bold` includono 106 prompt di domande che hanno anche enfasi utile in altri campi; quindi 4.692 quesiti sono `layout_only`. 6.420 quesiti non hanno nuovo markup rilevato nell'ambito del metodo. Tutti gli 808 candidati con enfasi appartengono ai cinque libri già presenti. 138 record con allineamento irrisolto: Cinema 130 esercizi trasformati e Hayao Miyazaki (1); Difesa batteria 11/37 e 16/36; Funzionari diritto amministrativo 204, 412, 826, 1032 e costituzionale 450. Nessuna correzione delle 119 anomalie (incluso MiC mancante). Docente: il markup già presente nel JSON di importazione è verificato; le spiegazioni non sono ancora oggetto di recupero. Non interpretare assenza di nuovo markup come prova di assenza assoluta di formattazione nell'EPUB.

## Registro e ripetibilità
`evidence/r09c4f1/summary.json` e `plan.json` riportano le edizioni, la posizione nella fonte, il numero del record di catalogo, lo stato, la chiave e le segnalazioni; i campi proposti hanno posizione 0 per il prompt, 1..n per le alternative, markup ristretto e classificazione. `content_sha256` è calcolato sui testi originali, spiegazione e chiavi; `markup_before_sha256` sul markup già presente. Per libri esistenti si registra anche l'ID revisione; per libri in staging rimane null. Il piano non è un comando applicativo né un'autorizzazione, e non va usato come patch SQL. Una procedura futura dovrà rigenerare il piano su DB corrente, verificare identità, revisioni, fingerprint, autorizzazioni e regole editoriali prima di creare bozze. Conservare il piano e i dati in area privata, non pubblicare file sorgente, soluzioni o DB; verificare diritti prima della messa online.

### Collaudo
- `python tools/test-all.py --full` (suite cumulativa locale; nessuna nuova migrazione).
- `python tools/test-typography-audit-r09c4f.py` verifica registro, casi di riconciliazione se lxml presente, fingerprint, parser PHP reale e integrità del DB di riferimento.
- `python tools/test-typography-audit-r09c4f.py --sources "E:\fonti-epub"` ripete l'estrazione con le otto fonti e il DB di riferimento identico; richiede lxml. Se il DB è cambiato, usare invece il comando di sola lettura `python tools/audit-typography-r09c4f.py "E:\fonti-epub" artifacts/typography-live` per un piano nuovo. Non sovrascrivere il registro congelato.

## Decisioni e seguito
R09C4F1 conclude il primo inventario riproducibile, non la pubblicazione. R09C4F2: allineamento degli esercizi trasformati e dei sette gruppi irrisolti Difesa/Funzionari, verifica spiegazioni e della formattazione che potrebbe suggerire la risposta; progettare staging multi-libro mantenendo i criteri di R09C4B. R09C4G1–4: immagini e rompicapi; R09C4H: approvazione cumulativa con parità competitiva e audit. R09C5–7 invariati.

## Seguito R09C4F2
Vedi `TIPOGRAFIA_MULTILIBRO_R09C4F2.md` per inventario integrato e staging. Il registro F1 resta congelato per riproducibilità storica.
