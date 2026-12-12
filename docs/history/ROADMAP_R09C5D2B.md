# Roadmap
R01 — audit strutturale e simulazione deterministica iniziale (eseguiti).
R02 — simulazione a sessioni, Monte Carlo con difficoltà sintetiche e sensibilità parametri; definire ranking tematico e generale, soglie, parità, ripetizioni e abbandoni.
R03 — specifiche consolidate e prototipi UI.
R04 — inizializzazione Symfony, schema Doctrine e SQLite.
R05 — importatore e revisione editoriale.
R06 — catalogo e quiz.
R07 — Google OIDC e profilo.
R08 — progressi e classifiche.
R09 — amministrazione, sicurezza, privacy, test e deploy.
Numerazione preliminare, da consolidare con approvazione.

Aggiornamento R02: simulazione a sessioni completata; sensibilità sistematica dei parametri, abbandoni e calibrazione difficoltà ancora aperti. R03A: confronto con difficoltà nota sintetica, soglie e strategie di omissione; R03B: consolidamento regole e prototipi UI (prima del runtime Symfony).

R03A eseguita: confronto difficoltà sintetica, omissione appaiata e prototipo di contratto sessione. R03B prossimo: consolidare scelta della classifica generale (percorso a quote o libera), condizioni di ammissione, regole scadenza/ripasso, prototipi UI. Calibrazione reale differita dopo disponibilità utenti; non dichiarare IRT validato empiricamente.

R03A2: primo confronto ibrido globale/locale eseguito. Resta aperto il vantaggio residuo dell'omissione, la sensibilità dei parametri e il confronto con percorso a campione assegnato (R03A3, proposta). R03B segue il consolidamento delle regole. Nessun runtime Symfony ancora.

R03A3 eseguita: analisi sensibilità 16 configurazioni, 500 scenari; candidato w=.2,k=10 confermato per la progettazione, non validato empiricamente. R03B prossimo: design, specifiche, definizione/test formula di avvio senza calibrazione e percorso libero. Percorso assegnato non approvato. Calibrazione reale differita.

R03B: prototipo navigabile e proposta di design realizzati. Gate aperti: approvazione grafica, formula cold-start, scadenze e perimetro classifica multi-libro. R04: infrastruttura Symfony/Doctrine/SQLite, migrazioni e test; mantenere separato il dominio da Twig e autenticazione. Nessun backend ancora.

R04: scaffold, migrazione iniziale, schema e mapping catalogo parziale; gate Composer/Doctrine/SQLite locale aperto. R05 dopo verifica effettiva del boot e della migrazione.

R05: estrazione EPUB e staging verificati, importatore DBAL in bozza predisposto (integrazione non eseguita). 37 revisioni editoriali, 10 soluzioni sospese. Gate R04 ancora aperto. R06: catalogo e quiz con contenuti sintetici o approvati; pubblicazione reale subordinata a revisione, formattazione e autorizzazioni.

R06A: catalogo pubblico Twig/DBAL predisposto, query SQLite verificate su fixture sintetiche. Gate HTTP/Composer ancora aperto. R06B: motore sessioni e prima esposizione; R06C: risposte, risultati, ripasso.

R06B: SessionEngine DBAL predisposto, test integrazione da eseguire; R06C prossimo (conferma, avanzamento, risultati e ripasso).

R06C: answer/results/startReview service implemented; integration pending. R07 next: identity, Google OIDC, nickname, authenticated routes and CSRF; markup and withdrawn revision policy remain open.

R07A: integrazione Google OIDC e profilo minimale predisposti; 20 controlli PHP puri superati, integrazione HTTP/DBAL/OIDC aperta. R07B: interfaccia quiz autenticata, nickname e profilo. R08A: ranking ibrido cold-start; R08B: classifiche e percorso; R08C: statistiche.

