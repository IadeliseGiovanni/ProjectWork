"""Assistente didattico per generare ed eseguire query PostgreSQL di sola lettura."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd
import psycopg2
import sqlglot
from dotenv import load_dotenv
from openai import OpenAI, OpenAIError
from sqlglot import exp
from sqlglot.errors import ParseError


ROOT_PROGETTO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_PROGETTO / "src"))

from configurazione import (
    ConfigurazioneAI,
    carica_configurazione_ai,
    carica_impostazioni,
)


RELAZIONI_CONSENTITE = frozenset({
    "dipendente",
    "dipartimento",
    "vw_analisi_reparti",
    "vw_assunzioni_anno",
    "vw_dipendenti_analitica",
})
FUNZIONI_CONSENTITE = frozenset({
    "ABS",
    "AVG",
    "COALESCE",
    "COUNT",
    "DATE_PART",
    "DATE_TRUNC",
    "EXTRACT",
    "LOWER",
    "MAX",
    "MIN",
    "NULLIF",
    "ROUND",
    "SUM",
    "UPPER",
})
MASSIMO_RIGHE_MOSTRATE = 500
ISTRUZIONI_MODELLO = """
Genera una sola query PostgreSQL di sola lettura per rispondere alla domanda.
Usa esclusivamente le tabelle e le colonne presenti nello schema fornito.
Non usare CTE, commenti, istruzioni multiple o funzioni non necessarie.
Restituisci solo SQL, senza blocchi Markdown o spiegazioni.
"""

load_dotenv(ROOT_PROGETTO / ".env")


class QueryNonValida(ValueError):
    """La query generata non rispetta le regole di sola lettura."""


def credenziali_sola_lettura() -> dict[str, object]:
    impostazioni = carica_impostazioni()
    endpoint = urlsplit(f"//{impostazioni['DB_CONNECTION_URL']}")
    try:
        porta = endpoint.port
    except ValueError as errore:
        raise ValueError("DB_CONNECTION_URL deve avere formato host:porta.") from errore
    if not endpoint.hostname or porta is None:
        raise ValueError("DB_CONNECTION_URL deve avere formato host:porta.")

    utente = os.environ.get("DB_READONLY_USER", "").strip()
    password = os.environ.get("DB_READONLY_PASSWORD", "")
    if not utente or not password:
        raise RuntimeError(
            "Imposta DB_READONLY_USER e DB_READONLY_PASSWORD per l'assistente SQL."
        )

    return {
        "host": endpoint.hostname,
        "port": porta,
        "dbname": impostazioni["DB_NAME"],
        "user": utente,
        "password": password,
    }


def connetti_sola_lettura():
    connessione = psycopg2.connect(**credenziali_sola_lettura())
    connessione.set_session(readonly=True, autocommit=False)
    return connessione


def estrai_schema(connessione) -> tuple[str, frozenset[str]]:
    """Legge solo metadati dello schema; nessuna riga dei dipendenti viene letta."""
    with connessione.cursor() as cursore:
        cursore.execute(
            """
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = %s
              AND table_name = ANY(%s)
            ORDER BY table_name, ordinal_position
            """,
            ("public", sorted(RELAZIONI_CONSENTITE)),
        )
        righe = cursore.fetchall()

    colonne_per_tabella: dict[str, list[str]] = {}
    for nome_tabella, nome_colonna, tipo_dato in righe:
        colonne_per_tabella.setdefault(nome_tabella, []).append(
            f"{nome_colonna} ({tipo_dato})"
        )
    if not colonne_per_tabella:
        raise RuntimeError(
            "Nessuna tabella o VIEW attesa trovata nello schema public. "
            "Verifica le tabelle e le VIEW del progetto."
        )

    schema = "\n".join(
        f"{tabella}: {', '.join(colonne)}"
        for tabella, colonne in colonne_per_tabella.items()
    )
    return schema, frozenset(colonne_per_tabella)


def crea_client_ai(configurazione: ConfigurazioneAI) -> OpenAI:
    if configurazione.base_url is not None:
        return OpenAI(
            api_key=configurazione.api_key,
            base_url=configurazione.base_url,
        )
    return OpenAI(api_key=configurazione.api_key)


def genera_query(client: OpenAI, modello: str, domanda: str, schema: str) -> str:
    risposta = client.chat.completions.create(
        model=modello,
        temperature=0,
        messages=[
            {"role": "system", "content": ISTRUZIONI_MODELLO},
            {
                "role": "user",
                "content": f"Schema PostgreSQL:\n{schema}\n\nDomanda:\n{domanda}",
            },
        ],
    )
    contenuto = risposta.choices[0].message.content
    if not contenuto or not contenuto.strip():
        raise RuntimeError("Il servizio AI non ha restituito una query.")

    query = contenuto.strip()
    if query.startswith("```") and query.endswith("```"):
        righe = query.splitlines()
        query = "\n".join(righe[1:-1]).strip()
    return query


def valida_query(
    query: str,
    tabelle_consentite: frozenset[str] = RELAZIONI_CONSENTITE,
) -> str:
    """Accetta una sola SELECT su relazioni e funzioni esplicitamente autorizzate."""
    try:
        istruzioni = sqlglot.parse(query, read="postgres")
    except ParseError as errore:
        raise QueryNonValida(f"Errore di sintassi SQL: {errore}") from errore

    if len(istruzioni) != 1 or istruzioni[0] is None:
        raise QueryNonValida("È consentita una sola istruzione SQL.")

    espressione = istruzioni[0]
    if not isinstance(espressione, exp.Select):
        raise QueryNonValida("Sono consentite esclusivamente query SELECT.")
    for elemento in espressione.walk():
        if isinstance(elemento, exp.Select):
            if elemento.args.get("with") is not None:
                raise QueryNonValida("Le query con CTE non sono consentite.")
            if elemento.args.get("into") is not None:
                raise QueryNonValida("SELECT INTO non è consentita.")

        if isinstance(elemento, exp.Table):
            nome_tabella = elemento.name.casefold()
            if (
                elemento.db
                or elemento.catalog
                or nome_tabella not in tabelle_consentite
            ):
                raise QueryNonValida(
                    f"Tabella non consentita: {elemento.sql(dialect='postgres')}."
                )

        if isinstance(elemento, exp.Func):
            nome_funzione = elemento.sql_name().upper()
            if nome_funzione not in FUNZIONI_CONSENTITE:
                raise QueryNonValida(
                    f"Funzione SQL non consentita: {nome_funzione}."
                )

    return query.strip()


def esegui_query(query: str) -> None:
    connessione = connetti_sola_lettura()
    try:
        with connessione:
            with connessione.cursor() as cursore:
                cursore.execute(query)
                if cursore.description is None:
                    raise RuntimeError("La query non ha restituito colonne.")

                colonne = [descrizione[0] for descrizione in cursore.description]
                righe = cursore.fetchmany(MASSIMO_RIGHE_MOSTRATE + 1)
                ha_altre_righe = len(righe) > MASSIMO_RIGHE_MOSTRATE
                tabella = pd.DataFrame(
                    righe[:MASSIMO_RIGHE_MOSTRATE],
                    columns=colonne,
                )
                if tabella.empty:
                    print("La query non ha restituito righe.")
                else:
                    print(tabella.to_string(index=False))
                if ha_altre_righe:
                    print(
                        f"\nVisualizzate le prime {MASSIMO_RIGHE_MOSTRATE} righe."
                    )
    finally:
        connessione.close()


def main() -> int:
    domanda = input("Scrivi una domanda sui dati dei dipendenti: ").strip()
    if not domanda:
        print("La domanda non può essere vuota.")
        return 1

    try:
        configurazione_ai = carica_configurazione_ai()
    except (RuntimeError, ValueError) as errore:
        print(errore)
        return 1

    try:
        connessione = connetti_sola_lettura()
        try:
            schema, relazioni_presenti = estrai_schema(connessione)
        finally:
            connessione.close()
    except (OSError, ValueError, RuntimeError, psycopg2.Error) as errore:
        print(f"Impossibile leggere lo schema PostgreSQL: {errore}")
        return 1

    try:
        client = crea_client_ai(configurazione_ai)
        query_generata = genera_query(
            client,
            configurazione_ai.model,
            domanda,
            schema,
        )
    except (OpenAIError, RuntimeError, ValueError) as errore:
        print(
            "Impossibile generare la query con "
            f"{configurazione_ai.provider}: {errore}"
        )
        return 1

    print("\nQuery generata:")
    print(query_generata)
    try:
        query_validata = valida_query(query_generata, relazioni_presenti)
    except QueryNonValida as errore:
        print(f"Query rifiutata: {errore}")
        return 1

    conferma = input("\nEseguire questa query di sola lettura? (s/n): ").strip().lower()
    if conferma != "s":
        print("Esecuzione annullata.")
        return 0

    try:
        esegui_query(query_validata)
    except (OSError, RuntimeError, psycopg2.Error) as errore:
        print(f"Errore durante l'esecuzione read-only: {errore}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
