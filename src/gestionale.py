import csv
import os
import tempfile
import psycopg2
from psycopg2 import Error
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

from configurazione import carica_impostazioni, credenziali_database


ROOT_PROGETTO = Path(__file__).resolve().parents[1]
FILE_CSV = str(ROOT_PROGETTO / "data" / "dipendenti.csv")
CAMPI_CSV = ["id", "nome", "cognome", "email", "data_assunzione", "reparto", "stipendio"]


def get_connessione() :
    impostazioni = carica_impostazioni()
    return psycopg2.connect(**credenziali_database(impostazioni))


# --- PARTE CSV / MEMORIA ---

def carica_dipendenti_csv(percorso_file=FILE_CSV) :
    dipendenti = []
    if not os.path.exists(percorso_file) :
        return dipendenti

    with open(percorso_file , mode="r" , newline="" , encoding="utf-8") as file_csv :
        lettore = csv.DictReader(file_csv)
        for numero_riga, riga in enumerate(lettore, start=2) :
            id_txt = (riga.get("id") or "").strip()
            if id_txt :
                try :
                    id_dipendente = int(id_txt)
                except ValueError as e :
                    raise ValueError(
                        f"ID non valido nel CSV alla riga {numero_riga}: {id_txt}"
                    ) from e
            else :
                id_dipendente = None

            try :
                stipendio_val = float(riga["stipendio"])
            except (ValueError, TypeError, KeyError) as e :
                raise ValueError(
                    f"Stipendio non valido nel CSV alla riga {numero_riga}."
                ) from e

            dipendenti.append({
                "id": id_dipendente,
                "nome": (riga.get("nome") or "").strip(),
                "cognome": (riga.get("cognome") or "").strip(),
                "email": (riga.get("email") or "").strip(),
                "data_assunzione": (riga.get("data_assunzione") or "").strip(),
                "reparto": (riga.get("reparto") or "").strip(),
                "stipendio": stipendio_val,
            })

    return dipendenti


def salva_dipendenti_csv(dipendenti , percorso_file=FILE_CSV) :
    percorso_assoluto = os.path.abspath(percorso_file)
    cartella = os.path.dirname(percorso_assoluto)
    percorso_temporaneo = None
    try :
        with tempfile.NamedTemporaryFile(
            mode="w",
            newline="",
            encoding="utf-8",
            dir=cartella,
            delete=False,
        ) as file_csv :
            percorso_temporaneo = file_csv.name
            scrittore = csv.DictWriter(file_csv , fieldnames=CAMPI_CSV)
            scrittore.writeheader()
            scrittore.writerows(dipendenti)
        os.replace(percorso_temporaneo, percorso_assoluto)
    except (OSError, csv.Error) :
        if percorso_temporaneo and os.path.exists(percorso_temporaneo) :
            os.remove(percorso_temporaneo)
        raise


def _id_dipartimento(cursore, nome_reparto) :
    cursore.execute(
        "select id from dipartimento where lower(nome) = lower(%s) order by id limit 1",
        (nome_reparto,),
    )
    risultato = cursore.fetchone()
    if not risultato :
        raise ValueError(f"Il reparto '{nome_reparto}' non esiste nel database.")
    return risultato[0]


def _salva_csv_e_conferma(connessione, dipendenti, nuova_lista) :
    try :
        salva_dipendenti_csv(nuova_lista)
        connessione.commit()
    except (Error, OSError, csv.Error) :
        connessione.rollback()
        try :
            salva_dipendenti_csv(dipendenti)
        except (OSError, csv.Error) as errore_csv :
            print(f"Attenzione: impossibile ripristinare il CSV ({errore_csv}).")
        raise
    dipendenti[:] = nuova_lista