R07B: route quiz autenticate, form CSRF, correzione PRG, risultati e ripresa predisposti; collaudo Symfony/DBAL/Twig/browser aperto. R08A prossimo: ranking locale cold-start, qualificazione, versione algoritmo e test; difficoltà reale differita.

R08A: formula locale cold-start, query evidenze, qualificazione, livelli e ricalcolo versionato predisposti. Test puri PHP e SQL superati; equità cold-start e integrazione DBAL/console aperte. R08B prossimo: classifiche pubbliche per libro e argomento, percorso, parità, versione attiva e aggiornamento snapshot. R08C statistiche personali. Nessuna classifica multi-libro comparabile definita.

R08B: classifiche per libro e tema, percorso autenticato, aggiornamento snapshot individuale predisposto; SQL verificato, DBAL/HTTP/Twig ancora aperti. R08C prossimo: statistiche personali e storico, distinguere copertura didattica e competitiva. R09A: pubblicazione editoriale e invalidazione/ricostruzione atomica snapshot. R09B: sicurezza/privacy; R09C: collaudo cumulativo. Equità cold-start e prestazioni ranking ancora aperte.

R08C: statistiche didattiche per libro/macroarea/argomento, indice competitivo separato e storico paginato predisposti. Query verificate con SQLite sintetico, integrazione aperta. R09A prossimo: amministrazione editoriale, validazione e pubblicazione controllata, invalidazione snapshot; R09B sicurezza/privacy, R09C collaudo. Nessun deploy prima del gate cumulativo.

R09A: pannello editoriale con autorizzazione tramite subject Google, revisione in bozza, approvazione esplicita, pubblicazione parziale consapevole, ritiro e ricostruzione ranking predisposti. Report R05 consultabile; revisione effettiva dei 37 casi ancora aperta. Test puri passati, integrazione DBAL/HTTP/Twig aperta. R09B: sicurezza/privacy, gestione account e audit; R09C: collaudo cumulativo, no deploy prima del gate.

R09B: impostazioni account, scadenze sessione, cancellazione e audit editoriale, header e configurazione cookie prod predisposti. Migrazione additiva 15 tabelle. R09C: blocco espansione e collaudo reale cumulativo; verifica sicurezza, equità cold-start, concorrenza, contenuti e autorizzazioni prima di pubblicare.

R09C1: audit statico parziale, registro A01–A17 in docs/AUDIT_R09C1.md. Runtime invariato; prossimo R09C2 ambiente e runner.


## Baseline locale e revisione UX
R09C2A: adottata integralmente la versione funzionante locale; database e configurazione di sviluppo conservati. R09C2B: runner cumulativo predisposto, gate full aperto. UX01 e UX02 implementati; SQL, regressioni e lint eseguiti, HTTP/DBAL/Twig/browser aperti. Prossimo UX03 centro classifiche; UX04 dettaglio, UX05 revisione CSS, UX06 browser. Seguono R09C3A/B/C, R09C4/5/6/7 come dettagliato in UX01_UX02.md.

UX03: centro classifiche unico con filtro partecipazione/libro/tipo, ricerca e ordinamento, conteggi 24h/7gg, posizione personale senza limite top 100, progresso tematico e per macroarea, paginazione directory 24 schede. Formula/schema invariati. SQL e filtri PHP verificati; integrazione Twig/DBAL/browser aperta. Prossimo UX04 dettaglio graduatorie.

UX04: dettaglio graduatorie, posizione personale e contesto, 25 righe/pagina, pari merito attraverso le pagine, precisione visiva adattiva, attività/qualificazione e CTA quiz. SQL e regressioni eseguiti, DBAL/Twig/browser aperti. Prossimo UX05, poi UX06.

UX05: consolidamento CSS applicativo e 20 template su 27 modificati; contratti form invariati; fixture Chromium a sei larghezze (119/119 controlli inclusi statici), runner cumulativo 19 gruppi passati, 9 integrazioni saltate. Gate UX06: collaudo sito Symfony reale, desktop/mobile/tastiera; mantenere aperte le attività R09C3A/B/C e successive.

