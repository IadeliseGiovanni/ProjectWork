# Project Work - Gestionale Dipendenti

Project Work didattico per seguire il percorso dei dati: gestione dei dipendenti con Python e PostgreSQL, pipeline ETL, analisi con pandas, visualizzazioni e primi modelli di Machine Learning. Il progetto include anche un assistente che traduce domande in italiano in query PostgreSQL di sola lettura.

## Obiettivi

- Gestire dipendenti e dipartimenti da un'applicazione Python a menu.
- Conservare i dati relazionali in PostgreSQL e sincronizzare una copia CSV.
- Pulire e caricare nuovi record con una pipeline ETL pandas/SQLAlchemy.
- Eseguire query analitiche e creare grafici a partire dalle VIEW SQL.
- Addestrare e confrontare modelli di classificazione didattici.
- Comprendere come si integrano un servizio AI e un database senza inviare all'AI le righe dei dipendenti.

## Tecnologie

Python, PostgreSQL, psycopg2, pandas, NumPy, SQLAlchemy, Jupyter, matplotlib, seaborn, scikit-learn, API OpenAI/Groq compatibili con OpenAI e sqlglot.

## Architettura

```text
Gestionale Python ─────┐
Pipeline ETL pandas ───┼── PostgreSQL (dipendente, dipartimento, VIEW)
Notebook pandas/ML ────┘             │
                                     └── grafici in output/
Assistente SQL: domanda + schema → OpenAI o Groq → SQL validato
                                                → conferma → PostgreSQL read-only
```

Il database PostgreSQL è la fonte dati principale. `data\dipendenti.csv` è una copia sincronizzata dal gestionale. L'assistente invia al modello solo la domanda e i nomi/tipi delle colonne; i risultati delle query restano nel programma e vengono mostrati localmente.

## Struttura del progetto

```text
ProjectWork/
├── data/                       # CSV del gestionale e input ETL
├── notebooks/
│   ├── analisi_dipendenti.ipynb
│   ├── data_visualization.ipynb
│   └── modello_ml_dipendenti.ipynb
├── output/                     # Grafici prodotti dal notebook
├── sql/
│   ├── create_tables.sql
│   ├── view.sql
│   └── readonly_user.sql
├── src/
│   ├── assistente_sql.py
│   ├── configurazione.py
│   ├── etl.py
│   ├── gestionale.py
│   └── main.py
├── tests/
├── .env.example
├── requirements.txt
└── settings.csv
```

## Installazione su Windows

Prerequisiti: Python 3.10 o superiore, PostgreSQL e un database chiamato `academy`.

Da PowerShell, nella cartella del progetto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Inizializza tabelle e dati didattici:

```powershell
psql -h localhost -U postgres -d academy -f sql\create_tables.sql
```

Le VIEW analitiche si creano separatamente:

```powershell
psql -h localhost -U postgres -d academy -f sql\view.sql
```

Gli script non eseguono `DROP` o altre operazioni distruttive. Il seed iniziale contiene pochi dipendenti a scopo didattico: non è sufficiente per trarre conclusioni statistiche affidabili.

## Configurazione PostgreSQL

`settings.csv` contiene host/porta, database, utente e percorsi ETL. La password non va inserita nel CSV: il campo `DB_PASSWORD` deve rimanere `${DB_PASSWORD}`. Prima di avviare il gestionale, l'ETL o i notebook che usano `get_connessione()`, impostare la variabile nel terminale:

```powershell
$env:DB_PASSWORD = "la_tua_password"
```

La variabile vale solo per la sessione PowerShell corrente. Non salvarla nel codice o in un file versionato.

## Gestionale

Avvia il menu testuale con:

```powershell
python src\main.py
```

Il gestionale legge e aggiorna le tabelle `dipendente` e `dipartimento`. All'avvio sincronizza il CSV: se la tabella dipendente è vuota importa i record CSV, altrimenti aggiorna la copia CSV dal database. Il menu include aggiunta, ricerca, modifica, riepiloghi e avvio della pipeline ETL.

## Pipeline ETL

Esegui la pipeline con:

```powershell
python src\etl.py
```

`src\etl.py` legge il CSV indicato da `settings.csv`, normalizza date, stipendi, email e reparti, scarta i record non validi e salva i motivi in `data\dipendenti_scartati.csv`. I controlli comprendono campi obbligatori, email duplicate, date future, stipendi negativi e associazione ai reparti presenti nel database. Un secondo controllo verifica che nel DataFrame pulito non restino errori e stampa il riepilogo degli scarti. Le email già presenti nel database non vengono ricaricate.

## Analisi esplorativa e visualizzazioni

