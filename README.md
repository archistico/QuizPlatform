# QuizPlatform — R09C6B1B (sviluppo)

Piattaforma Symfony per quiz a scelta singola, catalogo per libro e argomento, allenamento, competizione, progressi personali e redazione. Il perimetro è congelato durante il consolidamento. Le immagini sono supportate a livello applicativo; le integrazioni di esercizi aperti (anche Vacanza) sono sospese. Non è una beta pubblicabile.

## 1. Prerequisiti e installazione

Requisiti: PHP ^8.4 (collaudo Windows su 8.5.1), Composer 2, PDO SQLite, OpenSSL, estensioni richieste dal lock, Python 3 per gli strumenti di verifica. Symfony 7.4 LTS, Doctrine DBAL 3.x, Twig. Aprire PowerShell nella cartella `QuizPlatform` (quella che contiene `composer.json` e `bin/console`).

```powershell
php -v
php --ini
php -m
composer install
composer check-platform-reqs
```

Verificare che siano disponibili `PDO`, `pdo_sqlite` e `openssl`. Se manca un'estensione, controllare il `php.ini` effettivamente utilizzato dalla CLI con `php --ini`, abilitarla secondo la propria installazione PHP e ripetere il controllo. Conservare `composer.lock`: non eseguire `composer update` come operazione di installazione ordinaria.

## 2. Configurazione di .env e .env.local

Symfony carica i valori di base da `.env`. Per le impostazioni del proprio computer e i segreti usare `.env.local` nella radice di `QuizPlatform`, che sovrascrive i valori di base. Non pubblicare né versionare `.env.local`. Le variabili impostate direttamente nell'ambiente del processo possono prevalere sui file dotenv. Se si usa lo ZIP di sviluppo già configurato, conservare il proprio `.env.local` funzionante; non sostituirlo con questo esempio.

Per una nuova configurazione, creare `.env.local` con questi valori (i segnaposto non sono credenziali valide):

```dotenv
APP_ENV=dev
APP_DEBUG=1
APP_SECRET=INSERIRE_UN_SEGRETO_CASUALE
DATABASE_URL="sqlite:///%kernel.project_dir%/var/app.db"

GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_REDIRECT_URI=http://127.0.0.1:8000/auth/google/callback
EDITOR_GOOGLE_SUBJECTS=
APP_PUBLIC_ORIGIN=
```

Generare il valore di `APP_SECRET` sul proprio computer, in un terminale privato, e copiarlo nel file (non copiarlo nei log o nella documentazione):

```powershell
php -r "echo bin2hex(random_bytes(32)), PHP_EOL;"
```

| Variabile | Significato |
|---|---|
| `APP_ENV` | Ambiente Symfony, `dev` in locale, `prod` in produzione. |
| `APP_DEBUG` | Debug locale; obbligatoriamente `0` in produzione. |
| `APP_SECRET` | Segreto applicativo casuale e stabile; usato anche per il rate limiting. Non rigenerarlo ad ogni avvio. |
| `DATABASE_URL` | Percorso del database SQLite. `%kernel.project_dir%` è risolto da Symfony; il percorso predefinito è `var/app.db`. |
| `GOOGLE_CLIENT_ID` | Identificativo del client OAuth Web Google. |
| `GOOGLE_CLIENT_SECRET` | Segreto del client OAuth Web, utilizzato soltanto lato server. |
| `GOOGLE_REDIRECT_URI` | URL assoluto del callback `/auth/google/callback`, uguale a quello registrato su Google. |
| `EDITOR_GOOGLE_SUBJECTS` | Elenco opzionale dei subject Google (`sub`) autorizzati alla redazione, separati da virgole. Vuoto = nessun redattore. |
| `APP_PUBLIC_ORIGIN` | Origine HTTPS canonica richiesta in produzione; lasciarla vuota nello sviluppo locale. |

## 3. Database SQLite: scegliere il caso corretto

