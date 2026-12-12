# R09C4D — Acquisizione otto EPUB

R09C4B1: collaudo cumulativo e browser locale dichiarati superati dall'utente. Questa release anticipa l'importazione dei nuovi libri rispetto alla pubblicazione tipografica R09C4C, ancora aperta.

## Inventario

| Fonte | Già presente | Nuove domande | Pubblicabili in sviluppo | Da rivedere |
|---|---:|---:|---:|---:|
| 501-quiz.epub | 501 | 0 | — | audit R09C4B |
| 501-libri.epub | 501 | 0 | — | verifica completa da fare |
| Cinema.epub | 1629 | 0 | — | verifica esercizi ricostruiti/immagini |
| Carabinieri.epub | 4272 | 0 | — | verifica completa da fare |
| MIC.epub | 999 | 0 | — | verifica completa da fare |
| ConcorsoDifesaepub.epub | 0 | 800 | 782 | 18 |
| Docente.epub | 0 | 300 | 300 | 0 |
| Funzionari.epub | 0 | 3462 | 3462 | 0 |

Il nono libro è il precedente volume dimostrativo da dieci domande. I cinque volumi già presenti non vengono modificati. 501-quiz ha SHA-256 identico alla fonte R05. Verifica testuale preliminare (non verifica delle soluzioni): 501-libri 501/501, Carabinieri 4272/4272, MIC 999/999, Cinema 1514/1629 confrontando il testo dopo l'eventuale intestazione iniziale. I restanti 115 del Cinema non sono dimostrati mancanti: richiedono un adattatore specifico. L'EPUB Cinema contiene 69 riferimenti a immagini nell'ordine di lettura; non sono stati importati. Nessun recupero tipografico automatico dei cinque libri esistenti in questa release.

## Estrattori e scelte

* Difesa: 20 batterie da 40, quattro profili, chiavi esplicite nelle sezioni successive. I numeri interni sono globali per libro; la posizione originale è in `source_location`. 18 quesiti hanno alternative duplicate: conservati con chiave originale in `source_solution_position` nel JSON e nessuna soluzione attiva. Il titolo OPF indica Difesa/1100 assistenti, la pagina titolo interna 3397 assistenti diplomati RIPAM: mantenuto il titolo OPF, da verificare prima della pubblicazione pubblica.
* Docente: tre gruppi di 100 quesiti, chiavi e 300 commenti abbinati per numero nel gruppo; preservati 289 campi tipografici con stili inline riconosciuti. Non sono stati estratti i casi aperti e la teoria, che non sono quiz a risposta unica. Formattazione dei commenti da approfondire.
* Funzionari: 331 logica matematica (chiave alfabetica), 332 logica verbale, 252 logica attitudinale, 1647 diritto amministrativo, 900 diritto costituzionale. Per le ultime quattro sezioni corrispondenza esatta del quesito e del testo della soluzione. La formattazione di Difesa e Funzionari rimane da verificare.
* La corrispondenza strutturale non equivale alla verifica della correttezza fattuale, specialmente per norme datate. Nessuna correzione per inferenza. Prima della distribuzione pubblica, verificare diritti e autorizzazioni per ogni fonte.

## Installazione locale

Conservare il proprio `var/app.db` più recente, non sostituirlo con quello contenuto nello ZIP. Fermare il server; applicare le migrazioni già previste dalla baseline, se non ancora applicate.

```powershell
php bin/console doctrine:migrations:migrate --no-interaction
python tools/load-books-r09c4d.py
python tools/load-books-r09c4d.py --apply --publish-development
```

Il secondo comando è solo anteprima; il terzo crea automaticamente un backup SQLite coerente e importa in una singola transazione. `--apply` senza `--publish-development` crea esclusivamente bozze. Il flag di pubblicazione è riservato al database di sviluppo locale: pubblica i quesiti strutturalmente validi, non quelli da rivedere. Non costituisce approvazione per il web pubblico. Il tool è un'operazione amministrativa offline Python/SQLite, non una nuova route o un bypass accessibile dal sito. Verifica gli SHA-256 dei JSON, il markup con il parser PHP effettivo, i vincoli SQLite e rifiuta l'intero lotto in caso di slug già esistente. Audit con attore NULL (operazione amministrativa offline). Non modifica i vecchi libri né gli snapshot; i nuovi non hanno evidenze. Per qualificazioni raggiungibili nei libri a singolo argomento per macroarea, usare la policy v2 già disponibile:

```powershell
php bin/console app:ranking:activate local-cold-v2
```

I file JSON sono già inclusi. Per riprodurre l'estrazione con gli EPUB originali, usare `python tools/import-books-r09c4d.py <cartella-epub> <cartella-output>` (lxml richiesto); confrontare gli SHA-256 con `data/imports/inventory.json`. Non includere gli EPUB originali nel pacchetto. Il caricatore richiede Python stdlib e PHP CLI per la validazione tipografica, non Composer.

## Collaudo

`python tools/test-load-books-r09c4d.py` verifica il caricamento realmente eseguito su SQLite, la pubblicazione selettiva, il catalogo pubblico, il rollback e la conservazione dei record precedenti. Il DB incluso nel pacchetto è invariato. Eseguire anche `python tools/test-all.py --full` e `python tools/audit-browser-ux06.py --adaptive` localmente. Non è stato eseguito il rendering Symfony dei nuovi libri nel container. R09C4C (pubblicazione cumulativa revisioni tipografiche) e gli audit degli altri cinque volumi restano aperti.
