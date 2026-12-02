# Piattaforma di gestione e analisi dei dati del personale

Soluzione integrata Python e PostgreSQL per gestire i dati del personale e renderli utilizzabili per analisi operative. Il flusso comprende gestione dei record, controlli e caricamento ETL, viste SQL, report grafici, una valutazione esplorativa di modelli di classificazione e un assistente AI per interrogare il database con linguaggio naturale.

## Valore applicativo

- Centralizza i dati di dipendenti e reparti in un database relazionale.
- Rende verificabili la pulizia dei dati, le righe scartate e i motivi dello scarto.
- Espone indicatori aggregati tramite viste SQL e grafici riutilizzabili.
- Consente di esplorare un caso d'uso di classificazione sui dati disponibili.
- Offre un'interfaccia in linguaggio naturale per generare query SQL, mantenendo validazione e privilegi read-only.

## Ambito e stato della soluzione

Il repository contiene un prototipo locale con componenti applicativi, analitici e di integrazione. L'esecuzione completa dipende dalla configurazione di PostgreSQL, delle credenziali e del provider AI scelto. Il dataset incluso è limitato e serve a verificare il flusso: non è rappresentativo di una popolazione aziendale. Il modello ML è esplorativo e non va usato per decisioni individuali in ambito HR.

Prima di un eventuale uso in produzione servirebbero, tra le altre cose, una valutazione privacy e sicurezza, dati autorizzati e rappresentativi, gestione operativa dei segreti, monitoraggio, backup, test d'integrazione e validazione del modello con i referenti di business.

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

Il database PostgreSQL è la fonte dati principale; `data\dipendenti.csv` è una copia sincronizzata dal gestionale. L'assistente invia al provider selezionato solo la domanda e i metadati dello schema necessari a formulare SQL. Le righe dei dipendenti e i risultati delle query non vengono inviati al modello. Evitare comunque di inserire dati personali nella domanda.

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

Inizializza le tabelle e i record di esempio:

```powershell
psql -h localhost -U postgres -d academy -f sql\create_tables.sql
```

Le VIEW analitiche si creano separatamente:

```powershell
psql -h localhost -U postgres -d academy -f sql\view.sql
```

Gli script non eseguono `DROP` o altre operazioni distruttive. Il seed contiene pochi record per verificare la configurazione e il flusso applicativo; non è sufficiente per trarre conclusioni statistiche affidabili.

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

## Analisi dei dati e report visuali

- `notebooks\analisi_dipendenti.ipynb` profila i fogli `Dipendente` e `Reparto` di `dataset_dipendenti_dipartimenti.xlsx`, applica regole di standardizzazione e imputazione e confronta i dati prima e dopo i controlli.
- `notebooks\data_visualization.ipynb` legge le VIEW PostgreSQL con la configurazione `settings.csv`/`DB_PASSWORD` e genera report grafici per retribuzione media per reparto, composizione del personale e andamento annuale delle assunzioni. I PNG sono salvati in `output\`.

Per aprire un notebook:

```powershell
jupyter notebook notebooks\analisi_dipendenti.ipynb
```

Seleziona il kernel `.venv` del progetto e imposta `DB_PASSWORD` nella sessione da cui avvii Jupyter.

## Valutazione esplorativa di Machine Learning

Apri `notebooks\modello_ml_dipendenti.ipynb` con il kernel `.venv`. Il notebook legge i dati da PostgreSQL con pandas, calcola l'anzianità, divide i dati in training e test e definisce il target come retribuzione sopra o sotto la mediana del training set. Le feature sono reparto e anzianità; la retribuzione non viene usata come feature.

Il notebook confronta Regressione Logistica, Decision Tree e Random Forest sullo stesso split e riporta accuracy, confusion matrix, precision, recall e F1-score. Le metriche descrivono il campione analizzato e non costituiscono una valutazione predittiva affidabile su nuovi dati.

Con pochi dati o classi mancanti nel test, la valutazione si interrompe con un messaggio esplicito. Il risultato è una prova di fattibilità analitica e non deve guidare decisioni su assunzioni, retribuzioni o singoli dipendenti.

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

   OpenAI resta il provider predefinito per mantenere la compatibilità con configurazioni esistenti. Inserisci anche la password del ruolo read-only in `DB_READONLY_PASSWORD`. `.env` è escluso da Git: non committare credenziali reali. La disponibilità e i limiti di eventuali piani gratuiti dipendono dal provider e dall'account.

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

- Il dataset incluso è ridotto e non supporta stime generalizzabili o valutazioni statistiche conclusive.
- La soglia mediana è un criterio esplorativo scelto per l'analisi, non una policy retributiva.
- L'assistente dipende dalla disponibilità e dai limiti del provider AI; quote e possibili costi dipendono dall'account.
- Il repository non effettua deployment cloud. Un rilascio operativo richiederebbe configurazione degli endpoint, gestione centralizzata dei segreti, rete, permessi, backup e monitoraggio.
- Prima dell'uso operativo sono necessari dataset autorizzati e rappresentativi, validazione con gli stakeholder, test d'integrazione e procedure di gestione e manutenzione.

## Demo finale

La scaletta della presentazione da 10 minuti e le domande tecniche sono in [`DEMO.md`](./DEMO.md).
