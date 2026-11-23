import csv
import os
import psycopg2
from psycopg2 import Error


FILE_CSV = "dipendenti.csv"
CAMPI_CSV = ["nome" , "cognome" , "reparto" , "stipendio"]


def get_connessione() :
    return psycopg2.connect(
        host="localhost" ,
        database="academy" ,
        user="postgres" ,
        password="postgres" ,
        port="5432" ,
    )


# --- PARTE CSV / MEMORIA ---

def carica_dipendenti_csv(percorso_file=FILE_CSV) :
    dipendenti = []
    try :
        if not os.path.exists(percorso_file) :
            return []

        with open(percorso_file , mode="r" , newline="" , encoding="utf-8") as file_csv :
            lettore = csv.DictReader(file_csv)
            for riga in lettore :
                try :
                    stipendio_val = float(riga["stipendio"])
                except (ValueError , TypeError , KeyError) :
                    stipendio_val = 0.0

                dipendenti.append({
                    "nome": riga.get("nome" , "").strip() ,
                    "cognome": riga.get("cognome" , "").strip() ,
                    "reparto": riga.get("reparto" , "").strip() ,
                    "stipendio": stipendio_val ,
                })
    except (OSError , csv.Error) as e :
        print(f"Errore durante la lettura del CSV ({e}). Avvio con lista vuota.")
        return []

    return dipendenti


def salva_dipendenti_csv(dipendenti , percorso_file=FILE_CSV) :
    try :
        with open(percorso_file , mode="w" , newline="" , encoding="utf-8") as file_csv :
            scrittore = csv.DictWriter(file_csv , fieldnames=CAMPI_CSV)
            scrittore.writeheader()
            scrittore.writerows(dipendenti)
    except (OSError , csv.Error) as e :
        print(f"Errore durante il salvataggio del CSV: {e}")


def stampa_scheda_dipendente(dipendente) :
    print("\n--- SCHEDA RIEPILOGATIVA DIPENDENTE ---")
    print(f"Nome:     {dipendente['nome']}")
    print(f"Cognome:  {dipendente['cognome']}")
    print(f"Reparto:  {dipendente['reparto']}")
    print(f"Stipendio:{dipendente['stipendio']:.2f} EUR")


def aggiungi_dipendente_locale(dipendenti) :
    try :
        nome = input("Nome: ").strip()
        cognome = input("Cognome: ").strip()
        reparto = input("Reparto: ").strip()
        stipendio = float(input("Stipendio (es. 2000.00): ").strip().replace("," , "."))

        if not nome or not cognome or not reparto :
            print("Nome, cognome e reparto sono obbligatori.")
            return

        nuovo = {
            "nome": nome ,
            "cognome": cognome ,
            "reparto": reparto ,
            "stipendio": stipendio ,
        }
        dipendenti.append(nuovo)
        salva_dipendenti_csv(dipendenti)
        stampa_scheda_dipendente(nuovo)
        print("Dipendente aggiunto e salvato in 'dipendenti.csv'.")

    except ValueError :
        print("Errore: inserisci un valore numerico valido per lo stipendio.")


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
        print("\nNessun dipendente presente in memoria/CSV.")
        return

    ordinati = sorted(
        dipendenti ,
        key=lambda d : (d["reparto"].lower() , d["cognome"].lower() , d["nome"].lower()) ,
    )
    print("\n--- ELENCO DIPENDENTI ORDINATO PER REPARTO (CSV / MEMORIA) ---")
    for d in ordinati :
        print(
            f"Reparto: {d['reparto']} | {d['nome']} {d['cognome']} | "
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


def inserisci_dipendente_db() :
    connessione = None
    cursore = None
    try :
        nome = input("Nome: ").strip()
        cognome = input("Cognome: ").strip()
        email = input("Email: ").strip()
        data_ass = input("Data assunzione (YYYY-MM-DD o vuoto): ").strip()
        data_ass = data_ass if data_ass else None
        stipendio = float(input("Stipendio: ").strip().replace("," , "."))
        id_dip = int(input("ID Dipartimento: ").strip())

        connessione = get_connessione()
        cursore = connessione.cursor()

        query = """
            insert into dipendente (nome , cognome , email , data_assunzione , stipendio , id_dipartimento)
            values (%s , %s , %s , %s , %s , %s)
            returning id ;
        """
        cursore.execute(query , (nome , cognome , email , data_ass , stipendio , id_dip))
        nuovo_id = cursore.fetchone()[0]
        connessione.commit()
        print(f"\nDipendente inserito su PostgreSQL con ID {nuovo_id} (COMMIT eseguito).")

    except ValueError :
        print("Errore: stipendio o ID dipartimento non validi.")
    except Error as e :
        if connessione :
            connessione.rollback()
        print(f"Errore DB (ROLLBACK eseguito): {e}")
    finally :
        if cursore :
            cursore.close()
        if connessione :
            connessione.close()


def aggiorna_stipendio_assunti_2020_db() :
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
            where extract(year from data_assunzione) = %s ;
        """
        cursore.execute(query , (moltiplicatore , 2020))
        righe = cursore.rowcount
        connessione.commit()
        print(f"\nStipendi aggiornati (+{percentuale}%). Righe modificate (assunti 2020): {righe}")

    except ValueError :
        print("Errore: percentuale non valida.")
    except Error as e :
        if connessione :
            connessione.rollback()
        print(f"Errore DB (ROLLBACK eseguito): {e}")
    finally :
        if cursore :
            cursore.close()
        if connessione :
            connessione.close()


def menu() :
    dipendenti = carica_dipendenti_csv()

    while True :
        print("\n=== PROJECT WORK - GESTIONALE AZIENDALE ===")
        print("[CSV / MEMORIA]")
        print("1. Aggiungi dipendente (e salva su CSV)")
        print("2. Cerca dipendente per cognome (CSV)")
        print("3. Mostra dipendenti ordinati per reparto (CSV)")
        print("[POSTGRESQL]")
        print("4. Mostra tutti i dipendenti con reparto e sede (DB)")
        print("5. Cerca dipendenti per reparto o sede con JOIN + %s (DB)")
        print("6. Calcola media stipendi per reparto (DB)")
        print("7. Inserisci nuovo dipendente su DB (COMMIT)")
        print("8. Aumenta stipendio dipendenti assunti nel 2020 (COMMIT)")
        print("0. Esci")

        scelta = input("\nScegli un'opzione: ").strip()

        if scelta == "1" :
            aggiungi_dipendente_locale(dipendenti)
        elif scelta == "2" :
            cerca_dipendente_cognome(dipendenti)
        elif scelta == "3" :
            mostra_dipendenti_ordinati_reparto(dipendenti)
        elif scelta == "4" :
            mostra_dipendenti_db()
        elif scelta == "5" :
            cerca_join_reparto_o_sede_db()
        elif scelta == "6" :
            media_stipendi_per_reparto_db()
        elif scelta == "7" :
            inserisci_dipendente_db()
        elif scelta == "8" :
            aggiorna_stipendio_assunti_2020_db()
        elif scelta == "0" :
            print("Uscita dal Project Work.")
            break
        else :
            print("Scelta non valida, riprova.")


if __name__ == "__main__" :
    menu()