UX06: runner audit browser reale predisposto (copia temporanea, migrazioni, sessioni sintetiche, screenshot, verifiche e report ZIP); autotest indipendente eseguito. Gate HTTP/Twig/DBAL e revisione visiva ancora aperti. Prossimo: esecuzione locale e correzione dei difetti riscontrati (UX06A), poi R09C3A soglie adattive, R09C3B alternative, R09C3C ritiri, R09C4 tipografia, R09C5 sicurezza/concorrenza/equità, R09C6 documentazione, R09C7 beta.

UX06A: ricevuto collaudo Windows UX06 (27/28 gruppi eseguiti; 1 opzionale saltato). Symfony, DBAL, Twig, migrazioni e PRAGMA verificati per la configurazione test locale; A02 verificato in tale ambiente. Correzione del close SQLite negli strumenti e del binding del selettore RankingCenter. Gate browser rimane aperto: ripetere full e audit, poi revisione screenshot e solo dopo R09C3A. A01 resta da completare con audit dipendenze/ambiente di produzione; gli altri rischi non si considerano automaticamente chiusi.

UX06A: il 12/12/2026 l’utente riferisce tutti i test passati dopo la richiesta di ripetere full e audit browser. Report non ricevuto; revisione estetica aperta.

R09C3A1: confronto read-only delle soglie su 6 libri e 7910 domande eleggibili, 4 modelli, simulazione accoppiata su 219 argomenti. Proposta macroaree con quote limitate al catalogo e soglie tematiche sqrt; runtime invariato. R09C3A2: adozione versionata e collaudo, poi R09C3B/C. Vedi QUALIFICAZIONE_R09C3A.md.

R09C3A2: implementazione policy v1/v2 con migrazione additiva del selettore `ranking_policy`, default v1; comando `app:ranking:activate` con rebuild atomico di tutti i libri e switch finale, aggiornamento solo versione attiva. Soglie area adattive e tema sqrt, punteggi invariati. Parità SQL/PHP sul catalogo reale in copia in memoria, 225/225 centro/dettaglio. DB incluso non migrato. Gate full e browser --adaptive da eseguire localmente prima dell'attivazione. Prossimo R09C3B dopo gate; restano R09C3C, R09C4/5/6/7. Revisione estetica screenshot aperta.

R09C3B: editor dinamico da 2 a 50 alternative, selezione solidale con la riga, validazione server, nessuna nuova migrazione. Test PHP e fixture Chromium superati, 90/90 revisioni reali oltre 10 alternative validate in sola lettura. Test DBAL e audit browser estesi, da eseguire insieme al gate R09C3A2 non ancora confermato. Prossimo R09C3C (ritiro durante sessioni aperte e invalidazione); revisione estetica screenshot aperta.

R09C3C: ritiro esplicito neutro, esclusione delle revisioni ritirate dalla coda, risultati/storico con invalidated, chiusura delle sessioni esaurite, correzione neutra per form obsoleti, filtro ripasso/progressi e parità delle evidenze. Migrazione dati 20261212000904 (schema invariato); database distribuito immutato. 16/16 test SQL indipendenti; test DBAL e browser estesi da eseguire localmente. A03 implementato, A13 allineamento evidenze implementato, A05 e qualificabilità individuale dopo invalidazione restano aperti. Prossimo R09C4 tipografia, dopo gate cumulativo; revisione estetica screenshot aperta.

R09C4A: grammatica tipografica ristretta PHP, colonne opzionali, import draft con verifica testo/markup, editor sorgente, Twig con rivalidazione e fallback escapato, nessuna modifica DB distribuito. Audit EPUB 2505 campi (336 formattati, 116 domande); 501/501 testi e alternative esatti. A04 pipeline implementata, recupero contenuti esistenti e gate DBAL/Twig/browser aperti. R09C4B prossimo: recupero controllato, nessuna riscrittura automatica delle revisioni pubblicate. Vedi TIPOGRAFIA_R09C4.md.

