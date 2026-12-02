# Presentazione cliente - Piattaforma dati del personale (10 minuti)

## Prima della presentazione

- Avvia PostgreSQL e verifica che il database `academy` contenga le tabelle e le VIEW del progetto.
- Installa le dipendenze con `python -m pip install -r requirements.txt`.
- Imposta `DB_PASSWORD` nella sessione PowerShell.
- Per la demo dell'assistente AI, configura `.env`, il ruolo read-only e una chiave valida per il provider selezionato (`AI_PROVIDER=openai` o `AI_PROVIDER=groq`). Non mostrare né condividere chiavi o password.
- Apri i notebook in VS Code/Jupyter selezionando il kernel `.venv`.
- Se il database contiene pochi dipendenti, mostra il messaggio di dati insufficienti del notebook ML: non sostituire i dati con risultati inventati.

## Scaletta

### 0:00–0:45 | Introduzione

> Presento una soluzione integrata per gestire e analizzare i dati del personale: dal caricamento controllato in PostgreSQL, alla produzione di indicatori e report, fino all'esplorazione di modelli analitici e a un assistente per interrogare i dati in linguaggio naturale.

Inquadra il bisogno: le informazioni distribuite tra file e sistemi sono difficili da mantenere coerenti e da trasformare in indicatori affidabili. La soluzione usa PostgreSQL come fonte dati e Python per orchestrare gestione, controlli e analisi.

### 0:45–1:45 | Architettura e gestionale

Mostra la struttura del repository e avvia, se il database è disponibile:

```powershell
python src\main.py
```

Descrivi il flusso operativo: il menu gestisce i record nel database e sincronizza una copia CSV. Indica le tabelle `dipendente` e `dipartimento` e la relazione tramite `id_dipartimento`.

### 1:45–2:45 | PostgreSQL e SQL

Apri `sql\create_tables.sql` e `sql\view.sql`. Mostra chiavi primarie, chiave esterna e VIEW analitiche. Cita le query per stipendio medio per reparto e assunzioni per anno.

### 2:45–3:45 | Pipeline ETL

Apri `src\etl.py` e illustra:

1. **Extract**: lettura del CSV configurato.
2. **Transform**: normalizzazione di date, email e stipendi, rimozione duplicati e scarti motivati.
3. **Load**: collegamento ai reparti esistenti e caricamento dei record validi.

Evidenzia i controlli di qualità: email duplicate, date future, campi mancanti, retribuzioni negative e reparti non riconosciuti. Se la pipeline è già stata eseguita dal menu, mostra il riepilogo invece di ripeterla.

### 3:45–4:45 | Analisi e visualizzazioni

Mostra brevemente `notebooks\analisi_dipendenti.ipynb` e poi i grafici prodotti da `notebooks\data_visualization.ipynb` nella cartella `output\`. Spiega il ruolo delle VIEW SQL nel calcolo degli indicatori e di pandas nella preparazione dei report.

### 4:45–6:30 | Analisi predittiva esplorativa

Apri `notebooks\modello_ml_dipendenti.ipynb`. Presenta il caso d'uso e chiarisci che si tratta di un'analisi esplorativa, non di uno strumento decisionale HR:

- il modello distingue stipendio sopra la mediana da stipendio sotto o uguale;
- reparto e anzianità sono le feature, lo stipendio non viene usato come feature;
- lo split train/test precede il calcolo della soglia, che viene appresa solo sul train;
- `fit()` addestra, `predict()` produce classi e `score()` calcola l'accuracy;
- confusion matrix, precision, recall e F1-score descrivono tipi diversi di errore.

Mostra il confronto tra Regressione Logistica, Decision Tree e Random Forest solo se il notebook dispone di dati sufficienti. Cita metriche solo se la cella è stata eseguita sul database utilizzato per la presentazione; non attribuire al modello risultati non verificati.

### 6:30–7:15 | Cloud

Inquadra brevemente le opzioni architetturali:

- **IaaS**: risorse virtuali da amministrare;
- **PaaS**: piattaforma gestita per eseguire il software;
- **SaaS**: applicazione pronta all'uso.

AWS S3 e Azure Blob Storage conservano file; AWS RDS e Azure SQL offrono database gestiti; BigQuery è un servizio analitico per grandi volumi. Un'eventuale migrazione richiederebbe endpoint, gestione dei segreti, rete, permessi, backup e controllo dei costi. Il repository non effettua deployment cloud.

### 7:15–8:30 | Assistente AI per SQL

Se API, database e ruolo read-only sono configurati, avvia:

```powershell
python src\assistente_sql.py
```

Inserisci una domanda generale, per esempio «Quanti dipendenti ci sono per reparto?». Mostra la query generata, i controlli read-only e la richiesta di conferma. Spiega che il modello riceve solo la domanda e i metadati dello schema: i record restituiti non vengono inviati all'API.

Se mancano credenziali o rete, presenta il flusso dal codice e dichiara che la chiamata live non è stata verificata.

### 8:30–9:15 | Conclusioni

> La soluzione copre il flusso dei dati: PostgreSQL li conserva, l'ETL ne controlla la qualità, le VIEW e i notebook producono indicatori e analisi. L'assistente AI supporta la formulazione delle query, mentre validazione, conferma esplicita e privilegi read-only restano sotto il controllo dell'applicazione.

Dichiara i limiti attuali: dataset ridotto, metriche ML non generalizzabili, dipendenza dal provider AI e necessità di proteggere credenziali e dati personali. Per un impiego operativo servirebbero dati rappresentativi e autorizzati, validazione con gli stakeholder e controlli organizzativi e tecnici adeguati.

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
Dipende dalla qualità e quantità dei dati, dalla soglia scelta e dallo split. È una valutazione esplorativa su un campione limitato e non va usata per decisioni individuali o retributive.
