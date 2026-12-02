import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd


ROOT_PROGETTO = Path(__file__).resolve().parents[1]
FILE_SETTINGS = ROOT_PROGETTO / "settings.csv"
GROQ_BASE_URL_PREDEFINITO = "https://api.groq.com/openai/v1"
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


@dataclass(frozen=True)
class ConfigurazioneAI:
    provider: str
    api_key: str
    model: str
    base_url: str | None


def carica_configurazione_ai() -> ConfigurazioneAI:
    provider = os.environ.get("AI_PROVIDER", "openai").strip().casefold()

    if provider == "openai":
        api_key = os.environ.get("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError(
                "Imposta OPENAI_API_KEY in .env o nell'ambiente "
                "quando AI_PROVIDER=openai."
            )
        model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini").strip()
        if not model:
            raise ValueError("OPENAI_MODEL non può essere vuoto.")
        return ConfigurazioneAI(provider, api_key, model, None)

    if provider == "groq":
        api_key = os.environ.get("GROQ_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError(
                "Imposta GROQ_API_KEY in .env o nell'ambiente "
                "quando AI_PROVIDER=groq."
            )
        model = os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b").strip()
        if not model:
            raise ValueError("GROQ_MODEL non può essere vuoto.")
        base_url = os.environ.get(
            "GROQ_BASE_URL",
            GROQ_BASE_URL_PREDEFINITO,
        ).strip()
        if not base_url:
            raise ValueError("GROQ_BASE_URL non può essere vuoto.")
        return ConfigurazioneAI(provider, api_key, model, base_url)

    raise ValueError("AI_PROVIDER deve essere 'openai' oppure 'groq'.")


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