R09C4B: recupero assistito tipografico da JSON locale dell'EPUB noto, preview con digest, creazione atomica di sole bozze dopo conferma e autorizzazione redattore. Sul DB distribuito 109 candidate sicure (317 campi), 7 escluse per segnalazioni R05 (19 campi). DB invariato, nessuna migrazione nuova. 31 gruppi indipendenti superati, 13 integrazioni/console da eseguire localmente. R09C4C prossimo: approvazione batch esclusivamente tipografica con verifica di parità evidenze, decisione sulle sette segnalate e gate locale. A04 recupero in attesa di applicazione, A05 sostanziale ancora aperto. Seguono R09C5/6/7; revisione estetica screenshot aperta.

R09C4B1: collaudo locale R09C4B del 12/12/2026 ricevuto (40/41 gruppi eseguiti, EPUB opzionale saltato). DBAL completo superato, Twig locale fallito ma Twig isolato e rendering tipografico HTTP superati. Il router audit serviva solo CSS, causando 404 JS editor; ora serve asset statici consentiti esistenti, con preflight HTTP MIME/byte e diagnostica. Full runner usa una copia temporanea fresca senza cache/config/DB locale. 28 controlli harness, 31 gruppi indipendenti e tre prove HTTP con front controller sintetico superati; gate locale full/browser da ripetere. R09C4C (approvazione batch) non avviato.

### R09C4D — Acquisizione nuovi EPUB (anticipata su richiesta)
R09C4B1: test locali tutti passati secondo conferma utente. R09C4D: estrazione e caricamento offline dei tre nuovi libri verificati in copia SQLite; cinque libri già presenti mantenuti. Collaudo locale/importazione effettiva da confermare. R09C4C (pubblicazione cumulativa tipografia) resta aperto; audit per fonte dei cinque libri esistenti, immagini Cinema e 18 quesiti Difesa da rivedere. Successivamente R09C5–C7.

R09C4E: audit strutturale su otto fonti, 12464 record DB (escluso demo), 12283 abbinati, 12153 senza flag; registro riproducibile, 311 record da approfondire o sospesi. Cinema non chiuso (51 standard non estratti, 181 record DB non abbinati, esercizi speciali da studiare); MiC 9/14 da recuperare, 501 libri 445/447 da verificare. R09C4E1: completamento audit Cinema e decisioni sulle discrepanze, senza correzioni automatiche; R09C4F recupero tipografia multi-libro, R09C4G immagini, R09C4H pubblicazione cumulativa (include C4C). R09C4D collaudo/import locale ancora da confermare. Vedi AUDIT_CATALOGO_R09C4E.md.

R09C4E1: R09C4E collaudata localmente secondo log utente (42 passati, 0 falliti, 1 facoltativo saltato). Riconciliazione Cinema 1629/1629, 1623 senza flag; 6 da rivedere, Sophia Loren 2 senza testo, 10 esercizi illustrati e cruciverba non importati. 501 libri 445/447: testo della soluzione coincide con DB, lettera discordante. MiC 9/14: chiave B, contesto visivo assente. 70/70 riferimenti media risolti. Nessuna correzione contenuti, modifica runtime o migrazione. Vedi AUDIT_CINEMA_R09C4E1.md. Prossimo R09C4F recupero tipografico su associazioni sicure; R09C4G immagini, R09C4H batch editoriale; R09C5–C7. Importazione effettiva dei tre nuovi libri nel DB locale non confermata.