def sincronizza_csv_e_database() :
    dipendenti_csv = carica_dipendenti_csv()
    connessione = None
    cursore = None
    try :
        connessione = get_connessione()
        cursore = connessione.cursor()

        cursore.execute("select count(*) from dipendente")
        if cursore.fetchone()[0] == 0 :
            for dipendente in dipendenti_csv :
                id_reparto = _id_dipartimento(cursore, dipendente["reparto"])
                cursore.execute(
                    """
                    insert into dipendente
                        (nome, cognome, email, data_assunzione, stipendio, id_dipartimento)
                    values (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        dipendente["nome"],
                        dipendente["cognome"],
                        dipendente["email"] or None,
                        dipendente["data_assunzione"] or None,
                        dipendente["stipendio"],
                        id_reparto,
                    ),
                )
            connessione.commit()

        cursore.execute(
            """
            select d.id, d.nome, d.cognome, d.email, d.data_assunzione,
                   d.stipendio, dep.nome
            from dipendente d
            inner join dipartimento dep on d.id_dipartimento = dep.id
            order by dep.nome, d.cognome, d.nome
            """
        )
        dipendenti = [
            {
                "id": riga[0],
                "nome": riga[1],
                "cognome": riga[2],
                "email": riga[3] or "",
                "data_assunzione": riga[4].isoformat() if riga[4] else "",
                "stipendio": float(riga[5]),
                "reparto": riga[6],
            }
            for riga in cursore.fetchall()
        ]
        salva_dipendenti_csv(dipendenti)
        return dipendenti
    except (Error, OSError, csv.Error, ValueError) :
        if connessione :
            connessione.rollback()
        raise
    finally :
        if cursore :
            cursore.close()
        if connessione :
            connessione.close()


def stampa_scheda_dipendente(dipendente) :
    print("\n--- SCHEDA RIEPILOGATIVA DIPENDENTE ---")
    if dipendente.get("id") is not None :
        print(f"ID:       {dipendente['id']}")
    print(f"Nome:     {dipendente['nome']}")
    print(f"Cognome:  {dipendente['cognome']}")
    print(f"Reparto:  {dipendente['reparto']}")
    print(f"Stipendio:{dipendente['stipendio']:.2f} EUR")
    if dipendente.get("email") :
        print(f"Email:    {dipendente['email']}")


def aggiungi_dipendente(dipendenti) :
    connessione = None
    cursore = None
    try :
        nome = input("Nome: ").strip()
        cognome = input("Cognome: ").strip()
        email = input("Email (facoltativa): ").strip()
        data_assunzione = input("Data assunzione (YYYY-MM-DD, facoltativa): ").strip()
        reparto = input("Reparto: ").strip()
        stipendio = float(input("Stipendio (es. 2000.00): ").strip().replace("," , "."))

        if not nome or not cognome or not reparto :
            print("Nome, cognome e reparto sono obbligatori.")
            return

        connessione = get_connessione()
        cursore = connessione.cursor()
        id_reparto = _id_dipartimento(cursore, reparto)
        cursore.execute(
            """
            insert into dipendente
                (nome, cognome, email, data_assunzione, stipendio, id_dipartimento)
            values (%s, %s, %s, %s, %s, %s)
            returning id
            """,
            (
                nome,
                cognome,
                email or None,
                data_assunzione or None,
                stipendio,
                id_reparto,
            ),
        )
        nuovo = {
            "id": cursore.fetchone()[0],
            "nome": nome,
            "cognome": cognome,
            "email": email,
            "data_assunzione": data_assunzione,
            "reparto": reparto,
            "stipendio": stipendio,
        }
        _salva_csv_e_conferma(connessione, dipendenti, dipendenti + [nuovo])
        stampa_scheda_dipendente(nuovo)
        print("Dipendente aggiunto in PostgreSQL e sincronizzato in 'dipendenti.csv'.")

    except ValueError as e :
        if connessione :
            connessione.rollback()
        print(f"Errore nei dati inseriti: {e}")
    except (Error, OSError, csv.Error) as e :
        if connessione :
            connessione.rollback()
        print(f"Errore durante l'aggiunta e la sincronizzazione: {e}")
    finally :
        if cursore :
            cursore.close()
        if connessione :
            connessione.close()


def modifica_dipendente(dipendenti) :
    if not dipendenti :
        print("\nNessun dipendente da modificare.")
        return

    mostra_dipendenti_ordinati_reparto(dipendenti)
    connessione = None
    cursore = None
    try :
        id_cercato = int(input("\nID del dipendente da modificare: ").strip())
        indice = next(
            (i for i, d in enumerate(dipendenti) if d["id"] == id_cercato),
            None,
        )
        if indice is None :
            print(f"Nessun dipendente trovato con ID {id_cercato}.")
            return

        corrente = dipendenti[indice]
        print("Lascia vuoto un campo per mantenere il valore attuale.")
        nome = input(f"Nome [{corrente['nome']}]: ").strip() or corrente["nome"]
        cognome = input(f"Cognome [{corrente['cognome']}]: ").strip() or corrente["cognome"]
        email = input(f"Email [{corrente['email']}]: ").strip() or corrente["email"]
        data_assunzione = (
            input(f"Data assunzione [{corrente['data_assunzione']}]: ").strip()
            or corrente["data_assunzione"]
        )
        reparto = input(f"Reparto [{corrente['reparto']}]: ").strip() or corrente["reparto"]
        stipendio_txt = input(f"Stipendio [{corrente['stipendio']:.2f}]: ").strip()
        stipendio = (
            float(stipendio_txt.replace(",", "."))
            if stipendio_txt
            else corrente["stipendio"]
        )

        connessione = get_connessione()
        cursore = connessione.cursor()
        id_reparto = _id_dipartimento(cursore, reparto)
        cursore.execute(
            """
            update dipendente
            set nome = %s, cognome = %s, email = %s, data_assunzione = %s,
                stipendio = %s, id_dipartimento = %s
            where id = %s
            """,
            (
                nome,
                cognome,
                email or None,
                data_assunzione or None,
                stipendio,
                id_reparto,
                id_cercato,
            ),
        )
        if cursore.rowcount != 1 :
            raise ValueError(f"Il dipendente con ID {id_cercato} non è stato aggiornato.")

        aggiornato = {
            **corrente,
            "nome": nome,
            "cognome": cognome,
            "email": email,
            "data_assunzione": data_assunzione,
            "reparto": reparto,
            "stipendio": stipendio,
        }
        nuova_lista = list(dipendenti)
        nuova_lista[indice] = aggiornato
        _salva_csv_e_conferma(connessione, dipendenti, nuova_lista)
        stampa_scheda_dipendente(aggiornato)
        print("Dipendente modificato in PostgreSQL e sincronizzato in 'dipendenti.csv'.")

    except ValueError as e :
        if connessione :
            connessione.rollback()
        print(f"Errore nei dati inseriti: {e}")
    except (Error, OSError, csv.Error) as e :
        if connessione :
            connessione.rollback()
        print(f"Errore durante la modifica e la sincronizzazione: {e}")
    finally :
        if cursore :
            cursore.close()
        if connessione :
            connessione.close()


def cerca_dipendente_cognome(dipendenti) :
    cognome_cercato = input("Inserisci il cognome da cercare: ").strip().lower()
    trovati = [d for d in dipendenti if d["cognome"].lower() == cognome_cercato]

    if not trovati :
        print(f"Nessun dipendente trovato con cognome '{cognome_cercato}'.")
        return

    for d in trovati :
        stampa_scheda_dipendente(d)


def mostra_dipendenti_ordinati_reparto(dipendenti) :
    if not dipendenti :
        print("\nNessun dipendente presente nel database/CSV.")
        return

    ordinati = sorted(
        dipendenti ,
        key=lambda d : (d["reparto"].lower() , d["cognome"].lower() , d["nome"].lower()) ,
    )
    print("\n--- ELENCO DIPENDENTI (POSTGRESQL + CSV SINCRONIZZATO) ---")
    for d in ordinati :
        print(
            f"ID: {d['id']} | Reparto: {d['reparto']} | {d['nome']} {d['cognome']} | "
            f"Stipendio: {d['stipendio']:.2f} EUR"
        )


# --- PARTE POSTGRESQL (PUNTI 11 - 14) ---

def cerca_join_reparto_o_sede_db() :
    valore = input("Inserisci nome reparto o sede: ").strip()
    connessione = None
    cursore = None
    try :
        connessione = get_connessione()
        cursore = connessione.cursor()

        query = """
            select d.id , d.nome , d.cognome , d.stipendio ,
                   dep.nome as reparto , dep.sede
            from dipendente d
            inner join dipartimento dep on d.id_dipartimento = dep.id
            where dep.nome ilike %s or dep.sede ilike %s
            order by dep.nome asc , d.cognome asc , d.nome asc ;
        """
        parametro = (f"%{valore}%" , f"%{valore}%")
        cursore.execute(query , parametro)
        righe = cursore.fetchall()

        if not righe :
            print(f"\nNessun dipendente trovato per reparto o sede '{valore}'.")
            return

        print("\n--- RISULTATI JOIN DIPENDENTE + DIPARTIMENTO ---")
        for r in righe :
            print(
                f"ID: {r[0]} | {r[1]} {r[2]} | Stipendio: {r[3]} | "
                f"Reparto: {r[4]} | Sede: {r[5]}"
            )

    except Error as e :
        print(f"Errore durante la query JOIN su PostgreSQL: {e}")
    finally :
        if cursore :
            cursore.close()
        if connessione :
            connessione.close()


def mostra_dipendenti_db() :
    connessione = None
    cursore = None
    try :
        connessione = get_connessione()
        cursore = connessione.cursor()

        query = """
            select d.id , d.nome , d.cognome , d.email , d.data_assunzione , d.stipendio ,
                   dep.nome as reparto , dep.sede
            from dipendente d
            inner join dipartimento dep on d.id_dipartimento = dep.id
            order by dep.nome asc , d.cognome asc , d.nome asc ;
        """
        cursore.execute(query)
        righe = cursore.fetchall()

        if not righe :
            print("\nNessun dipendente presente nel database.")
            return

        print("\n--- ELENCO DIPENDENTI E DIPARTIMENTI (POSTGRESQL) ---")
        for r in righe :
            print(
                f"ID: {r[0]} | {r[1]} {r[2]} | Email: {r[3]} | "
                f"Assunzione: {r[4]} | Stipendio: {r[5]} | Reparto: {r[6]} ({r[7]})"
            )

    except Error as e :
        print(f"Errore durante la lettura dal DB: {e}")
    finally :
        if cursore :
            cursore.close()
        if connessione :
            connessione.close()


def media_stipendi_per_reparto_db() :
    nome_reparto = input("Inserisci il nome del reparto: ").strip()
    connessione = None
    cursore = None
    try :
        connessione = get_connessione()
        cursore = connessione.cursor()

        query = """
            select dep.nome , dep.sede , count(d.id) as num_dipendenti ,
                   round(avg(d.stipendio) , 2) as media_stipendio
            from dipartimento dep
            left join dipendente d on dep.id = d.id_dipartimento
            where dep.nome ilike %s
            group by dep.id , dep.nome , dep.sede ;
        """
        cursore.execute(query , (f"%{nome_reparto}%" ,))
        risultati = cursore.fetchall()

        if not risultati :
            print(f"\nNessun reparto trovato per '{nome_reparto}'.")
            return

        print("\n--- MEDIA STIPENDI PER REPARTO ---")
        for nome_dep , sede , num_dip , media in risultati :
            media_txt = f"{media} EUR" if media is not None else "Nessun dipendente"
            print(f"Reparto: {nome_dep} ({sede}) | Dipendenti: {num_dip} | Media: {media_txt}")

    except Error as e :
        print(f"Errore durante il calcolo della media: {e}")
    finally :
        if cursore :
            cursore.close()
        if connessione :
            connessione.close()


def aggiorna_stipendio_assunti_2020_db(dipendenti) :
    connessione = None
    cursore = None
    try :
        perc_txt = input("Percentuale aumento (invio per 5%): ").strip().replace("," , ".")
        percentuale = float(perc_txt) if perc_txt else 5.0
        moltiplicatore = 1 + (percentuale / 100.0)

        connessione = get_connessione()
        cursore = connessione.cursor()

        query = """
            update dipendente
            set stipendio = round(stipendio * %s , 2)
            where extract(year from data_assunzione) = %s
            returning id, stipendio ;
        """
        cursore.execute(query , (moltiplicatore , 2020))
        aggiornamenti = cursore.fetchall()
        nuova_lista = list(dipendenti)
        indici = {d["id"]: i for i, d in enumerate(nuova_lista)}
        for id_dipendente, stipendio in aggiornamenti :
            indice = indici.get(id_dipendente)
            if indice is not None :
                nuova_lista[indice] = {
                    **nuova_lista[indice],
                    "stipendio": float(stipendio),
                }
        _salva_csv_e_conferma(connessione, dipendenti, nuova_lista)
        print(
            f"\nStipendi aggiornati (+{percentuale}%). "
            f"Righe modificate (assunti 2020): {len(aggiornamenti)}"
        )

    except ValueError as e :
        if connessione :
            connessione.rollback()
        print(f"Errore: percentuale non valida ({e}).")
    except (Error, OSError, csv.Error) as e :
        if connessione :
            connessione.rollback()
        print(f"Errore durante l'aggiornamento e la sincronizzazione: {e}")
    finally :
        if cursore :
            cursore.close()
        if connessione :
            connessione.close()


def menu() :
    try :
        dipendenti = sincronizza_csv_e_database()
    except (Error, OSError, csv.Error, ValueError, RuntimeError) as e :
        print(f"Errore durante la sincronizzazione iniziale CSV/PostgreSQL: {e}")
        return

    while True :
        print("\n=== PROJECT WORK - GESTIONALE AZIENDALE ===")
        print("[GESTIONE UNIFICATA - POSTGRESQL + CSV]")
        print("1. Aggiungi dipendente (database e CSV)")
        print("2. Cerca dipendente per cognome")
        print("3. Mostra dipendenti ordinati per reparto")
        print("4. Modifica dipendente per ID (database e CSV)")
        print("[ANALISI POSTGRESQL]")
        print("5. Mostra tutti i dipendenti con reparto e sede")
        print("6. Cerca dipendenti per reparto o sede con JOIN")
        print("7. Calcola media stipendi per reparto")
        print("8. Aumenta stipendio dipendenti assunti nel 2020 (aggiorna anche il CSV)")
        print("9. Esegui pipeline ETL sui nuovi dipendenti")
        print("0. Esci")

        scelta = input("\nScegli un'opzione: ").strip()

        if scelta == "1" :
            aggiungi_dipendente(dipendenti)
        elif scelta == "2" :
            cerca_dipendente_cognome(dipendenti)
        elif scelta == "3" :
            mostra_dipendenti_ordinati_reparto(dipendenti)
        elif scelta == "4" :
            modifica_dipendente(dipendenti)
        elif scelta == "5" :
            mostra_dipendenti_db()
        elif scelta == "6" :
            cerca_join_reparto_o_sede_db()
        elif scelta == "7" :
            media_stipendi_per_reparto_db()
        elif scelta == "8" :
            aggiorna_stipendio_assunti_2020_db(dipendenti)
        elif scelta == "9" :
            try :
                from etl import esegui_pipeline

                esegui_pipeline()
                dipendenti[:] = sincronizza_csv_e_database()
            except (
                Error,
                OSError,
                csv.Error,
                ValueError,
                RuntimeError,
                SQLAlchemyError,
            ) as e :
                print(f"Errore durante la pipeline ETL: {e}")
        elif scelta == "0" :
            print("Uscita dal Project Work.")
            break
        else :
            print("Scelta non valida, riprova.")


if __name__ == "__main__" :
    menu()