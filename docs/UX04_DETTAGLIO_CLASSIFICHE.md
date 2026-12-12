# UX04 — Dettaglio delle classifiche

Baseline UX03; nessuna modifica al database, ai parametri del ranking, alla configurazione locale o al lock. Le route pubbliche esistenti sono invariate. I dati personali provengono esclusivamente dall'account autenticato; gli ID interni non sono restituiti alla vista.

## Comportamento
- Numero di qualificati, attività 24 ore/7 giorni, posizione e indice personali, esiti competitivi, oppure progresso di qualificazione e impedimento strutturale. Per libro, collegamento al percorso per macroarea.
- 25 giocatori per pagina, posizione calcolata prima della paginazione. `?page=mine` porta alla pagina del giocatore autenticato, se qualificato. Pagine fuori limite ricondotte alla prima/ultima. Due giocatori prima e due dopo nella sequenza ordinata; blocco separato soltanto quando il contesto non è interamente nella pagina corrente.
- Parità a sei decimali come UX03. Per i pari merito ordinamento stabile per nickname_key e user_id, senza spareggio competitivo. I gruppi possono attraversare le pagine, con indicazione esplicita ai due bordi. Punteggio visualizzato a due decimali, oppure sei per tutto il gruppo di punteggi distinti che collidono arrotondando a due decimali. Il centro usa lo stesso criterio. Il numero di esiti rimane visibile nella graduatoria tematica.
- Gioca a questo quiz: POST CSRF al flusso UX02; per anonimi link all'accesso, per libro scelta argomento. Le regole di disponibilità e conflitto delle sessioni rimangono nel Quiz Engine.

## Implementazione
Le query book-board/topic-board mantengono il contratto di anteprima R08B (100 righe, usato dalle suite precedenti). Il CTE ranked è condiviso con board-detail.sql, che calcola la numerazione delle righe, metadati e contesto personale, restituendo al massimo 30 righe (25+5), oppure una riga di metadati se vuoto. Il centro filtra il singolo board nella query di dettaglio; i due risultati sono letti nella stessa transazione DBAL. Paginazione non congelata fra richieste: nuovi esiti possono cambiare posizione. Nessuna classifica multi-libro introdotta.

## Collaudo
`python tools/test-board-ux04.py` (fixture isolate); `python tools/test-board-ux04.py --development` aggiunge confronto in sola lettura di tutti i board effettivi. `python tools/test-all.py --full` per integrazione locale. Il test DBAL R08B esteso comprende le nuove operazioni. Nel container PHP/SQL indipendenti eseguiti; manca vendor/pdo_sqlite, Twig e HTTP non collaudati.

Prove browser da eseguire: aprire una classifica propria, una vuota, una in qualificazione; verificare posizione, contesto, precisione, link alle altre classifiche e avvio diretto del quiz. Con fixture di oltre 100 giocatori controllare paginazione, pari merito al confine, salto alla propria posizione. Ripetere da anonimo e su mobile, verificare overflow con nickname lunghi e sei decimali. Le soglie adattive, la revisione CSS globale e il collaudo visivo sono incrementi successivi.
