# Project Work - Gestionale Aziendale

Applicazione console in Python per gestire dipendenti da un file CSV e da un database PostgreSQL.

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
   psql -h localhost -U postgres -d academy -f create_tables.sql
   ```

4. Avviare l'applicazione:
   ```powershell
   python projectwork.py
   ```

5. Per eseguire l'analisi Pandas in Jupyter:
   ```powershell
   jupyter notebook analisi_dipendenti.ipynb
   ```
   Selezionare come kernel l'ambiente Python in cui sono state installate le dipendenze, poi eseguire la cella con `Shift+Enter`.

## Configurazione database

I parametri di connessione sono definiti nella funzione `get_connessione()` nel file `projectwork.py`:

- Host: `localhost`
- Database: `academy`
- Utente: `postgres`
- Password: `postgres`
- Porta: `5432`

Il gestionale usa le tabelle PostgreSQL `dipendente` e `dipartimento`; il CSV viene mantenuto sincronizzato come copia dei dati.

## Flusso integrato CSV e PostgreSQL

Il database PostgreSQL è il riferimento per il gestionale. Al primo avvio, se la tabella `dipendente` è vuota, i dipendenti del CSV vengono importati nel database; se contiene già dati, il CSV viene aggiornato come copia dei dati del database. Aggiunta, modifica e aumento degli stipendi aggiornano entrambi. La modifica si seleziona tramite ID.
