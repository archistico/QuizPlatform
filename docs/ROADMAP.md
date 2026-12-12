# Roadmap operativa — R09C6C1

Baseline dati R09C5D2B; runtime R09C6C1; ultimo full riferito 58/0/10, compatibile con B1B; B2/B3/C1 da confermare. Il database aggiornato e le cinque regressioni mirate appartengono a D2B. R09C6A riordina documentazione e inventario senza alterare runtime, schema o contenuti.

## Ordine di lavoro attuale

| Fase | Stato | Obiettivo e criterio di completamento |
|---|---|---|
| R09C6A | Eseguito, collaudo locale non ripetuto | Documentazione corrente, inventario applicativo, registro gate unico, conservazione delle evidenze e integrità del pacchetto. |
| R09C6B1 | Implementato; full locale aperto | Ricognizione per modulo e loader tipizzato delle 14 risorse SQL, senza modifiche agli statement. |
| R09C6B1A | Documentazione aggiornata | README con creazione SQLite, migrazioni, configurazione Google OIDC e avvio da zero. Runtime e DB invariati. |
| R09C6B1B | Esito locale 58/0/10 compatibile | Rimozione data/evidence dal progetto, archivio storico separato, registro redazionale in config, var solo DB nel pacchetto. |
| R09C6B2 | Implementato; full locale aperto | QuizPlay orchestra avvio, risposta, abbandono e cambio sessione; EditorialAudit centralizza otto scritture PHP nella transazione chiamante. |
| R09C6B3 | Implementato; full locale aperto | Selezione quiz come risorsa SQL, contratto di parità, analisi statica ORM e dipendenze; ottimizzazioni e unificazione delle regole differite a C5E. |
| R09C6C1 | Implementato; full locale aperto | Titoli descrittivi per 23 pagine (19 aggiunti), nomi accessibili contestuali, pulizia CSS conservativa, regressioni Chromium su fixture. |
| R09C6C2 | Prossimo; richiede collaudo locale reale | Audit UX06 su Symfony a desktop/mobile, tastiera, flussi autenticati e messaggi; correggere soltanto difetti riprodotti. |
| R09C6D | Pianificato | Consolidamento editoriale: registro delle segnalazioni e workflow persistente (A09), decisioni sui residui tipografici (A04), approvazioni e diritti (A14), privacy/retention (A15). Non pubblicare automaticamente. |
| R09C6E | Pianificato | Gate cumulativo, verifica integrità, preparazione di un handoff pulito; aggiornamento del registro A01–A18. |
| R09C5E1–E2 | Differito, non concluso | Audit prestazioni e ottimizzazioni motivate su catalogo completo e utenti sintetici; prima della beta, anche se la numerazione precede C6. Misurare prima di cambiare indici o journal. |
| R09C7 | Bloccato da gate | Installazione pulita, dipendenze, contenuti approvati, decisioni competitive, privacy, produzione, backup/ripristino, OAuth/hosting e gate finali. |

La sequenza C6B–E è una proposta operativa di consolidamento, non un'autorizzazione a modificare regole o pubblicare contenuti. Gli interventi C5E possono essere anticipati se necessari a un refactoring C6. Non dichiarare una beta pronta senza chiusura documentata dei gate.

## Congelamenti espliciti

- Vacanza R09C4G4A–D: sospeso su richiesta utente, anche gli adattamenti a scelta multipla. L’analisi iniziata in chat non è un lotto consegnato. Fonte e staging privato preservati; nessuna importazione.
- Risposte libere, cruciverba, adattamenti Cinema: sospesi. Il motore a risposta singola e l’infrastruttura media restano invariati.
- R09C5D3: nessun ranking v3, quote fisse e sessioni miste solo proposte. A05/A06/A10 ancora aperte. Non confondere sospensione dell'implementazione con chiusura dei rischi.
- Pubblicazione tipografica R09C4H: procedura collaudata, non applicata al DB; 769 candidate pronte al piano D2B, 186 da revisionare. Non autorizzata automaticamente.

## Baseline e storico

C5B/C5C hanno superato il full locale D2A dopo le correzioni Windows. D2B integra i nove libri e non cambia i servizi. Le fasi C5D1/D2 sono diagnosi e disegno, non una nuova policy. I precedenti incrementi rimangono documentati nei dossier e nello snapshot `history/ROADMAP_R09C5D2B.md`. Lo stato corrente delle criticità è in `STATO_PROGETTO.md`.
