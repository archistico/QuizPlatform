# R03B — proposta grafica
Nome provvisorio Parole. Palette carta avorio, verde bosco, terracotta; titoli Georgia, testo di sistema; nessuna dipendenza esterna. Layout responsive, navigazione tramite hash nel prototipo. Pagine: home, libri, argomenti filtrabili, quiz, risultati, classifica, profilo, simulazione nickname. Catalogo basato sul topics.json della baseline; le dieci domande demo sono originali e comuni a tutti gli argomenti, non rappresentano l'importazione del volume. La grafica della copertina è un segnaposto tipografico, non la copertina editoriale. Nessuna autenticazione, salvataggio permanente o classifica reale. Una sessione sospesa resta in memoria fino al reload; il backend dovrà garantirne la persistenza. Prototipo da approvare prima di trasporre in Twig.
## Requisiti runtime
- Catalogo multi-libro, gerarchia e numerazione originali; pubblicazione solo dopo revisione e verifica diritti.
- Sessione di circa 10 domande omogenee, coda residua, una sessione competitiva aperta per utente; ripasso distinto. Risposte irrevocabili lato server, omissioni esplicite dopo esposizione, nessuna penalità per quesiti non mostrati. Scadenza da definire.
- Google OIDC, identificatore sub, nickname pubblico univoco moderabile; cancellazione account; nessun dato Google esposto in classifica.
- Qualificazione candidata: 20 prime risposte distinte e due argomenti per macroarea; soglie configurabili e adattabili alla capacità del catalogo. Livelli di copertura indipendenti. Classifiche tematiche, per libro; aggregazione multi-libro da definire.
- Ranking versionato, dati elementari immutabili salvo correzioni amministrative tracciate. Il modello IRT resta in shadow fino a calibrazione empirica. Non pubblicare punteggi non comparabili.
- Accessibilità: tastiera, focus, etichette, stato di risposta testuale, layout senza scroll orizzontale. Ulteriore audit WCAG prima del deploy.

## Collaudo R03B
34 verifiche Playwright/Chromium superate su viewport 1440×900 e 390×844, usando iniezione dei file statici nel browser (navigazione file:// e localhost bloccata dalla policy del container). Non è un test di distribuzione HTTP. Screenshot in evidence. Test richiede Python Playwright e Chromium; percorso executable configurato per Linux. Il prototipo non richiede Python.
