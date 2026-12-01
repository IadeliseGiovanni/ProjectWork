import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

import pandas as pd


ROOT_PROGETTO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_PROGETTO / "src"))

from etl import transform


def riga_dipendente(email, nome, data_assunzione="2020-01-15"):
    return {
        "nome": nome,
        "cognome": "Verdi",
        "email": email,
        "data_assunzione": data_assunzione,
        "stipendio": "2500.00",
        "reparto": "IT",
        "id_reparto": "101",
    }


class ControlliQualitaEtlTests(unittest.TestCase):
    def test_scarto_email_duplicata_con_dati_diversi(self):
        dati = pd.DataFrame([
            riga_dipendente("persona@example.it", "Anna"),
            riga_dipendente("persona@example.it", "Anna Maria"),
        ])

        puliti, scartati = transform(dati)

        self.assertEqual(len(puliti), 1)
        self.assertEqual(len(scartati), 1)
        self.assertIn("email duplicata nel file", scartati.iloc[0]["motivo_scarto"])

    def test_scarto_data_di_assunzione_futura(self):
        data_futura = (date.today() + timedelta(days=1)).isoformat()
        dati = pd.DataFrame([
            riga_dipendente("futuro@example.it", "Luca", data_futura),
        ])

        puliti, scartati = transform(dati)

        self.assertTrue(puliti.empty)
        self.assertEqual(len(scartati), 1)
        self.assertIn("data assunzione futura", scartati.iloc[0]["motivo_scarto"])


if __name__ == "__main__":
    unittest.main()
