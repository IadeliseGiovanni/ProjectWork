-- Eseguire una sola volta come amministratore del database academy.
-- Impostare la password separatamente con: \password dipendenti_readonly
CREATE ROLE dipendenti_readonly LOGIN NOINHERIT;

GRANT CONNECT ON DATABASE academy TO dipendenti_readonly;
GRANT USAGE ON SCHEMA public TO dipendenti_readonly;
GRANT SELECT ON TABLE dipendente, dipartimento TO dipendenti_readonly;
GRANT SELECT ON TABLE
    vw_analisi_reparti,
    vw_assunzioni_anno,
    vw_dipendenti_analitica
TO dipendenti_readonly;

ALTER ROLE dipendenti_readonly SET default_transaction_read_only = on;