### A. Utilizzare il database incluso nello ZIP (procedura ordinaria)

Il file `var/app.db` è già presente e contiene i nove libri, le sette migrazioni e il ranking v2. Non ricrearlo e non reimportare i libri. Se hai un DB locale più recente, usa quello invece di sovrascriverlo. Conserva anche `.env.local`.

Per controllare lo stato senza applicare migrazioni:

```powershell
php bin/console doctrine:migrations:status
```

### B. Creare un database completamente nuovo

Le migrazioni costruiscono lo schema vuoto: non importano automaticamente i libri, non creano account e non ripristinano partite o classifiche. Per provare l'installazione da zero senza toccare il DB distribuito, fermare il server e impostare **temporaneamente** in `.env.local` un percorso nuovo, ad esempio:

```dotenv
DATABASE_URL="sqlite:///%kernel.project_dir%/var/app-nuovo.db"
```

Accertarsi che il file scelto non esista già. Dalla radice del progetto:

```powershell
New-Item -ItemType Directory -Force var | Out-Null
php bin/console doctrine:database:create
php bin/console doctrine:migrations:status
php bin/console doctrine:migrations:migrate --no-interaction
php bin/console doctrine:migrations:status
php bin/console app:ranking:activate local-cold-v2
```

SQLite non richiede un server database separato. `doctrine:database:create` crea il file; `doctrine:migrations:migrate` applica le migrazioni versionate in `migrations/` e registra quelle eseguite. Al termine devono risultare sette migrazioni eseguite e nessuna nuova migrazione pendente per questa release. La migrazione di configurazione ranking inizializza v1: l'ultimo comando seleziona esplicitamente v2 (anche con un catalogo vuoto). Dopo eventuali importazioni si può riattivare v2 per ricostruire gli snapshot dei libri pubblicati, se necessario.

Non usare `doctrine:schema:update --force` o `doctrine:migrations:diff` per ricostruire il progetto: lo schema SQL versionato è canonico, mentre il mapping ORM è intenzionalmente parziale.

Per tornare ai nove libri già disponibili, ripristinare il valore originale di `DATABASE_URL` in `.env.local` e riavviare il server. Non cancellare `var/app.db` né il nuovo DB se contiene dati da conservare.

### C. Aggiornare un database di una release precedente

Fermare server e worker. Fare un backup SQLite coerente e verificato (non copiare a caldo soltanto il file principale se esistono WAL/sidecar). Verificare che `DATABASE_URL` punti alla copia che si intende aggiornare. Eseguire:

```powershell
php bin/console doctrine:migrations:status
php bin/console doctrine:migrations:migrate --no-interaction
php bin/console doctrine:migrations:status
```

Le migrazioni già registrate non vengono rieseguite. Se fallisce una migrazione, conservare il backup, esaminare l'errore e non forzare l'avanzamento delle versioni. Non utilizzare il rollback delle migrazioni come sostituto del ripristino di un backup. Attivare v2 soltanto se il DB usa ancora v1 e si intende passare alla policy corrente:

```powershell
php bin/console app:ranking:activate local-cold-v2
```

### D. Caricare il catalogo in un DB vuoto

Per riottenere **tutti e nove i libri** utilizzare il DB di sviluppo incluso o un backup coerente di quel catalogo. Non esiste ancora un comando di bootstrap che ricostruisca integralmente tutti i libri da zero. Il DB incluso contiene anche utenti e partite di sviluppo: non va usato in produzione.

I JSON normalizzati di Difesa, Docente e Funzionari sono ora nell’archivio storico separato `QuizPlatform_R09C6B1B_ARCHIVIO.zip`. Il caricatore R09C4D richiede `data/imports/`: per ripetere una vecchia importazione, lavorare in una copia separata del progetto con i materiali storici ripristinati (non nella cartella operativa). Per importare soltanto quei tre libri in un DB nuovo o precedente che non li contiene, con server fermo e dopo backup:

