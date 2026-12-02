python src\main.py# Demo del Project Work - 10 minuti

## Prima della presentazione

- Avvia PostgreSQL e verifica che il database `academy` contenga le tabelle e le VIEW del progetto.
- Installa le dipendenze con `python -m pip install -r requirements.txt`.
- Imposta `DB_PASSWORD` nella sessione PowerShell.
- Per la demo dell'assistente AI, configura `.env`, il ruolo read-only e una chiave valida per il provider selezionato (`AI_PROVIDER=openai` o `AI_PROVIDER=groq`). Non mostrare né condividere chiavi o password.
- Apri i notebook in VS Code/Jupyter selezionando il kernel `.venv`.
- Se il database contiene pochi dipendenti, mostra il messaggio di dati insufficienti del notebook ML: non sostituire i dati con risultati inventati.

## Scaletta

### 0:00–0:45 | Introduzione

> Presento un gestionale didattico per seguire il percorso dei dati dei dipendenti: dall'inserimento nel database, alla pulizia e analisi, fino a una prima previsione e a un assistente per le query.

Spiega il problema: informazioni gestite in più file sono difficili da mantenere coerenti e da analizzare. Il progetto usa PostgreSQL come fonte principale e Python per elaborare i dati.

### 0:45–1:45 | Architettura e gestionale

Mostra la struttura del repository e avvia, se il database è disponibile:

```powershell
python src\main.py
```

Spiega che il menu esegue operazioni sul database e sincronizza una copia CSV. Indica le tabelle `dipendente` e `dipartimento` e la relazione tramite `id_dipartimento`.

### 1:45–2:45 | PostgreSQL e SQL

Apri `sql\create_tables.sql` e `sql\view.sql`. Mostra chiavi primarie, chiave esterna e VIEW analitiche. Cita le query per stipendio medio per reparto e assunzioni per anno.

### 2:45–3:45 | Pipeline ETL

Apri `src\etl.py` e illustra:

1. **Extract**: lettura del CSV configurato.
2. **Transform**: normalizzazione di date, email e stipendi, rimozione duplicati e scarti motivati.
3. **Load**: collegamento ai reparti esistenti e caricamento dei record validi.

Indica i controlli qualità aggiunti: email duplicate, date future, campi mancanti, stipendi negativi e reparti non riconosciuti. Se l'ETL viene eseguito dal menu, non ripeterlo inutilmente nella presentazione.

### 3:45–4:45 | Analisi e visualizzazioni

Mostra brevemente `notebooks\analisi_dipendenti.ipynb` e poi i grafici prodotti da `notebooks\data_visualization.ipynb` nella cartella `output\`. Spiega che SQL aggrega nelle VIEW e pandas riceve i risultati come DataFrame.

### 4:45–6:30 | Machine Learning

Apri `notebooks\modello_ml_dipendenti.ipynb`. Spiega:

- il modello distingue stipendio sopra la mediana da stipendio sotto o uguale;
- reparto e anzianità sono le feature, lo stipendio non viene usato come feature;
- lo split train/test precede il calcolo della soglia, che viene appresa solo sul train;
- `fit()` addestra, `predict()` produce classi e `score()` calcola l'accuracy;
- confusion matrix, precision, recall e F1-score descrivono tipi diversi di errore.

Mostra il confronto tra Regressione Logistica, Decision Tree e Random Forest solo se il notebook dispone di dati sufficienti. Non presentare un punteggio come risultato reale se la cella non è stata eseguita sul database.

### 6:30–7:15 | Cloud

Spiega con un esempio semplice:

- **IaaS**: risorse virtuali da amministrare;
- **PaaS**: piattaforma gestita per eseguire il software;
- **SaaS**: applicazione pronta all'uso.

AWS S3 e Azure Blob Storage conservano file; AWS RDS e Azure SQL offrono database gestiti; BigQuery è un servizio analitico per grandi volumi. In un trasferimento cambierebbero endpoint, credenziali, rete, permessi, backup e costi, non il concetto di base di Python e SQL. Il progetto non effettua deployment.

### 7:15–8:30 | Assistente AI per SQL

Se API, database e ruolo read-only sono configurati, avvia:

```powershell
python src\assistente_sql.py
```

Inserisci una domanda generale, per esempio «Quanti dipendenti ci sono per reparto?». Mostra la query generata, i controlli read-only e la richiesta di conferma. Spiega che il modello riceve solo la domanda e i metadati dello schema: i record restituiti non vengono inviati all'API.

Se mancano credenziali o rete, presenta il flusso dal codice e dichiara che la chiamata live non è stata verificata.

### 8:30–9:15 | Conclusioni

> Il progetto mostra il percorso completo: PostgreSQL conserva i dati, l'ETL li controlla, i notebook li analizzano e Python addestra un modello didattico. L'AI aiuta a formulare SQL, ma l'applicazione mantiene la validazione, la conferma e i privilegi read-only.

Riconosci i limiti: seed ridotto, risultati ML non generalizzabili, dipendenza dalla disponibilità dell'API e necessità di proteggere credenziali e dati personali.

### 9:15–10:00 | Domande

Lascia spazio alle domande e rispondi usando esempi verificati nel progetto. Non inventare metriche o risultati di esecuzioni non effettuate.

## Domande tecniche possibili

**Perché PostgreSQL è la fonte principale e il CSV una copia?**  
Il database offre tabelle relazionate, vincoli e query; il CSV è utile come copia semplice, ma non gestisce bene scritture concorrenti o relazioni.

**Che cosa fa l'ETL?**  
Estrae dal CSV, trasforma e controlla i campi, quindi carica i record validi nel database. Le righe scartate e i motivi vengono conservati per la revisione.

**Che cosa significa leakage nel modello?**  
È usare durante l'addestramento un'informazione che non sarebbe disponibile al momento della previsione o che rivela direttamente il target. Qui lo stipendio definisce la classe, quindi non entra tra le feature; la mediana viene calcolata solo sul training set.

**Che cosa mostra la confusion matrix?**  
Confronta classe reale e classe prevista: la diagonale sono i casi corretti, fuori diagonale gli errori. Precision e recall aiutano a distinguere falsi positivi e falsi negativi.

**Perché confrontare più modelli?**  
Decision Tree e Random Forest possono descrivere relazioni diverse dalla Regressione Logistica. Si confrontano sullo stesso split, ma un test piccolo non dimostra quale sarà migliore su nuovi dati.

**Come si limita il rischio nell'assistente SQL?**  
La query deve essere una singola `SELECT`, passa un validatore con allowlist, richiede conferma ed è eseguita in transazione read-only con un ruolo PostgreSQL dedicato.

**Quali informazioni vengono inviate al provider AI?**

La domanda e i metadati dello schema necessari a formulare SQL. Il codice non invia righe o risultati del database; l'utente deve comunque evitare di inserire dati personali nella domanda.

**Che cosa cambierebbe usando un database cloud?**  
Endpoint, gestione dei segreti, rete, permessi, backup, costi e responsabilità operative. La logica applicativa Python/SQL rimarrebbe simile, con le opportune modifiche di connessione.

**Quali sono i limiti del modello?**  
Dipende dalla qualità e quantità dei dati, dalla soglia scelta e dallo split. È un esercizio formativo, non va usato per decisioni su persone.
