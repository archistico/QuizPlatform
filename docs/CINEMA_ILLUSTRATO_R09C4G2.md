# R09C4G2 — Cinema illustrato: integrazione controllata

## Riscontro e decisione

G1 è collaudata secondo conferma utente. Riaperto l'EPUB Cinema di SHA-256 `138ad01e15dc4c5382e5c28a05a05a197c9e90e547c261ad92b6bd7cbaa6d74b`. Tutti i dieci esercizi chiedono di indovinare film/serie da cinque elementi, senza elenco di alternative. Non sono quindi importabili fedelmente nel motore a risposta singola. Non implementare risposte libere, autovalutazione o cruciverba senza approvazione esplicita; l'utente ha espresso incertezza sulla funzionalità. Conservare Vacanza in staging, valutare in seguito le eventuali parti già chiuse. Non inventare opzioni o modificare una chiave per sbloccare l'importazione.

| Quesito | Pagina risposta | Esito |
|---|---|---|
| Pagina012 | Pagina015 | Forrest Gump |
| Pagina027 | Section0002 | INCEPTION |
| Pagina039 | Section0004 | Thelma & Louise |
| Pagina051 | Pagina053 | Scarface |
| Pagina065 | Pagina068 | US |
| Pagina080 | Pagina083 | Parasite |
| Pagina094 | Pagina097 | KING KONG |
| Pagina109 | Section0007 | BOHEMIAN RAPSODY (grafia della fonte; hold editoriale) |
| Pagina122 | non identificata | hold, nessuna inferenza dalle figure |
| Pagina136 | Pagina139 | DEXTER |

Pagina123/124: cruciverba, definizioni originali, griglia e soluzione distinte; non giocabile.

## Staging e sicurezza

`data/staging/cinema/source.json` registra testo, capitolo, posizione, fonti, hash e ordine delle immagini, soluzione letterale e stato editoriale. 18 riferimenti visivi per i dieci esercizi, due immagini per il cruciverba. Tutti e 20 gli asset sono decodificati e ricodificati in PNG RGBA, anche il singolo GIF statico. Dimensioni e pixel RGBA identici all'originale; file PNG nuovi senza metadati aggiuntivi, con soli chunk IHDR/IDAT/IEND. Non sono stati ridisegnati né ritagliati. Questo non costituisce certificazione semantica dei contenuti delle immagini. Il registro conserva l'hash del raster sorgente, quello dei pixel e quello del PNG distribuito. Controllo con `App\Content\RasterMedia` effettivo. Non esporre `data/staging` o la radice del progetto via HTTP. Non sono inclusi file di review approvati né opzioni editoriali inventate.

Riproduzione offline: `python tools/stage-cinema-r09c4g2.py /percorso/Cinema.epub /percorso/staging-vuoto` (Pillow e lxml; stessa edizione, stessa toolchain per identità byte dei PNG). Test opzionale `python tools/test-cinema-stage-r09c4g2.py --epub /percorso/Cinema.epub`.

## Adattamenti chiusi: predisposizione, non attivazione

Il caricatore permette solo di creare bozze per otto esercizi con titolo sorgente non sospeso. `review-template.json` è un modello privato con `approved:false`, liste di alternative e descrizioni alt vuote. Un adattamento non è una trascrizione fedele: le alternative errate sono aggiunte editoriali e vanno approvate, devono essere plausibili e non creare ambiguità; descrizioni alt da verificare perché non anticipino il titolo. Prima di scegliere questa strada chiedere decisione sul formato, e conservare la revisione editoriale. Le due eccezioni e il cruciverba non sono accettati dal caricatore.

Anteprima non mutante: `python tools/load-cinema-r09c4g2.py`. Dopo eventuale approvazione, copiare il template fuori dallo staging e compilare `options` (2–50 stringhe distinte, esattamente un titolo della soluzione originale), `image_alt` (una descrizione per immagine, in ordine), `approved:true` solo per gli esercizi approvati. `python tools/load-cinema-r09c4g2.py --review <file>` esegue anteprima e validazione PHP. `--apply` richiede il file review esplicito, non pubblica mai; usare a server fermo, su DB sviluppo, con backup SQLite automatico. Il caricatore verifica hash del manifest e degli asset, rileva revisioni non applicabili tramite identificazione del libro/capitolo, rifiuta topic illustrati già presenti, preserva il catalogo precedente. Crea un topic in bozza (visibilità derivata dall'assenza di revisioni pubblicate) per macroarea esistente, una domanda, revisione, alternative, allegati prompt e audit save con actor NULL come gli altri caricamenti offline. Tutto nella stessa transazione. L'accesso a CLI/file DB è amministrativo locale, non una route web; non sostituisce autorizzazione web. L'editor G1 resta bloccato per le revisioni illustrate: approvazione e editor media-aware sono ancora da implementare, nessuna pubblicazione automatica. Test con alternative sintetiche esclusivamente in memoria; non sono proposte editoriali.

## Conservazione e gate

Database distribuito identico a G1 (7.912 domande, sei libri, sei migrazioni, ranking v2). Non ripetere migrazioni o ranking activation. Conservare DB locale più recente. Nessun nuovo libro o quiz giocabile. I tre libri R09C4D restano caricabili con procedura precedente. Test di staging reali su copia in memoria, parità catalogo e rollback a metà batch; verifica PHP delle classi RasterMedia e RevisionInput, non del kernel Symfony. Il runner cumulativo include il nuovo gruppo. Eseguire `python tools/test-all.py --full` localmente. Non occorre riavviare l'audit browser per una modifica esclusivamente offline, a meno che si desideri un collaudo cumulativo completo. Diritti di pubblicazione da verificare prima di esporre qualsiasi contenuto.


**Decisione R09C4H:** gli esercizi aperti, gli adattamenti a scelta chiusa degli stessi e il cruciverba sono sospesi per decisione utente. Conservare integralmente lo staging privato; non applicare il caricatore Cinema e non sviluppare il motore a risposta libera fino a nuova decisione esplicita.