```powershell
python tools/load-books-r09c4d.py --db var/app-nuovo.db
python tools/load-books-r09c4d.py --db var/app-nuovo.db --apply --publish-development
```

Sostituire `var/app-nuovo.db` con il percorso effettivo (il loader Python non legge `DATABASE_URL`; senza `--db` usa `var/app.db`). Il primo comando è in sola lettura. Il secondo crea un backup e importa 4.562 domande, di cui 4.544 pubblicate **solo per lo sviluppo**, lasciando 18 bozze. Senza `--publish-development`, tutte le domande importate rimangono in bozza. Il caricatore rifiuta l'intero lotto se uno dei libri esiste già. Per altri cataloghi JSON normalizzati e verificati esiste `php bin/console app:catalog:import-draft PERCORSO_JSON`, che importa soltanto bozze; non è un importatore EPUB universale. Il caricamento dei soli contenuti approvati in un DB di produzione rimane un'attività separata, non ancora automatizzata.

## 4. Autenticazione Google OpenID Connect (OIDC)

Il progetto usa il flusso OAuth 2.0 Authorization Code lato server con OpenID Connect, PKCE S256, state e nonce. Richiede lo scope `openid` e identifica l'account tramite il claim `sub`, non tramite l'email. Non servono API di Gmail, Drive o People, né uno script Google Identity Services nel browser.

### A. Creare il client OAuth nella console Google

