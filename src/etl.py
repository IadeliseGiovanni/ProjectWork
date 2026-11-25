from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd
from IPython.display import display
from sqlalchemy import Date, Integer, Numeric, String, create_engine, text

from gestionale import get_connessione


ROOT_PROGETTO = Path(__file__).resolve().parents[1]
FILE_INPUT = ROOT_PROGETTO / "data" / "dipendenti_nuovi_sporchi.csv"
FILE_SCARTI = ROOT_PROGETTO / "data" / "dipendenti_scartati.csv"
TABELLA_STAGING = "staging_dipendenti_etl"
COLONNE_INPUT = [
    "nome",
    "cognome",
    "email",
    "data_assunzione",
    "reparto",
    "stipendio",
]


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


def _prepara_reparti(dipartimenti) :
    reparti_per_nome = {}
    for id_reparto, nome in dipartimenti[["id", "nome"]].itertuples(index=False, name=None) :
        chiave = str(nome).strip().casefold()
        reparti_per_nome.setdefault(chiave, []).append(int(id_reparto))

    reparti_validi = {
        nome: ids[0]
        for nome, ids in reparti_per_nome.items()
        if len(ids) == 1
    }
    return reparti_validi


def transform(dati, dipartimenti) :
    dati = dati[COLONNE_INPUT].copy().reset_index(drop=True)
    for colonna in ("nome", "cognome", "email", "reparto", "data_assunzione") :
        dati[colonna] = dati[colonna].fillna("").astype("string").str.strip()

    dati["email"] = dati["email"].str.lower()
    stipendi = dati["stipendio"].map(_converti_stipendio)
    date_testo = dati["data_assunzione"].replace("", pd.NA)
    date_parse = pd.to_datetime(
        date_testo,
        format="mixed",
        dayfirst=True,
        errors="coerce",
    )
    date_assunzione = date_parse.dt.date

    reparti_validi = _prepara_reparti(dipartimenti)
    reparti_normalizzati = dati["reparto"].str.casefold()
    id_reparti = reparti_normalizzati.map(reparti_validi)

    motivi_scarto = [[] for _ in range(len(dati))]

    def aggiungi_motivo(mask, motivo) :
        for indice, da_scartare in enumerate(mask.fillna(False).tolist()) :
            if da_scartare :
                motivi_scarto[indice].append(motivo)

    aggiungi_motivo(dati["nome"].eq(""), "nome mancante")
    aggiungi_motivo(dati["cognome"].eq(""), "cognome mancante")
    aggiungi_motivo(
        ~dati["email"].str.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", na=False),
        "email mancante o non valida",
    )
    aggiungi_motivo(dati["reparto"].eq(""), "reparto mancante")
    aggiungi_motivo(
        reparti_normalizzati.ne("") & id_reparti.isna(),
        "reparto non presente o ambiguo nel database",
    )
    aggiungi_motivo(
        pd.Series([stipendio is None for stipendio in stipendi], index=dati.index),
        "stipendio mancante o non valido",
    )

    validi_iniziali = pd.Series(
        [not motivi for motivi in motivi_scarto],
        index=dati.index,
    )
    righe_normalizzate = pd.DataFrame({
        "nome": dati["nome"],
        "cognome": dati["cognome"],
        "email": dati["email"],
        "data_assunzione": date_assunzione,
        "reparto": reparti_normalizzati,
        "stipendio": stipendi,
    })

    indici_validi = validi_iniziali[validi_iniziali].index
    duplicati_esatti = righe_normalizzate.loc[indici_validi].duplicated(keep="first")
    indici_duplicati = duplicati_esatti[duplicati_esatti].index
    aggiungi_motivo(
        pd.Series(dati.index.isin(indici_duplicati), index=dati.index),
        "riga duplicata",
    )

    validi_dopo_dedup = pd.Series(
        [not motivi for motivi in motivi_scarto],
        index=dati.index,
    )
    indici_validi = validi_dopo_dedup[validi_dopo_dedup].index
    email_duplicate = dati.loc[indici_validi, "email"].duplicated(keep="first")
    aggiungi_motivo(
        pd.Series(
            dati.index.isin(email_duplicate[email_duplicate].index),
            index=dati.index,
        ),
        "email duplicata",
    )

    da_scartare = pd.Series([bool(motivi) for motivi in motivi_scarto], index=dati.index)
    righe_scartate = dati.loc[da_scartare].copy()
    righe_scartate.insert(0, "riga_csv", righe_scartate.index + 2)
    righe_scartate["motivo_scarto"] = [
        "; ".join(motivi_scarto[indice])
        for indice in righe_scartate.index
    ]

    indici_caricabili = da_scartare[~da_scartare].index
    dati_puliti = pd.DataFrame({
        "nome": dati.loc[indici_caricabili, "nome"].tolist(),
        "cognome": dati.loc[indici_caricabili, "cognome"].tolist(),
        "email": dati.loc[indici_caricabili, "email"].tolist(),
        "data_assunzione": [
            None if pd.isna(date_assunzione.loc[indice]) else date_assunzione.loc[indice]
            for indice in indici_caricabili
        ],
        "stipendio": [stipendi[indice] for indice in indici_caricabili],
        "id_dipartimento": [
            int(id_reparti.loc[indice])
            for indice in indici_caricabili
        ],
    })
    print("\n--- DataFrame pulito pronto per il caricamento ---")
    display(dati_puliti)

    date_non_valide = int((dati["data_assunzione"].ne("") & date_parse.isna()).sum())
    return dati_puliti, righe_scartate, date_non_valide


def load(dati_puliti, engine) :
    if dati_puliti.empty :
        raise ValueError("Non ci sono righe valide da caricare nel database.")

    dati_puliti.to_sql(
        TABELLA_STAGING,
        con=engine,
        if_exists="replace",
        index=False,
        dtype={
            "nome": String(100),
            "cognome": String(100),
            "email": String(150),
            "data_assunzione": Date(),
            "stipendio": Numeric(10, 2),
            "id_dipartimento": Integer(),
        },
    )

    query = text(
        f"""
        insert into dipendente
            (nome, cognome, email, data_assunzione, stipendio, id_dipartimento)
        select nome, cognome, email, data_assunzione, stipendio, id_dipartimento
        from {TABELLA_STAGING}
        on conflict (email) do nothing
        """
    )
    with engine.begin() as connessione :
        risultato = connessione.execute(query)
    return risultato.rowcount


def main() :
    dati_originali = extract()
    engine = create_engine(
        "postgresql+psycopg2://",
        creator=get_connessione,
        pool_pre_ping=True,
    )
    try :
        with engine.connect() as connessione :
            dipartimenti = pd.read_sql(
                text("select id, nome from dipartimento"),
                connessione,
            )

        dati_puliti, righe_scartate, date_non_valide = transform(
            dati_originali,
            dipartimenti,
        )
        righe_scartate.to_csv(FILE_SCARTI, index=False, encoding="utf-8")
        print(f"Righe lette: {len(dati_originali)}")
        print(f"Righe valide: {len(dati_puliti)}")
        print(f"Righe scartate: {len(righe_scartate)} ({FILE_SCARTI})")
        print(f"Date non valide impostate a NULL: {date_non_valide}")

        inseriti = load(dati_puliti, engine)
        print(f"Nuovi dipendenti inseriti in PostgreSQL: {inseriti}")
    finally :
        engine.dispose()


if __name__ == "__main__" :
    main()
