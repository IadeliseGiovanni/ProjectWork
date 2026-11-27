from gestionale import menu
import sys
import os
import csv

def main() :
    while True:
        try:
            menu()
            break  # Exit the loop if menu() is successful
        except Exception as e:
            print(f"Si è verificato un errore: {e}")
            scelta = input("Vuoi riprovare? (s/n): ")
            if scelta.lower() != 's':
                print("Uscita dal programma.")
                sys.exit(1)

if __name__ == "__main__" :
    main()

def leggi_csv(percorso_file):
    """Legge un file CSV e restituisce i dati come lista di dizionari."""
    if not os.path.isfile(percorso_file):
        raise FileNotFoundError(f"Il file {percorso_file} non esiste.")

    with open(percorso_file, mode='r', newline='', encoding='utf-8') as file_csv:
        lettore_csv = csv.DictReader(file_csv)
        return [riga for riga in lettore_csv]

def scrivi_csv(percorso_file, dati):
    """Scrive i dati su un file CSV."""
    if not dati:
        raise ValueError("I dati da scrivere sono vuoti.")

    with open(percorso_file, mode='w', newline='', encoding='utf-8') as file_csv:
        campi = dati[0].keys()
        scrittore_csv = csv.DictWriter(file_csv, fieldnames=campi)

        scrittore_csv.writeheader()
        for riga in dati:
            scrittore_csv.writerow(riga)