R09C4E2: acquisizione tre nuove fonti su richiesta. RIPAM: 800/800 quesiti identici a Difesa, nessun duplicato; Scuola: 100 quiz commentati indicati come supplemento esterno, richiedere file originale; Vacanza: 166 gruppi, 223 soluzioni, 222 rimandi, 188 JPEG in staging privato. Nessuna modifica applicativa o migrazione. R09C4F resta recupero tipografico multi-libro, R09C4G supporto immagini condiviso Cinema/Vacanza; valutare modalità non competitiva per esercizi liberi e sottodomande Vacanza prima di schema/ranking. R09C4H approvazione batch. Vedi ACQUISIZIONE_R09C4E2.md.

R09C4E2A: R09C4E2 collaudata localmente secondo conferma utente. Aggiornamento del solo DB distribuito con il file utente già migrato (5/5), policy v2 attiva, 6 libri/7.912 domande. I tre libri R09C4D non sono ancora nel DB ricevuto; mantenere disponibile il caricatore senza applicarlo automaticamente. Nessuna modifica runtime; prossimo R09C4F.

R09C4F1: primo inventario tipografico riproducibile su otto EPUB; 12.465 record fonte (incluso MiC mancante), 808 candidati/1.364 campi enfasi, 4.798 campi grassetto uniforme separati, 288 Docente già formattati in staging, 119 hold editoriali e 138 allineamenti da approfondire. DB R09C4E2A invariato, v2 attivo. Nessuna scrittura o migrazione. R09C4F2: completamento allineamenti, spiegazioni, verifica enfasi nelle alternative e staging multi-libro; R09C4G1–4 immagini/rompicapi, R09C4H approvazione cumulativa. Vedi TIPOGRAFIA_MULTILIBRO_R09C4F1.md.

R09C4F2: risolti 130 allineamenti degli esercizi trasformati Cinema; 8 residui da approfondire. 1.297 spiegazioni non flaggate MiC/Docente riconciliate, 149 campi recuperabili. 955 candidate/1.511 campi, 186 hold alternative; 729 ready nel DB utente e 40 aggiuntive dopo import Docente. Staging CLI multi-libro con hash del piano, autorizzazione, lock e transazione; nessuna bozza creata nel DB distribuito. 35 gruppi indipendenti, lint 82/82, replay identico, prova in memoria tramite planner PHP; gate DBAL/console/Twig da eseguire localmente. Vedi TIPOGRAFIA_MULTILIBRO_R09C4F2.md. Prossimo R09C4G1 infrastruttura immagini, G2 Cinema, G3/G4 Vacanza, H approvazione cumulativa. Restano aperti 186 hold, 8 allineamenti, le anomalie editoriali pregresse e il collaudo locale F1/F2.


R09C4G1: infrastruttura media privata per revisioni, PNG/JPEG BLOB, slot domanda/alternativa/spiegazione, autorizzazione per assignment esposto e risposta confermata, rendering Twig/CSS, guard contro perdita asset nel vecchio editor. Migrazione 20261212000906 applicata alla copia DB utente via SQLite e registrata (6/6), v2 conservata, tutti i record precedenti invariati. Nessuna immagine reale importata. Collaudo DBAL/Twig/browser Symfony locale da eseguire; F1/F2 non ancora confermati. Vedi IMMAGINI_R09C4G1.md. Prossimo G2 (Cinema: decodifica, associazioni, editor/import; separare esercizi non a risposta chiusa), poi G3/G4 Vacanza, H approvazione cumulativa.

R09C4G2: G1 collaudata localmente secondo conferma utente. Tutti i 10 esercizi illustrati Cinema sono originalmente aperti, non esistono alternative originali; nove soluzioni testuali identificate (una con grafia da rivedere), una assente. 20 asset ricodificati PNG con parità pixel RGBA, staging privato, griglia e soluzione cruciverba separate. Otto adattamenti a risposta chiusa predisponibili mediante revisione esplicita, senza inventare alternative; caricatore atomico di sole bozze, nessuna pubblicazione o modifica DB. Editor illustrato e approvazione media ancora da implementare. G3 (risposta libera) e G4 (Vacanza, per le parti aperte) sospesi fino a decisione utente; G2 da completare con adattamento autorizzato o conservazione in staging, senza bloccare H (approvazione tipografica), C5–C7. Vedi CINEMA_ILLUSTRATO_R09C4G2.md.


