# R09C4E2 — Acquisizione di tre fonti aggiuntive

## Esito e perimetro

Nessuna nuova domanda giocabile e nessuna mutazione del database in questo incremento. Il catalogo applicativo resta quello R09C4E1; i tre libri di R09C4D devono essere caricati localmente se non ancora presenti. Le nuove fonti sono state acquisite o riconciliate senza fabbricare alternative o chiavi.

| Fonte | Esito |
|---|---|
| ConcorsiRipam.epub | 20 batterie da 40 quesiti. Tutti gli 800 record coincidono in testo normalizzato, alternative ordinate, chiave originale e flag con il volume Difesa acquisito in R09C4D. Le 18 anomalie restano in bozza. Non importare un duplicato competitivo. |
| ConcorsoScuola.epub | Manuale teorico: 148 documenti nello spine. Indice e sezione finale rinviano a 100 quiz commentati da scaricare tramite QR. Nessuna batteria verificata nell'EPUB; occorre il supplemento originale. Non confondere con Docente.epub (300 quiz già acquisiti). |
| Vacanza.epub | 166 gruppi in 16 blocchi, 223 soluzioni numerate, 222 rimandi espliciti univoci (risposta 5 non referenziata). 149 gruppi contengono immagini. 158 riferimenti a immagini nei quesiti, 30 nelle soluzioni: 188 JPEG distinti conservati in staging privato. |

Il controllo RIPAM confronta i dati estratti con il JSON canonico della precedente importazione, non con una copia del database locale dell'utente aggiornata dopo la consegna. L'identità dei quiz non implica identità integrale delle edizioni; i metadati e i file originali sono distinti. Non dedurre il numero di quiz dal numero di posti del concorso. Per Scuola, la ricerca di pattern testuali non è una dimostrazione universale dell'assenza di qualsiasi esercizio; non è stata trovata una batteria importabile e non sono stati scaricati supplementi esterni.

## Staging Vacanza

`data/staging/vacanza/source.json` conserva i gruppi, le soluzioni e gli elementi non vuoti nell'ordine della fonte (testo normalizzato, tag del blocco, posizione nel body, riferimenti media e numeri dei rimandi). Non è un renderer HTML né una ricostruzione delle sottodomande. Le immagini sono i byte originali con nomi SHA-256, fuori da `public/`; anche le immagini delle soluzioni restano private. La tipografia inline non è ancora recuperata. Le immagini non sono ancora associate semanticamente alle singole sottodomande; in diversi gruppi seguono il rimando alla soluzione. Nessuna equivalenza fra 166 gruppi e numero di domande competitive. La risposta 5 non viene assegnata arbitrariamente.

Per rendere giocabile il volume occorre un modello di esercizi: consegne e immagini ordinate, soluzione separata, risposta libera o autovalutazione, eventuali sottodomande. In una prima fase si propone una modalità allenamento non competitiva, senza forzare l'autocorrezione o generare distrattori. Decisione da approvare prima di cambiare schema e ranking. Il supporto immagini va condiviso con Cinema. Non esporre `data/` sul web; la document root deve essere `public/`. Verificare diritti di pubblicazione prima del rilascio pubblico.

## Verifiche e riproduzione

Dalla radice del progetto, con i tre EPUB originali in una stessa directory (l'estrattore richiede lxml):

```powershell
python tools/test-stage-books-r09c4e2.py --sources "E:\fonti-epub"
python tools/test-all.py --full
```

Il primo comando esegue il replay in una directory temporanea e confronta i registri e tutti i media byte per byte. L'estrattore autonomo `python tools/stage-books-r09c4e2.py "E:\fonti-epub" artifacts/stage-r09c4e2` produce la struttura di staging e non modifica il database. Il runner cumulativo ordinario verifica gli artefatti già inclusi senza richiedere gli EPUB originali.

Evidenze: `evidence/r09c4e2/` (hash fonti, confronto RIPAM per record, riepilogo, replay, decodifica media e regressioni). Nessuna nuova migrazione. I gruppi Symfony/DBAL/Twig non sono stati eseguiti nel container. Il collaudo di R09C4E1 non è ancora confermato dall'utente.


**Decisione R09C4H:** gli esercizi aperti, gli adattamenti a scelta chiusa degli stessi e il cruciverba sono sospesi per decisione utente. Conservare integralmente lo staging privato; non applicare il caricatore Cinema e non sviluppare il motore a risposta libera fino a nuova decisione esplicita.
