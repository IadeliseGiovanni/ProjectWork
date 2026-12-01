import unittest

from src.assistente_sql import QueryNonValida, valida_query


class ValidaQueryTests(unittest.TestCase):
    def test_accetta_select_sulle_tabelle_del_progetto(self):
        query = (
            "SELECT dep.nome, COUNT(d.id) "
            "FROM dipartimento AS dep "
            "LEFT JOIN dipendente AS d ON d.id_dipartimento = dep.id "
            "GROUP BY dep.nome"
        )
        self.assertEqual(valida_query(query), query)

    def test_rifiuta_istruzioni_di_scrittura(self):
        for query in (
            "DELETE FROM dipendente",
            "UPDATE dipendente SET stipendio = 0",
            "DROP TABLE dipendente",
            "SELECT 1; DELETE FROM dipendente",
        ):
            with self.subTest(query=query):
                with self.assertRaises(QueryNonValida):
                    valida_query(query)

    def test_rifiuta_relazioni_e_funzioni_non_autorizzate(self):
        for query in (
            "SELECT * FROM pg_catalog.pg_roles",
            "SELECT pg_sleep(10)",
        ):
            with self.subTest(query=query):
                with self.assertRaises(QueryNonValida):
                    valida_query(query)

    def test_rifiuta_cte_e_select_into(self):
        for query in (
            "WITH dati AS (SELECT 1) SELECT * FROM dati",
            "SELECT * INTO nuova_tabella FROM dipendente",
        ):
            with self.subTest(query=query):
                with self.assertRaises(QueryNonValida):
                    valida_query(query)


if __name__ == "__main__":
    unittest.main()
