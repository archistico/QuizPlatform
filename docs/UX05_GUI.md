# UX05 — Consolidamento del sistema grafico

Baseline: UX04. Database, configurazione locale, lock Composer, sorgenti PHP, SQL, migrazioni e configurazioni Symfony invariati. Nessun cambiamento alle regole competitive o ai contratti HTTP. Non è richiesto ricreare il database.

## Principi

Mantenere la carta avorio, il verde e l'accento terracotta di Parole., con titoli Georgia e testo system-ui. Usare un unico foglio CSS applicativo, organizzato per fondamenti, componenti riutilizzabili, layout specifici e media query; non aggiungere correzioni generiche in coda a ogni incremento. Il prototipo storico R03B resta distinto dal sito effettivo.

- `.form-stack` dispone i controlli in verticale, con gap 18 px; `.form-field` raggruppa etichetta, campo e spiegazione. `.form-narrow` limita la larghezza dei form semplici; `.choice-label` mantiene radio e checkbox di dimensione naturale con testo a capo.
- `.actions`, `.quiz-actions`, `.rank-card-actions`, `.rank-filter-actions` usano regole comuni, con spazio e wrapping; `.button`, `.outline`, `.destructive` distinguono gerarchia e operazioni irreversibili. Altezza minima 44 px dei pulsanti e dei link-pulsante; contrasto e focus visibile da verificare ulteriormente con audit completo.
- `.panel`, `.grid`, `.stack`, `.section-space` uniformano contenitori e separazione delle sezioni. Titoli e testi molto lunghi possono andare a capo. La homepage non descrive più i progressi come funzionalità futura.
- Navigazione corrente indicata da `aria-current`, link di salto al contenuto, collegamenti testuali sottolineati, messaggi di errore con stile coerente. Non è introdotto JavaScript né markup editoriale non sanificato.
- Quiz: alternative su più righe, selezione visibile anche da tastiera, risposta corretta/errata con testo oltre al colore, griglia risultati 2×2. Le 15 alternative presenti nei contenuti reali sono visualizzabili; il limite del salvataggio editoriale non è modificato (R09C3B).
- Classifiche: metriche e navigazione responsive, punteggi non troncati; tutte le colonne della graduatoria ordinaria rimangono visibili alle larghezze testate, mentre il registro editoriale più largo scorre in un contenitore focalizzabile. Nessun cambiamento alle query o all'ordinamento.
- Redazione: gruppi per alternativa, separazione delle operazioni di salvataggio e approvazione/ritiro, spaziatura delle schede, registro contenuto. Nessuna nuova funzionalità editoriale.

## Collaudo

`python tools/test-ui-ux05.py`: 59 controlli statici (27 template × due verifiche + cinque controlli mirati). I contratti dei form sono estratti dalla baseline UX04 in `tools/fixtures/ux05-form-contracts.json`: metodo, action, campi, valori, token e attributi principali. È un controllo lessicale, non una validazione del parser Twig.

`python tools/test-ui-ux05.py --browser`: include ulteriori 60 verifiche Chromium sulle fixture sintetiche a 320, 375, 480, 768, 1024, 1440 px. Richiede Playwright Python e Chromium (oppure `CHROMIUM_PATH`; in assenza del binario di sistema si usa il Chromium installato da Playwright). Per acquisire immagini: `--screenshots evidence/ux05-fixtures`. L'HTML della fixture è indipendente dai dati del DB e utilizza il CSS effettivo (iniettato nel documento per aggirare il blocco dei file URL nell'ambiente di test). Non esegue Symfony, non prova le azioni HTTP, non dimostra conformità WCAG completa. Le immagini sono evidenze di componenti, non screenshot del sito reale.

Runner cumulativo con EPUB originale: 19 gruppi passati, 0 falliti, 9 saltati (7 suite di integrazione, Symfony about e lint Twig). PHP lint 56/56. Verifica visiva delle fixture mobile: eseguita. Il gate UX06 dovrà usare l'installazione locale vera e provare login, nickname, avvio/ripresa/cambio quiz, correzioni, risultati, filtri, graduatorie, profilo, redazione, mobile e tastiera. Eseguire anche `python tools/test-all.py --full` dopo l'installazione delle dipendenze. Non usare dati/credenziali di sviluppo per una pubblicazione.

## Consolidamento R09C6C1

Verificati tutti i 27 template; 19 titoli aggiunti per completare 23 pagine. Dieci nomi accessibili contestuali aggiunti senza variare etichette visibili o contratti form. Quattro intestazioni del registro redazionale con scope. Nessuna nuova partial o modifica JavaScript. Le due regole `.progress` e `.progress span` appartenevano alla rappresentazione non nativa non utilizzata nel frontend operativo; il prototipo resta indipendente. Rimossa la variante `.option[aria-pressed=true]`, non utilizzata dal quiz a radio native. I restanti stili sono preservati. Sei screenshot completi della fixture UX05 con CSS vecchio/nuovo, a 320/375/480/768/1024/1440 px, confrontati byte per byte nello stesso Chromium: 6/6 identici. Screenshot non distribuiti. Le tre suite Chromium eseguite: UX05 119/119, editor 26/26, media 18/18 (comprendono controlli statici). Nuovo contratto statico 41/41. Non è un confronto visuale di tutte le pagine Twig effettive e non sostituisce UX06 sul server Symfony.