## R09C4H — decisione e gate correnti

Decisione utente: sospendere gli esercizi aperti e proseguire con il consolidamento. G3 (risposte libere), G4 (Vacanza aperto), adattamenti Cinema G2 e cruciverba sono sospesi, non in sviluppo attivo. Staging e infrastruttura media preservati. Nessuna conversione automatica in quiz chiusi. H: pubblicazione tipografica esplicita per candidate testuali senza modifiche alle alternative; hash distinto, autorizzazione, lock e transazione unica, audit doppio; bozze preesistenti e media esclusi. Prova di 729 pubblicazioni in memoria, parità delle 225 graduatorie in entrambe le versioni, senza ricalcolo snapshot. DB G2 invariato; nessun contenuto pubblicato. Full DBAL/console/Twig da collaudare. Prossimo: R09C5A audit di sicurezza, concorrenza ed equità con revisione delle criticità R09C1, poi C6 consolidamento e C7 beta. Restano aperti i 186 hold tipografici, gli 8 allineamenti, le anomalie editoriali, i diritti e l’import effettivo dei tre libri R09C4D.


## R09C5A — audit trasversale

Registro operativo: AUDIT_R09C5A.md. 17 criticità originarie rivalutate: 4 chiuse, 4 parziali, 9 aperte; 12 osservazioni isolate riprodotte (A05/A07/A08/A10/A13); nuovo A18 P0 per confezionamento produzione separato. Nessun cambio runtime/DB e nessuna migrazione. C5B A02/A07/A08; C5C A01/A10/A12/A18; C5D A05/A06/A10/A17; C5E prestazioni; C6 A04/A09/A14/A15 e consolidamento; C7 gate beta. Nessuna espansione del motore di quiz. Collaudo locale H/C5A ancora aperto.


## R09C5B — concorrenza

A02/A07/A08: middleware corretto, lock writer-first centralizzato, retry limitato alla sola acquisizione, cleanup commit, risposta 503 e indice unico parziale su tutte le sessioni aperte. Migrazione 00907 applicata alla copia del DB (7/7, v2, record invariati). 25/25 verifiche SQLite e 41 gruppi indipendenti passati; gate DBAL/HTTP ancora aperto. Registro operativo C5A da leggere insieme a CONCORRENZA_R09C5B.md. Prossimo C5C sicurezza, poi C5D/C5E/C6/C7. Esercizi aperti sospesi.


## R09C5C — sicurezza applicativa e distribuzione

A12 parziale: limitatore file-based per azione/IP (IPv6 /64), 600 s, 429/503, verifica con 20 processi PHP; policy prod HTTPS/host, no debug, strict session mode e hardening OIDC. A18 parziale: generatore ZIP sorgente prod per allowlist, senza DB, segreti, staging, vendor o test; mantiene il registro flag R05 richiesto dall'editor. A01 parziale: lock invariato, 58 pacchetti runtime, audit online/boot prod aperti. A10 ancora aperta: nessun tombstone o nuova persistenza identificativa anti-reset. A02/A07/A08 implementate in C5B, collaudo locale non ancora confermato. Nessuna migrazione, nessun cambio al ranking. Vedi `PRODUZIONE_R09C5C.md` e `evidence/r09c5c/`. Prossimo C5D: A05/A06/A10/A17, distinguere refuso da correzione sostanziale, simulazioni statistiche riproducibili e parità PHP/SQL. C5E prestazioni, C6 consolidamento editoriale/privacy e C7 beta. Esercizi aperti sospesi.


## R09C5D1 — diagnosi di equità

