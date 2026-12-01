from decimal import Decimal, InvalidOperation

import pandas as pd
from sqlalchemy import bindparam, create_engine, inspect, text

from configurazione import carica_impostazioni, percorso_configurato
from gestionale import get_connessione


IMPOSTAZIONI = carica_impostazioni()
FILE_INPUT = percorso_configurato(
    IMPOSTAZIONI["INPUT_FILE_PATH"],
    IMPOSTAZIONI["INPUT_FILE_NAME"],
)
FILE_SCARTI = percorso_configurato(
    IMPOSTAZIONI["OUTPUT_FILE_PATH"],
    IMPOSTAZIONI["OUTPUT_FILE_NAME"],
)
TABELLA_DIPENDENTI = "dipendente"
COLONNE_INPUT = [
    "nome",
    "cognome",
    "email",
    "data_assunzione",
    "stipendio",
    "reparto",
    "id_reparto",
]
CSV_SIMULATO = """nome,cognome,email,data_assunzione,stipendio,reparto,id_reparto
Marco,Rossi,marco.rossi@email.it,12/03/2021,€ 32.500,IT,101
Laura,Bianchi,laura.bianchi@email.it,2020-07-15,€28.750,HR,102
Giuseppe,Esposito,,15-09-2019,"€ 41.200,00",Finance,103
Anna,Romano,anna.romano@email.it,03/11/22,€35.000,Marketing,104
Luca,Ferrari,luca.ferrari@email.it,2018/01/25,€ 29.800,IT,101
Sara,Russo,sara.russo@email.it,,€31.500,HR,102
Matteo,Conti,matteo.conti@email.it,7 agosto 2020,€ 45.000,Finance,103
Elena,De Luca,elena.deluca@email.it,2021-12-01,€ 33.200,Marketing,104
Davide,Marino,davide.marino@email.it,01/02/2023,€ 27.900,IT,101
Chiara,Greco,,2022-06-18,€ 38.750,HR,102
Alessandro,Bruno,alessandro.bruno@email.it,2019/10/30,€ 42.600,Finance,103
Francesca,Gallo,francesca.gallo@email.it,14-04-2021,€ 31.000,Marketing,104
Marco,Rossi,marco.rossi@email.it,12/03/2021,€ 32.500,IT,101
Andrea,Costa,andrea.costa@email.it,2020-02-29,€ 36.400,IT,101
Valentina,Fontana,valentina.fontana@email.it,31/09/2022,€ 34.800,HR,102
Simone,Moretti,simone.moretti@email.it,2021-05-17,€ 39.200,Finance,103
Marta,Barbieri,marta.barbieri@email.it,18/01/2020,€ 30.500,Marketing,104
Paolo,Rinaldi,paolo.rinaldi@email.it,2023-03-11,€ 28.300,IT,101
Giulia,Leone,giulia.leone@email.it,05-12-2019,€ 44.100,HR,102
Stefano,Pellegrini,stefano.pellegrini@email.it,2022/09/14,€ 37.600,Finance,103
Roberta,Serra,roberta.serra@email.it,2020-11-03,€ 32.900,Marketing,104
Nicola,Ferrara,nicola.ferrara@email.it,01/07/2021,€ 35.700,IT,101
Ilaria,Piras,ilaria.piras@email.it,2022-01-20,€ 29.400,HR,102
Tommaso,Sanna,tommaso.sanna@email.it,2018-12-10,€ 48.000,Finance,103
Irene,Mancini,irene.mancini@email.it,10/10/2020,€ 33.900,Marketing,104
"""


def genera_csv_sporco(percorso_file=FILE_INPUT) :
    if percorso_file.is_file() :
        return
    percorso_file.parent.mkdir(parents=True, exist_ok=True)
    percorso_file.write_text(CSV_SIMULATO, encoding="utf-8")


def extract(percorso_file=FILE_INPUT) :
    if not percorso_file.is_file() :
        raise FileNotFoundError(f"CSV di input non trovato: {percorso_file}")

    dati = pd.read_csv(percorso_file, dtype="string")
    colonne_mancanti = sorted(set(COLONNE_INPUT) - set(dati.columns))
    if colonne_mancanti :
        raise ValueError(f"Colonne mancanti nel CSV: {', '.join(colonne_mancanti)}")
    return dati[COLONNE_INPUT].copy()