1. Aprire [Google Cloud Console](https://console.cloud.google.com/) e creare o selezionare un progetto dedicato allo sviluppo.
2. Aprire [Google Auth Platform](https://console.cloud.google.com/auth/overview), configurare **Branding** (nome applicazione, email di supporto e contatti) e **Audience** (tipo di utenti, eventualmente modalità Testing). Se la console richiede utenti di test, aggiungere l'account Google con cui si intende accedere. Per il solo scope `openid` possono applicarsi eccezioni alle restrizioni di testing.
3. Nella sezione **Clients**, creare un client di tipo **Web application** (non Desktop application).
4. In **Authorized redirect URIs** aggiungere esattamente:

   ```text
   http://127.0.0.1:8000/auth/google/callback
   ```

   L'HTTP è ammesso per il loopback di sviluppo. Non confondere gli URI di callback con le origini JavaScript: il flusso attuale è server-side e non richiede origini JavaScript autorizzate per funzionare.
5. Salvare e copiare il Client ID e il Client Secret in `.env.local`. Conservare il segreto privatamente; non inserire eventuali JSON di credenziali in `public/`.

### B. Impostare le credenziali in .env.local

Completare i valori configurati nella sezione 2, lasciando invariato il resto del file:

```dotenv
GOOGLE_CLIENT_ID=INSERIRE_CLIENT_ID.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=INSERIRE_CLIENT_SECRET
GOOGLE_REDIRECT_URI=http://127.0.0.1:8000/auth/google/callback
```

Se si sceglie `localhost` al posto di `127.0.0.1`, oppure una porta diversa, occorre aggiornare sia l'URI autorizzato in Google sia `GOOGLE_REDIRECT_URI`, e aprire il sito con quella stessa origine. Evitare di alternare host durante il flusso di accesso: la sessione che conserva state e nonce deve rimanere la stessa.

### C. Abilitare opzionalmente la redazione

Accedere prima con Google e scegliere il nickname al primo login. Per un account già registrato, individuare il suo `sub` nel DB locale con un client SQLite privato, tramite la seguente query in sola lettura:

```sql
SELECT u.nickname, e.subject
FROM app_user AS u
JOIN external_identity AS e ON e.user_id = u.id
WHERE e.provider = 'google';
```

Inserire in `.env.local` soltanto i subject degli account effettivamente autorizzati, ad esempio `EDITOR_GOOGLE_SUBJECTS="SUB_REDATTORE_1,SUB_REDATTORE_2"` (segnaposto da sostituire). Non usare indirizzi email o nickname in questo campo. Riavviare il server e accedere a `/redazione`. Il subject è un identificativo personale: non divulgarlo. Il valore vuoto disabilita l'accesso alla redazione anche per gli utenti autenticati.

## 5. Avvio e prova di accesso

Dalla radice del progetto:

```powershell
php -S 127.0.0.1:8000 -t public
```

Aprire http://127.0.0.1:8000/ e quindi http://127.0.0.1:8000/accesso. Selezionare l'accesso Google, completare il consenso e, al primo accesso, scegliere il nickname. Al ritorno si deve raggiungere il profilo. Il DocumentRoot è esclusivamente `public/`. Il server PHP integrato è solo per sviluppo, non per produzione.

| Problema | Controllo da effettuare |
|---|---|
| Accesso Google non configurato | I tre valori `GOOGLE_*` devono essere valorizzati. Verificare `.env.local` e le eventuali variabili di processo. |
| `redirect_uri_mismatch` | Confrontare schema, host, porta e percorso esatti del callback tra Google e `.env.local`. |
| `invalid_client` | Verificare Client ID, Client Secret e tipo Web application. |
| Accesso negato da Google | Controllare Audience, modalità di testing e autorizzazioni dell'account. |
| Sessione scaduta o cambiata | Ripartire da `/accesso` nello stesso browser e con lo stesso host; controllare cookie e orologio. |
| Errore di collegamento o certificato | Controllare connettività HTTPS verso Google, CA di PHP e OpenSSL. Non disabilitare la verifica TLS. |
| Errore database / `no such table` | Controllare `DATABASE_URL`, `pdo_sqlite` e `doctrine:migrations:status`. |
| HTTP 403 in redazione | Controllare il `sub` esatto in `EDITOR_GOOGLE_SUBJECTS`. |
| HTTP 429 | Attendere il tempo indicato da `Retry-After`, senza aggirare il rate limit. |

### Produzione (promemoria, non procedura di rilascio autorizzata)

Usare un client OAuth Google separato, segreti dedicati, DB privato nuovo e DocumentRoot `public/`. Configurare `APP_ENV=prod`, `APP_DEBUG=0`, `APP_PUBLIC_ORIGIN=https://quiz.example.org` (sostituire il dominio, senza slash finale), `GOOGLE_REDIRECT_URI=https://quiz.example.org/auth/google/callback` e registrare tale callback sul client di produzione. Il controllo attuale richiede HTTPS, host canonico e porta standard; proxy e hosting vanno verificati. Non caricare lo ZIP di sviluppo sul server. Consultare [docs/PRODUZIONE_R09C5C.md](docs/PRODUZIONE_R09C5C.md).

Riferimenti ufficiali: [configurazione Symfony 7.4](https://symfony.com/doc/7.4/configuration.html), [Doctrine e migrazioni Symfony](https://symfony.com/doc/7.4/doctrine.html), [Google OpenID Connect](https://developers.google.com/identity/openid-connect/openid-connect?hl=it), [OAuth per applicazioni web server](https://developers.google.com/identity/protocols/oauth2/web-server?hl=it).

## Database incluso

| Dato | Valore |
|---|---:|
| Libri | 9 |
| Macroaree / argomenti | 34 / 247 |
| Domande / revisioni | 12.474 / 12.474 |
| Revisioni pubblicate / bozze | 12.454 / 20 |
| Alternative | 48.735 |
| Sessioni / risposte / prime esposizioni | 11 / 82 / 82 |
| Snapshot ranking | 11 |
| Migrazioni | 7 |
| Policy attiva | `local-cold-v2` |

Il DB distribuito è lo stesso di R09C5D2B, ricevuto dall’utente dopo l’importazione dei tre libri R09C4D. Non occorre ripetere importazioni, migrazioni o attivazione del ranking. Per creare un nuovo DB o aggiornare una release precedente, seguire la sezione 3.

## Struttura pulita del progetto

`data/` ed `evidence/` non sono più distribuite nel progetto operativo. I 386 file originali sono conservati nel separato `QuizPlatform_R09C6B1B_ARCHIVIO.zip`, con manifest SHA-256. Conservare l’archivio privatamente e fuori dalla directory del sito. Non è una dipendenza del runtime. L’unico registro necessario all’editor è `config/editorial-review-r05.json`, copiato senza alterarne il contenuto.

Nel pacchetto `var/` contiene soltanto `app.db`. Symfony crea cache, sessioni e altri file temporanei durante l’uso; il rate limiter conserva lo stato in `var/security/`. Non cancellare tali file mentre il server è in esecuzione. Prima di fare backup/aggiornamenti, fermare i worker e verificare la presenza di sidecar SQLite. Non eliminare file WAL/SHM o journal arbitrariamente.

## Collaudo

```powershell
python tools/test-all.py --full
```

Per ripetere anche i nove gruppi che dipendono dagli input storici, conservare lo ZIP dell’archivio accanto alla directory del progetto ed eseguire (server fermo):

```powershell
python tools/test-all.py --full --archive ../QuizPlatform_R09C6B1B_ARCHIVIO.zip
```

Il runner verifica il manifest e ripristina gli input soltanto in una copia temporanea, senza ricreare `data/` ed `evidence/` nel progetto. Per gli strumenti storici eseguiti manualmente utilizzare una copia separata con gli input ripristinati. I percorsi storici nei dossier si riferiscono all’archivio, non alla cartella di lavoro.

Ultimo full confermato dall’utente: R09C5D2A, 65 PASS, 0 FAIL, 1 SKIP (EPUB facoltativo). R09C5D2B: cinque regressioni mirate sul nuovo database. R09C6A ha riordinato la documentazione. R09C6B1 centralizza il caricamento delle 14 risorse SQL operative senza cambiare le query. Vedi `docs/REVISIONE_CODICE_R09C6B1.md` e lo storico `evidence/r09c6b1/` nell’archivio separato. R09C6B1A estende il README con le procedure di installazione, database e Google OIDC, senza modifiche al runtime. R09C6B1B separa gli input storici e conserva il registro redazionale in `config/editorial-review-r05.json`. Il nuovo full Symfony resta da eseguire. Il gate ordinario attende 58 PASS, 0 FAIL, 10 SKIP (9 gruppi storici + EPUB facoltativo); con l’archivio attende 67 PASS, 0 FAIL, 1 SKIP, se tutti i gruppi passano.

Per l’audit browser reale isolato, installare Playwright/Chromium se necessario e usare `python tools/audit-browser-ux06.py --adaptive`. Vedi `docs/OPERAZIONI.md` per le altre procedure.

## Documentazione corrente

- `docs/ROADMAP.md`: priorità e fasi attive/sospese.
- `docs/STATO_PROGETTO.md`: registro A01–A18, decisioni e condizioni per la beta.
- `docs/ARCHITETTURA.md`: componenti e invarianti applicative.
- `docs/OPERAZIONI.md`: avvio, test, procedure editoriali e distribuzione.
- `docs/INDICE_DOCUMENTAZIONE.md`: collocazione dei dossier specialistici e delle evidenze storiche.

I dossier con identificativo di release conservano lo stato osservato a quella data; non sono istruzioni correnti. In caso di discordanza consultare i documenti correnti e il codice. Il prototipo R03B è un riferimento storico, non il sito Symfony.

**Non pubblicare questo ZIP di sviluppo.** Il pacchetto sorgente di produzione è separato e non contiene il DB di sviluppo né i segreti; l’audit delle dipendenze, il catalogo approvato, la privacy, le prestazioni e il collaudo hosting sono ancora gate aperti.
