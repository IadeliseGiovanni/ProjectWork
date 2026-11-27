# Project Work - Gestionale Aziendale

Applicazione didattica per gestire dipendenti, analizzare i dati con Pandas e pulire/importare nuovi record con una pipeline ETL.

## Requisiti

- Python 3.10 o superiore
- PostgreSQL
- Database `academy`
- Utente PostgreSQL `postgres`

## Installazione

1. Creare un ambiente virtuale Python:
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. Installare le dipendenze:
   ```powershell
   pip install -r requirements.txt
   ```

3. Creare le tabelle e i dati iniziali nel database:
   ```powershell
   psql -h localhost -U postgres -d academy -f sql\create_tables.sql
   ```

4. Avviare l'applicazione:
   ```powershell
   python src\gestionale.py
   ```

5. Per eseguire l'analisi Pandas in Jupyter:
   ```powershell
   jupyter notebook notebooks\analisi_dipendenti.ipynb
   ```
   Il notebook legge i fogli `Dipendente` e `Reparto` di `dataset_dipendenti_dipartimenti.xlsx`, esporta il foglio dipendenti in CSV e mostra pulizia e imputazione. Selezionare come kernel l'ambiente `.venv` del progetto, dove è disponibile `openpyxl`, poi eseguire le celle.

6. Per eseguire la pipeline ETL sui nuovi dipendenti:
   ```powershell
   python src\etl.py
   ```

## Configurazione database

I parametri di connessione PostgreSQL sono definiti nella funzione `get_connessione()` in `src\gestionale.py`:

- Host: `localhost`
- Database: `academy`
- Utente: `postgres`
- Password: `postgres`
- Porta: `5432`

Il gestionale usa le tabelle PostgreSQL `dipendente` e `dipartimento`; il CSV in `data\dipendenti.csv` viene mantenuto sincronizzato come copia dei dati.

## Flusso integrato CSV e PostgreSQL

Il database PostgreSQL è il riferimento per il gestionale. Al primo avvio, se la tabella `dipendente` è vuota, i dipendenti del CSV vengono importati nel database; se contiene già dati, il CSV viene aggiornato come copia dei dati del database. Aggiunta, modifica e aumento degli stipendi aggiornano entrambi. La modifica si seleziona tramite ID.
Dal menu del gestionale è disponibile anche l'opzione `9` per eseguire la pipeline ETL sui nuovi dipendenti e risincronizzare subito il CSV in memoria.

## Pipeline ETL (giorno 7)

`src\etl.py` genera `data\dipendenti_nuovi_sporchi.csv` con dati di esempio se il file non esiste, poi lo legge e pulisce con Pandas: elimina duplicati, converte date e stipendi, e scarta le righe con email o data assenti/non valide. Le righe scartate, con il motivo, vengono salvate in `data\dipendenti_scartati.csv`. I record validi vengono caricati con `pandas.to_sql()` nella tabella relazionale `dipendente` del database `academy`; l'ID viene generato dal database, `HR` viene associato a `Risorse Umane` e il reparto `Finance` è incluso nel seed SQL. Le email già presenti vengono saltate, così una seconda esecuzione non duplica i dipendenti. Prima di eseguire l'ETL, inizializzare o aggiornare il database con `sql\create_tables.sql`.

# ProjectWork
Project work didattico: gestionale dipendenti con Python e PostgreSQL, in evoluzione verso analisi dati con Pandas/NumPy, pipeline ETL, visualizzazioni, machine learning e integrazione con AI generativa.