def _converti_stipendio(valore) :
    if pd.isna(valore) :
        return None

    testo = str(valore).strip().replace("€", "").replace("\u00a0", "").replace(" ", "")
    if not testo :
        return None

    if "," in testo and "." in testo :
        if testo.rfind(",") > testo.rfind(".") :
            testo = testo.replace(".", "").replace(",", ".")
        else :
            testo = testo.replace(",", "")
    elif "," in testo :
        testo = testo.replace(",", ".")
    elif "." in testo :
        parte_intera, _, parte_decimale = testo.rpartition(".")
        if parte_intera.isdigit() and len(parte_decimale) == 3 :
            testo = testo.replace(".", "")

    try :
        stipendio = Decimal(testo)
    except InvalidOperation :
        return None

    if not stipendio.is_finite() or stipendio < 0 :
        return None
    try :
        return stipendio.quantize(Decimal("0.01"))
    except InvalidOperation :
        return None


def transform(dati) :
    dati = dati[COLONNE_INPUT].copy().reset_index(drop=True)
    dati.insert(0, "riga_csv", dati.index + 2)
    dati_originali = dati.copy()

    for colonna in ("nome", "cognome", "email", "reparto", "data_assunzione") :
        dati[colonna] = (
            dati[colonna]
            .fillna("")
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    dati["email"] = dati["email"].str.lower()
    stipendi = dati["stipendio"].map(_converti_stipendio)
    date_parse = pd.to_datetime(
        dati["data_assunzione"],
        format="mixed",
        dayfirst=True,
        errors="coerce",
    )
    dati["stipendio"] = stipendi
    dati["data_assunzione"] = date_parse

    motivi_scarto = [[] for _ in range(len(dati))]

    def aggiungi_motivo(mask, motivo) :
        for indice, da_scartare in enumerate(mask.fillna(False).tolist()) :
            if da_scartare :
                motivi_scarto[indice].append(motivo)

    duplicati = dati[COLONNE_INPUT].duplicated(keep="first")
    aggiungi_motivo(duplicati, "riga duplicata")
    email_duplicate = dati["email"].notna() & dati["email"].duplicated(keep="first")
    aggiungi_motivo(email_duplicate, "email duplicata nel file")
    aggiungi_motivo(dati["nome"].eq(""), "nome mancante")
    aggiungi_motivo(dati["cognome"].eq(""), "cognome mancante")
    aggiungi_motivo(
        ~dati["email"].str.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", na=False),
        "email mancante o non valida",
    )
    aggiungi_motivo(dati["data_assunzione"].isna(), "data assunzione mancante o non valida")
    aggiungi_motivo(
        dati["data_assunzione"] > pd.Timestamp.today().normalize(),
        "data assunzione futura",
    )
    aggiungi_motivo(dati["reparto"].isna(), "reparto mancante")
    aggiungi_motivo(
        dati["stipendio"].isna(),
        "stipendio mancante o non valido",
    )

    da_scartare = pd.Series([bool(motivi) for motivi in motivi_scarto], index=dati.index)
    righe_scartate = dati_originali.loc[da_scartare].copy()
    righe_scartate["motivo_scarto"] = [
        "; ".join(motivi_scarto[indice])
        for indice in righe_scartate.index
    ]

    indici_caricabili = da_scartare[~da_scartare].index
    dati_puliti = dati.loc[indici_caricabili].copy()
    dati_puliti["data_assunzione"] = dati_puliti["data_assunzione"].dt.date
    dati_puliti = dati_puliti.drop(
        columns=["riga_csv", "id_reparto"]
    ).reset_index(drop=True)

    print("\n--- DataFrame pulito pronto per il caricamento ---")
    print(dati_puliti)

    return dati_puliti, righe_scartate


def verifica_qualita(dati_puliti):
    colonne_obbligatorie = [
        "nome",
        "cognome",
        "email",
        "data_assunzione",
        "stipendio",
        "reparto",
    ]
    controlli = {
        "campi obbligatori mancanti": dati_puliti[colonne_obbligatorie].isna().any().any(),
        "email duplicate": dati_puliti["email"].duplicated().any(),
        "stipendi negativi": (dati_puliti["stipendio"] < 0).any(),
        "date di assunzione future": (
            pd.to_datetime(dati_puliti["data_assunzione"])
            > pd.Timestamp.today().normalize()
        ).any(),
    }
    print("\n--- Controlli qualità dopo la pulizia ---")
    for nome_controllo, esito in controlli.items():
        print(f"{nome_controllo}: {'ERRORE' if esito else 'OK'}")

    errori = [nome for nome, esito in controlli.items() if esito]
    if errori:
        raise ValueError(
            "I controlli qualità hanno rilevato problemi: "
            + ", ".join(errori)
        )


def load(dati_puliti, engine) :
    if dati_puliti.empty :
        raise ValueError("Non ci sono righe valide da caricare nel database.")

    with engine.begin() as connessione:
        schema = inspect(connessione)
        if not schema.has_table("dipartimento") or not schema.has_table(TABELLA_DIPENDENTI):
            raise RuntimeError(
                "Le tabelle dipartimento e dipendente non esistono. "
                "Inizializza il database con sql\\create_tables.sql."
            )

        reparti = connessione.execute(
            text("SELECT id, nome FROM dipartimento ORDER BY id")
        ).all()
        id_per_reparto = {}
        for id_reparto, nome_reparto in reparti:
            id_per_reparto.setdefault(nome_reparto.strip().casefold(), id_reparto)

        reparti_csv = (
            dati_puliti["reparto"]
            .astype("string")
            .str.strip()
            .str.casefold()
            .replace({"hr": "risorse umane"})
        )
        reparti_mancanti = sorted(set(reparti_csv) - set(id_per_reparto))
        if reparti_mancanti:
            raise ValueError(
                "Reparti non presenti nella tabella dipartimento: "
                f"{', '.join(reparti_mancanti)}. "
                "Esegui sql\\create_tables.sql per aggiornare i reparti."
            )

        dati_da_caricare = dati_puliti.drop(columns="reparto").copy()
        dati_da_caricare["id_dipartimento"] = reparti_csv.map(id_per_reparto)

        email_esistenti = set(
            connessione.execute(
                text(
                    "SELECT email FROM dipendente "
                    "WHERE email IN :emails"
                ).bindparams(bindparam("emails", expanding=True)),
                {"emails": dati_da_caricare["email"].tolist()},
            ).scalars()
        )
        gia_presenti = dati_da_caricare["email"].isin(email_esistenti)
        nuovi_dipendenti = dati_da_caricare.loc[~gia_presenti]

        if nuovi_dipendenti.empty:
            return 0, int(gia_presenti.sum())

        numero_caricati = nuovi_dipendenti.to_sql(
            TABELLA_DIPENDENTI,
            con=connessione,
            if_exists="append",
            index=False,
        )
        return int(numero_caricati or 0), int(gia_presenti.sum())


def esegui_pipeline() :
    genera_csv_sporco()
    dati_originali = extract()
    engine = create_engine(
        "postgresql+psycopg2://",
        creator=get_connessione,
        pool_pre_ping=True,
    )
    try :
        dati_puliti, righe_scartate = transform(dati_originali)
        verifica_qualita(dati_puliti)
        FILE_SCARTI.parent.mkdir(parents=True, exist_ok=True)
        righe_scartate.to_csv(FILE_SCARTI, index=False, encoding="utf-8")
        print(f"Righe lette: {len(dati_originali)}")
        print(f"Righe valide: {len(dati_puliti)}")
        print(f"Righe scartate: {len(righe_scartate)} ({FILE_SCARTI})")
        if not righe_scartate.empty:
            print("Motivi degli scarti:")
            print(righe_scartate["motivo_scarto"].value_counts().to_string())
        numero_caricati, gia_presenti = load(dati_puliti, engine)
        print(f"Righe caricate in PostgreSQL: {numero_caricati}")
        print(f"Righe già presenti (email): {gia_presenti}")
    finally :
        engine.dispose()


def main() :
    esegui_pipeline()


if __name__ == "__main__" :
    main()
