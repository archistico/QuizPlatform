# R09C4G1 — Infrastruttura per immagini

## Perimetro

Supporto alle immagini dei quiz a risposta chiusa: domanda, singola alternativa e spiegazione. Non sono ancora importati gli esercizi illustrati Cinema o Vacanza, né implementate risposte libere, associazioni globali, immagini intercalate a più blocchi di testo o cruciverba. Gli asset di staging rimangono fuori da `public`. La correzione automatica, il modello di sessione e il ranking non cambiano. L'editor web delle immagini è intenzionalmente rinviato: non è possibile salvare o approvare una revisione illustrata dall'editor testuale. Nessuna nuova libreria PHP o JS.

## Schema e confini

`revision_media` contiene revision_id, option_id opzionale (FK composta con revision_id), slot (`prompt`, `option`, `explanation`), posizione, MIME, dimensioni, testo alternativo, SHA-256 e bytes BLOB. Gli indici garantiscono ordine non ambiguo per slot o alternativa. Un trigger accetta allegati solo sull'ultima bozza; altri trigger impediscono modifiche al contenuto e cancellazioni da revisioni pubblicate/ritirate. Un guard temporaneo impedisce di creare una revisione successiva se l'ultima contiene immagini: non si perdono associazioni in un salvataggio testuale o recupero tipografico. Tale guard va sostituito con una procedura media-aware atomica quando si implementa l'editor illustrato. Anche eventuali tentativi batch vengono respinti e annullati dalla transazione; l'anteprima tipografica non classifica ancora specificamente questa condizione.

Scelta progettuale: BLOB SQLite anziché file statici, per mantenere backup e associazioni nello stesso database e impedire URL pubblici delle soluzioni. Non c'è deduplicazione tra record; valutare dimensione DB/backup quando aumenteranno gli asset. I file sorgente e gli asset di staging non sono esposti da route pubbliche. L'hosting dovrà avere document root esclusivamente `public/`, senza pubblicare la radice del progetto o la cartella `var`.

`App\Content\RevisionMedia::attach` è un servizio interno per acquisizioni offline autorizzate. Prima della scrittura controlla ruolo redattore, ultima bozza, libro non archiviato, associazione dell'alternativa, bounds e formato, e registra l'operazione nell'audit nella stessa transazione. Non esiste upload HTTP, download da URL, né CLI generica in questo incremento. Il metodo `EditorialCatalog::publishRevision` rifiuta per default una bozza illustrata; il flag interno `allowMedia` è usato esclusivamente nel test sintetico per esercitare il flusso futuro. Non è esposto dal controller editoriale.

Sono consentiti PNG/JPEG, massimo 5 MiB per immagine, 4096 px per lato, 12 milioni di pixel, 20 immagini per slot o alternativa, alt non vuoto (max 500 byte nel servizio). `RasterMedia` controlla metadati, delimitatori e SHA-256 alla lettura. Non è una decodifica integrale, non garantisce assenza di metadati o di payload nascosti, né sostituisce una sanitizzazione raster. In G2 occorre decodificare e ricodificare gli asset originali con una libreria raster offline, verificare resa/leggibilità, eliminare metadati superflui e approvare alt/posizioni (senza suggerimenti di soluzione). Nessun SVG, GIF, HTML o formato remoto.

## Autorizzazione e rendering

```
Sessione autenticata → assignment appartenente al giocatore
                     → revisione assegnata pubblicata / libro pubblicato
                     → exposed_at presente
                     → domanda + alternative: accessibili
                     → spiegazione: solo risposta correct/incorrect registrata
                     → omissione o ritiro: soluzione non accessibile
```

La query `database/media/visible.sql` è condivisa da lista e download. Le liste contengono solo metadati; per la correzione si mostrano esclusivamente immagini della soluzione corretta e spiegazione. Il controller `GET /quiz/{id}/media/{question}/{media}` verifica identità e appartenenza a ogni accesso. La query di download legge i byte nella stessa istruzione che verifica l'autorizzazione; nessuna chiave di soluzione è inviata nella lista della domanda. Le risorse non consentite ritornano 404 senza differenziare il motivo. Header: no-store, nosniff, CORP same-origin, MIME esplicito, disposizione inline. I contenuti già mostrati non possono essere revocati sul dispositivo del giocatore; non viene promessa protezione DRM.

Twig crea elementi `<img>` con route interna, attributi dimensioni e alt escapato, senza `raw`, script o bytes incorporati. CSS conserva le proporzioni entro la colonna di domanda e alternativa. Le immagini sono aggiunte dopo il testo del relativo slot; l'intercalazione di testo/immagini dei rompicapi richiede un modello a blocchi in G3.

## Migrazione e verifica

Migrazione `Version20261212000906` legge `database/schema-r09c4g1.sql` in 8 statement separati dal marker `-- statement`. Il DB distribuito deriva dall'ultimo file utente R09C4E2A: eseguiti esattamente gli statement SQL con SQLite Python e registrata la versione nella tabella Doctrine nella stessa transazione; non è stata eseguita la CLI Doctrine in questo ambiente. Tutti i record delle 16 tabelle applicative precedenti e il precedente schema sono identici; 6 migrazioni, v2 attivo, nuova tabella vuota. Nessuna modifica alle partite o importazione dei nuovi libri. Il file originale utente è rimasto immutato. Su un DB locale più recente utilizzare la migrazione Doctrine dopo backup invece di sovrascriverlo.

Test indipendenti: SQL reale, parser PHP, contratti Twig/CSS, fixture Chromium, runner cumulativo. Le verifiche congelate F1/F2 con hash del DB originale sono state eseguite prima della migrazione; dopo la migrazione alcuni replay congelati risultano non applicabili per hash diverso, come previsto dai test. La prova DBAL nuova e l'audit browser reale sono predisposti ma richiedono vendor e pdo_sqlite locali. Eseguire `python tools/test-all.py --full`, `python tools/audit-browser-ux06.py --adaptive` e, facoltativamente, `python tools/test-media-ui-r09c4g1.py --browser`. Controllare `php bin/console doctrine:migrations:status` sul DB distribuito. Non serve riattivare ranking o ripetere migrazioni già registrate. Evidenze in `evidence/r09c4g1/`.

## Prossimo incremento

G2: studio e import controllato delle immagini Cinema, decodifica/ricodifica, associazioni e revisione editoriale. Non inventare alternative per trasformare esercizi aperti. Se necessario separare G2 in inventario, editor illustrato e import. G3/G4: blocchi ordinati, risposte libere, autovalutazione inizialmente non competitiva, Vacanza. H: pubblicazione tipografica cumulativa. Restano aperti i 186 hold alternative, otto allineamenti, le anomalie editoriali pregresse, i diritti di pubblicazione e i gate locali F1/F2/G1.
