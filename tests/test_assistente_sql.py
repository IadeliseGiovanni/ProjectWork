import os
import unittest
from unittest.mock import patch

from src.assistente_sql import QueryNonValida, crea_client_ai, valida_query
from configurazione import ConfigurazioneAI, carica_configurazione_ai


class ConfigurazioneAITests(unittest.TestCase):
    def test_openai_rimane_il_provider_predefinito(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-openai-key"}, clear=True):
            configurazione = carica_configurazione_ai()

        self.assertEqual(configurazione.provider, "openai")
        self.assertEqual(configurazione.model, "gpt-4o-mini")
        self.assertIsNone(configurazione.base_url)

    def test_groq_usa_modello_e_base_url_predefiniti(self):
        with patch.dict(
            os.environ,
            {"AI_PROVIDER": "groq", "GROQ_API_KEY": "test-groq-key"},
            clear=True,
        ):
            configurazione = carica_configurazione_ai()

        self.assertEqual(configurazione.provider, "groq")
        self.assertEqual(configurazione.model, "openai/gpt-oss-20b")
        self.assertEqual(
            configurazione.base_url,
            "https://api.groq.com/openai/v1",
        )

    def test_provider_selezionato_richiede_la_sua_chiave(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "groq"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "GROQ_API_KEY"):
                carica_configurazione_ai()

    @patch("src.assistente_sql.OpenAI")
    def test_client_groq_usa_base_url_compatibile(self, client_openai):
        configurazione = ConfigurazioneAI(
            provider="groq",
            api_key="test-groq-key",
            model="openai/gpt-oss-20b",
            base_url="https://api.groq.com/openai/v1",
        )

        crea_client_ai(configurazione)

        client_openai.assert_called_once_with(
            api_key="test-groq-key",
            base_url="https://api.groq.com/openai/v1",
        )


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
