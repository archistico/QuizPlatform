# Indice della documentazione — R09C6C1

Il README e i documenti correnti sono il punto di ingresso. I dossier specialistici mantengono le informazioni tecniche e la storia delle decisioni; i loro gate e numeri sono quelli delle release indicate. Non eseguire istruzioni storiche senza confronto con `OPERAZIONI.md`. I nomi e percorsi storici sono conservati per non rompere riferimenti, test e build.

## Correnti (precedenza per lo stato e le istruzioni)

- [ROADMAP](ROADMAP.md)
- [STATO_PROGETTO](STATO_PROGETTO.md)
- [ARCHITETTURA](ARCHITETTURA.md)
- [OPERAZIONI](OPERAZIONI.md)
- [INDICE_DOCUMENTAZIONE](INDICE_DOCUMENTAZIONE.md)
- [REVISIONE_CODICE_R09C6B1](REVISIONE_CODICE_R09C6B1.md)

## Contratti e specifiche di dominio (leggere insieme ai documenti correnti)

- [SPECIFICHE](SPECIFICHE.md)
- [DATABASE](DATABASE.md)
- [DESIGN](DESIGN.md)
- [CATALOGO](CATALOGO.md)
- [IDENTITA](IDENTITA.md)
- [SESSIONI](SESSIONI.md)
- [INTERFACCIA_QUIZ](INTERFACCIA_QUIZ.md)
- [SCORING](SCORING.md)
- [RANKING_ENGINE](RANKING_ENGINE.md)
- [CLASSIFICHE](CLASSIFICHE.md)
- [PROGRESSI](PROGRESSI.md)
- [REDAZIONE](REDAZIONE.md)
- [SICUREZZA_PRIVACY](SICUREZZA_PRIVACY.md)
- [IMPORTAZIONE](IMPORTAZIONE.md)

## Catalogo, contenuti e redazione — dossier di release

- [IMPORTAZIONE_R09C4D](IMPORTAZIONE_R09C4D.md)
- [AUDIT_CATALOGO_R09C4E](AUDIT_CATALOGO_R09C4E.md)
- [AUDIT_CINEMA_R09C4E1](AUDIT_CINEMA_R09C4E1.md)
- [ACQUISIZIONE_R09C4E2](ACQUISIZIONE_R09C4E2.md)
- [RITIRI_R09C3C](RITIRI_R09C3C.md)
- [TIPOGRAFIA_R09C4](TIPOGRAFIA_R09C4.md)
- [TIPOGRAFIA_MULTILIBRO_R09C4F1](TIPOGRAFIA_MULTILIBRO_R09C4F1.md)
- [TIPOGRAFIA_MULTILIBRO_R09C4F2](TIPOGRAFIA_MULTILIBRO_R09C4F2.md)
- [IMMAGINI_R09C4G1](IMMAGINI_R09C4G1.md)
- [CINEMA_ILLUSTRATO_R09C4G2](CINEMA_ILLUSTRATO_R09C4G2.md)
- [PUBBLICAZIONE_TIPOGRAFIA_R09C4H](PUBBLICAZIONE_TIPOGRAFIA_R09C4H.md)
- [VACANZA_ADATTAMENTI](VACANZA_ADATTAMENTI.md)

## Ranking, sicurezza e diagnosi — dossier di release

- [QUALIFICAZIONE_R09C3A](QUALIFICAZIONE_R09C3A.md)
- [QUALIFICAZIONE_R09C3A2](QUALIFICAZIONE_R09C3A2.md)
- [AUDIT_R09C1](AUDIT_R09C1.md)
- [AUDIT_R09C5A](AUDIT_R09C5A.md)
- [CONCORRENZA_R09C5B](CONCORRENZA_R09C5B.md)
- [PRODUZIONE_R09C5C](PRODUZIONE_R09C5C.md)
- [EQUITA_R09C5D1](EQUITA_R09C5D1.md)
- [EQUITA_R09C5D2](EQUITA_R09C5D2.md)
- [COLLAUDO_R09C5D2A](COLLAUDO_R09C5D2A.md)

## Interfaccia e collaudi — dossier di release

- [UX01_UX02](UX01_UX02.md)
- [UX03_CLASSIFICHE](UX03_CLASSIFICHE.md)
- [UX04_DETTAGLIO_CLASSIFICHE](UX04_DETTAGLIO_CLASSIFICHE.md)
- [UX05_GUI](UX05_GUI.md)
- [UX06_BROWSER](UX06_BROWSER.md)
- [COLLAUDO_R09C4B1](COLLAUDO_R09C4B1.md)

## Storico e materiali non pubblici

- [README precedente](history/README_R09C5D2B.md) e [roadmap precedente](history/ROADMAP_R09C5D2B.md): snapshot integrali, non istruzioni correnti.
- `evidence/` (solo nell’archivio storico separato): report originali, fixture, registri e risultati di audit. I dossier storici fanno riferimento a questi percorsi. Registro runtime trasferito in `../config/editorial-review-r05.json`.
- `data/imports/` e `data/staging/` (solo nell’archivio storico separato): estrazioni editoriali e immagini private, non asset pubblici. Vedi README per il replay senza sporcare il progetto.
- `../prototype/`: prototipo grafico storico.
- `../tools/`: test cumulativi, import, replay, build e diagnostica; non distribuire in produzione.