Audit riproducibile con 10.000 repliche appaiate, 99 verifiche, 30 confronti center/topic e 46 casi PHP. Vantaggio selezione 19+1 rispetto a 10+10 +16,816567 punti nel modello sintetico; 9/22 macroaree del DB permettono strutturalmente 19+1. A05/A10 riprodotti su fixture; A17 parità osservata ma costanti duplicate. Nessun cambio formula, runtime o DB. A05/A06/A10 aperti, A17 parziale. C5D2: valutare quote e percorso competitivo generale e politica di invalidazione, con decisione esplicita; poi C5E/C6/C7. Esercizi aperti sospesi. Vedi `EQUITA_R09C5D1.md`.


## R09C5D2 — disegno competitivo

Analisi a quote fisse: minimo 1/2/5 per topic, 306 controlli e 30.000 repliche, 6 libri effettivi e 3 importati solo in memoria. Proposta min 2: 96 domande Amanti dei libri, 218 Cinema; sessioni miste non supportate dal runtime attuale. A05 invalidazione neutra e sostituzione con prime esposizioni valide, impossibilità di qualificazione esplicita senza ridurre quote personali. Nessun v3 attivo, nessuna migrazione o modifica runtime/DB. Vedi `EQUITA_R09C5D2.md`. Collaudo cumulativo locale differito (utente attualmente impossibilitato a testare), non segnare i gate precedenti come superati. Prossimo C5E1 audit prestazioni e indici su copia; D3 eventuale implementazione competitiva solo dopo approvazione del modello e verifica del contratto di epoca e delle sessioni. C6 consolidamento, C7 gate beta; esercizi aperti sospesi.


## R09C5D2A — correzione collaudo Windows

Log utente 60 PASS, 2 FAIL, 1 SKIP. C5B: conversione SQLSTATE HY000 nel commit fallito corretta tramite codice SQLite nativo e cleanup prima della conversione; C5C: fixture RSA indipendente da openssl.cnf globale. Nuovi test (21 doubles DBAL, 8 RSA reali), 45 gruppi indipendenti eseguiti in parti separate, lint 105/105; DB/lock/config invariati. Nessun aggiornamento vendor, schema o ranking. Collaudo locale precedente parzialmente superato, non chiudere C5B/C5C prima del nuovo full. Vedi `COLLAUDO_R09C5D2A.md`. Prossimo C5E1 dopo conferma; D3 ed esercizi aperti sospesi.


## R09C5D2B — database aggiornato e proposta Vacanza

R09C5D2A: collaudo full utente 65 PASS, 0 FAIL, 1 SKIP (EPUB facoltativo). Confermati i due test precedentemente falliti. Il caricamento dei tre libri è stato completato dall’utente. Nuovo DB distribuito identico al file ricevuto: 9 libri, 12.474 quesiti, 7 migrazioni, ranking v2. Cinque gruppi mirati rieseguiti sul nuovo DB (il test di importazione salta la sola prova shadow sul DB già popolato). Piano tipografico live: 769 ready, 186 hold, 512 confronti graduatorie invariati in simulazione. Nessuna pubblicazione effettuata.

Vacanza: l’utente chiede di creare alternative anziché introdurre risposte aperte. Proposta R09C4G4A: valutazione e adattamento editoriale dei 166 gruppi acquisiti, previa verifica delle singole soluzioni, delle immagini e dei distrattori; preferenza per quattro alternative, unica corretta, tracciabilità delle modifiche, escludere casi non deterministici. Nessuna nuova tipologia di gioco. Risposte libere, cruciverba e adattamenti Cinema restano sospesi. `docs/VACANZA_ADATTAMENTI.md`. Nessun adattamento inserito nel DB in questo incremento; analisi completa e revisione ancora da eseguire. R09C5E1 resta il prossimo task tecnico di consolidamento dopo il lotto editoriale Vacanza, se intrapreso.
