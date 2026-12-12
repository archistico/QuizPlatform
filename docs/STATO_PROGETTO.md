# Stato del progetto e gate — R09C6C1

Riferimento: R09C5D2B, 12 dicembre 2026. Catalogo di sviluppo: 9 libri, 12.474 domande, 12.454 pubblicate nel DB di sviluppo, 20 bozze. Ranking `local-cold-v2`, 7 migrazioni. Non è una attestazione di correttezza editoriale o di diritti di diffusione.

## Collaudi: non confondere i livelli

| Evidenza | Esito | Perimetro |
|---|---|---|
| Full locale D2A, confermato dall’utente | 65 PASS / 0 FAIL / 1 SKIP | Include DBAL, Symfony about e lint Twig; risolve i due errori Windows del full precedente. |
| D2B, regressioni mirate | 5 gruppi positivi | Nuovo DB con nove libri, import già eseguito; dettagli `evidence/r09c5d2b/`. |
| C6A | Inventario e regressioni mirate | Nessun nuovo full locale; vedere `evidence/r09c6a/`. |
| Full locale riferito dopo B2 | 58 PASS / 0 FAIL / 10 SKIP | Conteggio compatibile con B1B, non attestazione dei test B2; versione non identificata nel solo riepilogo. |
| C6B3 | 42 PASS / 0 FAIL / 29 SKIP | Runner indipendente, 11 controlli di parità SQL, integrazioni locali e archivio storico non eseguiti. |
| Browser e hosting | Gate finale aperto | Non dedurre il collaudo di tutte le pagine HTTP o di produzione dal full CLI. |

Le evidenze storiche sono conservate nell’archivio separato R09C6B1B; non sono più presenti nel progetto operativo. Il full con archivio ripristina i nove gruppi storici in isolamento; il gate locale B2/B3/C1 resta aperto. R09C6B3 non cambia lo stato delle criticità di dominio; è un refactoring dei confini applicativi.

## Registro corrente delle criticità

Chiuso = criterio tecnico circoscritto soddisfatto; parziale = implementazione/evidenza ma gate residuo; aperto = decisione o intervento necessario. Priorità originali mantenute (A18 P0). P0 blocca la beta, P1 il lancio salvo accettazione motivata quando legittima; P2 miglioramento. Le chiusure A02/A07/A08 sono riferite al contratto testato, non a tutte le installazioni o al carico reale.

| ID | Priorità | Stato | Evidenza e residuo |
|---|---|---|---|
| A01 | P0 | Parziale | Lock presente e boot Windows collaudato. Audit Composer online, installazione pulita e boot prod aperti. |
| A02 | P0 | Chiuso | C5B/D2A: PRAGMA per connessione, riconnessione, full locale. Verificare anche sul futuro hosting. |
| A03 | P0 | Chiuso | C3C: ritiro neutro e chiusura sessione esaurita; regressioni DBAL. |
| A04 | P0 | Parziale | InlineText, F2/H collaudati; 769 candidate pronte, 186 hold alternative, 8 allineamenti non risolti. Pubblicazione esplicita e verifica visiva residue. |
| A05 | P0 | Aperto | Correzione sostanziale può mantenere evidenza precedente. D1/D2 hanno riprodotto e proposto una politica, non implementata. |
| A06 | P0 | Aperto | D1/D2: vantaggio di autoselezione quantificato su modello sintetico; nessun v3. Decisione competitiva prima della beta. |
| A07 | P1 | Chiuso | C5B/D2A: writer-first, retry limitato, rollback, registrazione concorrente; full locale confermato. Carico hosting separato. |
| A08 | P1 | Chiuso | Indice one_open_session e collaudo concorrente D2A. |
| A09 | P1 | Aperto | Registro storico R05 e audit successivi non sono workflow persistente unico. C6D. |
| A10 | P1 | Aperto | Reset tramite cancellazione/riregistrazione; nessun identificativo anti-reset persistente. Decisione proporzionata con privacy. |
| A11 | P1 | Chiuso | UX04: pari merito e paginazione, regressioni. |
| A12 | P1 | Parziale | C5C/D2A: rate limiting, OIDC, HTTPS/host, test HTTP e RSA. Restano OAuth reale e hosting, proxy, protezioni infrastrutturali, backup. |
| A13 | P1 | Chiuso | C3C: evidenze ritirate escluse; storico conservato. |
| A14 | P1 | Aperto | Audit strutturale, segnalazioni e staging non equivalgono a diritti o approvazione. Catalogo di produzione da approvare. |
| A15 | P1 | Aperto | Cancellazione DB attiva collaudata. Informativa, retention backup/log, diritti, incidenti, titolare e responsabili da definire. |
| A16 | P2 | Chiuso | SQL canonico, mapping ORM limitato; no schema:update/migrations:diff automatici. |
| A17 | P2 | Parziale | Parità PHP/SQL verificata su fixture; parametri duplicati restano rischio evolutivo. Congelare o centralizzare prima di modificare formule. |
| A18 | P0 | Parziale | Allowlist produzione verificata; DB pulito dei soli contenuti approvati, configurazione, deploy e controlli percorsi ancora aperti. |

Totale: 7 chiuse, 5 parziali, 6 aperte (18). Registro storico e criteri iniziali: `AUDIT_R09C5A.md`. Nessuna autorizzazione alla beta.

## Decisioni vigenti

Motore a risposta singola; allenamento e competizione distinti; una sola sessione aperta per giocatore; prima esposizione indipendente dalla modalità; omissione di quesito esposto penalizzata, non esposto no; risposte confermate immutabili. Policy v2 attiva, snapshot v1 conservati. Correzioni sostanziali: decisione aperta, non utilizzare una pubblicazione tipografica come rimedio. Il materiale Vacanza e Cinema aperto resta privato, non giocabile; nessun nuovo formato. Conservare sempre il DB utente più recente e non esporre `.env.local`, credenziali o dati di sviluppo. Nessun aggiornamento automatico delle dipendenze.

R09C6C1: miglioramenti semantici e CSS conservativo; non dimostra conformità WCAG né collaudo Symfony/browser reale. C6C2 resta aperto. Nessuna nuova funzionalità o decisione editoriale.
