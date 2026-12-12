# UX03 — Centro delle classifiche

## Obiettivo
Una sola directory consultabile in `/classifiche`, con indicatori visibili, nessuna sezione tematica nascosta. Conserva palette e tipografia. Non modifica schema, ranking, qualificazione, snapshot o database di sviluppo.

## Semantica degli indicatori
- Una classifica generale per libro pubblicato, una per argomento con almeno una domanda valida pubblicata. I libri senza contenuti validi restano consultabili come nella biblioteca.
- Qualificati: partecipanti effettivi della graduatoria, usando gli snapshot del libro della versione attiva e la stessa formula/soglia SQL R08B per gli argomenti. La posizione personale usa RANK sull'intero insieme prima di filtrare per utente, quindi include posizioni oltre 100 e pari merito.
- Attivi 24 h / 7 gg: utenti distinti con almeno un nuovo esito competitivo valido (omissione inclusa), anche non qualificati, nella finestra mobile UTC, estremi inclusi. Esclude allenamento, ripetizioni, revisioni ritirate, date future/non valide. Nel libro lo stesso giocatore è contato una sola volta anche se ha giocato in più argomenti. 'Attive' significa almeno uno negli ultimi 7 giorni; l'ordine predefinito è numero di attivi 7 gg, poi 24 h, poi qualificati. Nessun punteggio di popolarità inventato.
- Il progresso tematico è esiti competitivi distinti / min(10, domande valide). Per il libro si mostrano macroaree che rispettano entrambi i requisiti (20 esiti e due argomenti), non una falsa percentuale globale basata sulla sola quantità. Se la struttura impedisce di qualificarsi si esplicita il problema: R09C3A rimane aperta. Lo snapshot è la fonte per la posizione; eventuali snapshot non ricostruiti possono divergere dal progresso corrente (limite preesistente).
- Contatori iniziali e delle schede filtro globali, indipendenti dalla ricerca; il numero dei risultati è dopo i filtri. Filtri combinabili, ordinamento, ricerca Unicode case-insensitive e paginazione da 24 schede con query string. Nessuna normalizzazione degli accenti (la ricerca distingue e/è). Anonimi vedono solo dati aggregati, nessuna informazione personale; la sessione scaduta viene gestita da CurrentAccount. CSRF per avviare quiz tematico dalla directory; non viene esposto un quesito via GET.
- La precisione ordinaria resta a sei decimali per coerenza con R08B. UX04 rivedrà precisione visiva e pari merito. Il dettaglio non contiene più details/summary per gli argomenti; collega alla directory già filtrata per libro. UX04 completerà le graduatorie individuali, ancora limitate alle prime 100 righe.

## Verifiche
`python tools/test-center-ux03.py` (20 controlli specifici, oltre alle fixture R08A/B rieseguite); `php tools/test-center-filter-ux03.php` (17 controlli). `python tools/test-all.py` include entrambe. Il test DBAL R08B è esteso con 8 controlli UX03, da eseguire con `--full` nell'ambiente locale. Le query sono state inoltre verificate in sola lettura sul DB della baseline, senza modifiche e senza esportare dati personali o testi dei quesiti.

## Prove manuali
1. Accedi con il tuo account di test: confronta le posizioni nella directory con la graduatoria del libro/argomento. Controlla che Le mie mostri soltanto le classifiche in cui sei qualificato.
2. Cerca un argomento e applica insieme filtro libro, tipo, partecipazione. Verifica contatori globali, conteggio filtrato, pagine e azzeramento. Prova anche risultati vuoti e testo accentato.
3. Verifica attive, popolate, vuote (una classifica vuota può essere attiva); rispondi a una nuova domanda competitiva e ricarica. Il ripasso non deve aumentare l'attività competitiva.
4. Apri una classifica, torna all'elenco tematico filtrato; prova Gioca con sessione attiva e senza (riutilizza UX01–02). Una richiesta senza quesiti competitivi disponibili resta gestita dal motore esistente.
5. Ripeti senza login, desktop e mobile; verifica focus, titoli lunghi, form e pulsanti. DBAL/Twig/browser non eseguiti nel container.