- `notebooks\analisi_dipendenti.ipynb` analizza i fogli `Dipendente` e `Reparto` del workbook `dataset_dipendenti_dipartimenti.xlsx`, mostrando qualità, pulizia e imputazione.
- `notebooks\data_visualization.ipynb` legge le VIEW PostgreSQL usando la stessa configurazione `settings.csv`/`DB_PASSWORD` del gestionale. Crea grafici per stipendi medi, distribuzione per reparto e assunzioni per anno; i PNG sono salvati in `output\`.

Per aprire un notebook:

```powershell
jupyter notebook notebooks\analisi_dipendenti.ipynb
```

Seleziona il kernel `.venv` del progetto e imposta `DB_PASSWORD` nella sessione da cui avvii Jupyter.

## Machine Learning e valutazione

Apri `notebooks\modello_ml_dipendenti.ipynb` con il kernel `.venv`. Il notebook legge da PostgreSQL tramite pandas, calcola l'anzianità, divide i dati in training e test, calcola la mediana dello stipendio sul solo training set e usa reparto/anzianità come feature. Lo stipendio non viene passato al modello come feature.

Il notebook introduce Regressione Logistica, `fit()`, `predict()`, `score()`, accuracy, confusion matrix, precision, recall e F1-score. Confronta Logistic Regression, Decision Tree e Random Forest sullo stesso split, e genera un report testuale. Include una panoramica didattica di IaaS/PaaS/SaaS e AWS, Azure e GCP; non richiede un deployment cloud.

Con pochi dati o classi mancanti nel test il notebook interrompe la valutazione con un messaggio, invece di inventare metriche. I punteggi non sono una valutazione per decisioni HR reali.

## Assistente AI per query SQL

1. Crea un utente PostgreSQL con soli permessi di lettura. Dopo aver creato le VIEW, esegui come amministratore:

   ```powershell
   psql -h localhost -U postgres -d academy -f sql\readonly_user.sql
   ```

   Imposta la password in modo interattivo con `\password dipendenti_readonly` dentro `psql`; non scriverla nel file SQL.

2. Crea la configurazione locale:

   ```powershell
   Copy-Item .env.example .env
   ```

   Nel file `.env` scegli il provider con `AI_PROVIDER`:

   - OpenAI: `AI_PROVIDER=openai`, `OPENAI_API_KEY` e, facoltativamente, `OPENAI_MODEL` (predefinito `gpt-4o-mini`).
   - Groq: `AI_PROVIDER=groq`, `GROQ_API_KEY`, `GROQ_MODEL` (predefinito `openai/gpt-oss-20b`) e `GROQ_BASE_URL` (predefinito `https://api.groq.com/openai/v1`).

   L'impostazione predefinita resta OpenAI, così le configurazioni esistenti con `OPENAI_API_KEY` continuano a funzionare. Inserisci anche la password del ruolo read-only in `DB_READONLY_PASSWORD`. `.env` è escluso da Git: non committare mai credenziali reali. L'eventuale piano gratuito Groq può avere limiti di utilizzo definiti dal provider.

3. Avvia il programma:

   ```powershell
   python src\assistente_sql.py
   ```

L'assistente legge le colonne reali da `information_schema` e invia al provider selezionato (OpenAI o Groq) la domanda e i soli metadati dello schema; non invia righe dei dipendenti né risultati delle query. Mostra la query generata, ne verifica la sintassi e limita relazioni e funzioni ammesse. Dopo la conferma esplicita, la query viene eseguita con una transazione read-only e il ruolo PostgreSQL dedicato. Sono ammesse solo singole `SELECT`; scritture, query multiple, CTE, tabelle non autorizzate e funzioni non ammesse vengono rifiutate. Evita comunque di includere dati personali nella domanda.

Esempi:

- Quanti dipendenti ci sono per reparto?
- Qual è lo stipendio medio per dipartimento?
- Quali sono i cinque stipendi più alti?
- Quanti dipendenti sono stati assunti per anno?
- Qual è il reparto con lo stipendio medio più alto?

## Test

Esegui i test unitari senza collegarti al database:

```powershell
python -m unittest discover -s tests
```

I test verificano i controlli ETL, la selezione del provider e i rifiuti delle query non consentite; non chiamano le API. Per provare l'intero flusso servono PostgreSQL configurato, il ruolo read-only e una chiave valida per il provider scelto.

## Limiti e sviluppi futuri

- Il seed è piccolo: modelli e metriche sono esercizi, non strumenti decisionali.
- La mediana dello stipendio è una soglia didattica, non un criterio HR.
- L'assistente dipende dalla disponibilità e dai limiti del provider AI scelto; modello, quote e possibili costi dipendono dalla configurazione dell'account.
- Un trasferimento cloud richiederebbe endpoint, segreti gestiti, rete, permessi, backup e controllo dei costi; il codice non effettua alcun deployment.
- Sviluppi possibili: più test automatici, dataset più ampio e autorizzato, validazione temporale dei modelli, migrazioni DB e gestione centralizzata dei segreti.

## Demo finale

La scaletta della presentazione da 10 minuti e le domande tecniche sono in [`DEMO.md`](./DEMO.md).
