import os
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd


ROOT_PROGETTO = Path(__file__).resolve().parents[1]
FILE_SETTINGS = ROOT_PROGETTO / "settings.csv"
COLONNE_SETTINGS = [
    "DB_CONNECTION_URL",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
    "INPUT_FILE_PATH",
    "OUTPUT_FILE_PATH",
    "INPUT_FILE_NAME",
    "OUTPUT_FILE_NAME",
]


def carica_impostazioni():
    if not FILE_SETTINGS.is_file():
        raise FileNotFoundError(f"File di configurazione non trovato: {FILE_SETTINGS}")

    dati = pd.read_csv(FILE_SETTINGS, dtype="string", keep_default_na=False)
    if list(dati.columns) != COLONNE_SETTINGS:
        raise ValueError(
            "Le colonne di settings.csv devono essere, nell'ordine: "
            f"{', '.join(COLONNE_SETTINGS)}."
        )
    if len(dati) != 1:
        raise ValueError("settings.csv deve contenere una sola riga di configurazione.")

    impostazioni = dati.iloc[0].to_dict()
    campi_vuoti = [
        campo for campo, valore in impostazioni.items()
        if not valore.strip()
    ]
    if campi_vuoti:
        raise ValueError(
            f"Valori mancanti in settings.csv: {', '.join(campi_vuoti)}."
        )
    return impostazioni


def credenziali_database(impostazioni):
    endpoint = urlsplit(f"//{impostazioni['DB_CONNECTION_URL']}")
    try:
        porta = endpoint.port
    except ValueError as errore:
        raise ValueError("DB_CONNECTION_URL deve avere formato host:porta.") from errore
    if not endpoint.hostname or porta is None:
        raise ValueError("DB_CONNECTION_URL deve avere formato host:porta.")

    if impostazioni["DB_PASSWORD"] != "${DB_PASSWORD}":
        raise ValueError(
            "Per sicurezza, DB_PASSWORD in settings.csv deve essere ${DB_PASSWORD}."
        )
    password = os.environ.get("DB_PASSWORD", "")
    if not password:
        raise RuntimeError(
            "Imposta la variabile d'ambiente DB_PASSWORD prima di collegarti al database."
        )

    return {
        "host": endpoint.hostname,
        "port": porta,
        "database": impostazioni["DB_NAME"],
        "user": impostazioni["DB_USER"],
        "password": password,
    }


def percorso_configurato(cartella, nome_file):
    percorso_cartella = Path(cartella)
    if not percorso_cartella.is_absolute():
        percorso_cartella = ROOT_PROGETTO / percorso_cartella
    return percorso_cartella / nome_file
