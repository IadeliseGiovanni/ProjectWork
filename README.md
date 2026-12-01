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
   python src\main.py
   ```

5. Per eseguire l'analisi Pandas in Jupyter:
   ```powershell
   jupyter notebook notebooks\analisi_dipendenti.ipynb
   ```
   Il notebook legge i fogli `Dipendente` e `Reparto` di `dataset_dipendenti_dipartimenti.xlsx`, esporta il foglio dipendenti in CSV e mostra pulizia e imputazione. Selezionare come kernel l'ambiente `.venv` del progetto, dove è disponibile `openpyxl`, poi eseguire le celle.

6. Per il laboratorio di Machine Learning sui dipendenti:
   ```powershell
   jupyter notebook notebooks\modello_ml_dipendenti.ipynb
   ```
   Il notebook legge da PostgreSQL reparto, data di assunzione e stipendio; costruisce le feature reparto/anzianità e addestra una Regressione Logistica. La mediana viene calcolata solo sugli stipendi del training set. Seleziona il kernel `.venv` e imposta `DB_PASSWORD` come descritto sotto. Le dipendenze, incluso `scikit-learn`, si installano con `pip install -r requirements.txt`.

7. Per eseguire la pipeline ETL sui nuovi dipendenti:
   ```powershell
   python src\etl.py
   ```

## Configurazione database

Le impostazioni del progetto sono in `settings.csv` nella cartella principale. Il file deve avere le otto colonne previste e una sola riga; `DB_CONNECTION_URL` indica l'host e la porta nel formato `localhost:5432`. I percorsi di input e output sono relativi alla cartella principale del progetto se non sono assoluti.

La password non è salvata nel CSV: il campo `DB_PASSWORD` contiene `${DB_PASSWORD}` e il programma legge la password dalla variabile d'ambiente omonima. In PowerShell, impostarla prima di avviare il gestionale o l'ETL:

```powershell
$env:DB_PASSWORD = "la_tua_password"
python src\main.py
```

Il database configurato è `academy` e l'utente predefinito è `postgres`; host, porta, file ETL e percorsi si possono cambiare in `settings.csv`.

Il gestionale usa le tabelle PostgreSQL `dipendente` e `dipartimento`; il CSV in `data\dipendenti.csv` viene mantenuto sincronizzato come copia dei dati.

## Flusso integrato CSV e PostgreSQL

Il database PostgreSQL è il riferimento per il gestionale. Al primo avvio, se la tabella `dipendente` è vuota, i dipendenti del CSV vengono importati nel database; se contiene già dati, il CSV viene aggiornato come copia dei dati del database. Aggiunta, modifica e aumento degli stipendi aggiornano entrambi. La modifica si seleziona tramite ID.
Dal menu del gestionale è disponibile anche l'opzione `9` per eseguire la pipeline ETL sui nuovi dipendenti e risincronizzare subito il CSV in memoria.

## Pipeline ETL 

`src\etl.py` genera il file di input indicato in `settings.csv` con dati di esempio se non esiste, poi lo legge e pulisce con Pandas: elimina duplicati, converte date e stipendi, e scarta le righe con email o data assenti/non valide. Le righe scartate, con il motivo, vengono salvate nel file di output configurato. I record validi vengono caricati con `pandas.to_sql()` nella tabella relazionale `dipendente`; l'ID viene generato dal database, `HR` viene associato a `Risorse Umane` e il reparto `Finance` è incluso nel seed SQL. Le email già presenti vengono saltate, così una seconda esecuzione non duplica i dipendenti. Prima di eseguire l'ETL, inizializzare o aggiornare il database con `sql\create_tables.sql`.

# ProjectWork
Project work didattico: gestionale dipendenti con Python e PostgreSQL, in evoluzione verso analisi dati con Pandas/NumPy, pipeline ETL, visualizzazioni, machine learning e integrazione con AI generativa.
