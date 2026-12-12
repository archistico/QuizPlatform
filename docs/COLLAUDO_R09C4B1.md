# R09C4B1 — Correzioni dei runner dopo collaudo Windows

## Evidenza locale riferita dall'utente, 12/12/2026
- Full: 40 passati, 1 fallito (Twig lint), 1 opzionale saltato (EPUB); PHP lint 75/75.
- DBAL: qualificazione 15/15, ritiro 19/19, tipografia 13/13, recupero 16/16, e suite precedenti tutte passate.
- Browser isolato: migrazioni, PRAGMA, attivazione v2 e Twig lint passati; rendering tipografico di domanda, soluzione e spiegazione, intero quiz, classifiche, cambio sessione, ripasso e abbandono passati fino all'editor dinamico. Due 404 di risorse; timeout alla ricerca del pulsante di spostamento della quindicesima alternativa. Non sono disponibili report ZIP e screenshot locali.

## Diagnosi e intervento
1. Il router audit precedente consentiva solo `/assets/style.css`; il JS dell'editor veniva inoltrato a Symfony come route. Correzione: statici esistenti sotto public/assets, percorso canonico e whitelist estensioni non eseguibili; tutti gli altri URL inoltrati al front controller. Preflight HTTP controlla status, MIME e byte effettivi di CSS e JS; messaggi delle risorse fallite includono URL. Verifica esplicita dei controlli dinamici nell'editor.
2. Twig lint locale non conosceva le funzioni inline_* ma la copia fresca e il runtime browser sì. La cache Symfony compilata obsoleta è la causa probabile, non confermata da ispezione della cache utente. Il runner full crea ora una copia temporanea fresca anche per tutti i test DBAL e console, condividendo la procedura di copia con l'audit browser; non copia var, .env.local o .env.local.php, e non modifica la cache originale. I file DB, sidecar, configurazione e lock vengono controllati prima e dopo.

## Verifiche svolte
28/28 autotest harness (inclusi copia, cache obsoleta sintetica, dispatch CSS/JS e rifiuto percorsi non statici); 31/31 gruppi indipendenti con EPUB, 75/75 lint PHP. Tre controlli HTTP reali sul server PHP temporaneo con front controller sintetico: CSS e JS status 200, MIME corretto, byte identici; route dinamica inoltrata. Non è un test Symfony. Composer, vendor e pdo_sqlite non disponibili qui; 13 gruppi integrazione/console non eseguiti in questo ambiente. Nessuna modifica a sorgenti PHP, Twig, CSS, JS, schema o database.

## Gate locale
```
python tools/test-all.py --full
python tools/audit-browser-ux06.py --adaptive
```
Non serve migrazione aggiuntiva rispetto a R09C4A. Conservare vendor e DB locale più recente. Se il sito di sviluppo reale ha ancora cache obsoleta, a server fermo eseguire `php bin/console cache:clear --env=dev` (solo se ambiente dev) e, per il test originale, `php bin/console cache:clear --env=test`. Il nuovo runner non necessita della cancellazione della cache locale. Inviare report ZIP in caso di anomalie. Non eseguire ancora il recupero tipografico sul DB reale: R09C4C resta il prossimo incremento dopo il gate.
