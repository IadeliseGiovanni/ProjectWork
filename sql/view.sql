-- Viste analitiche per il database gestionale.
-- Eseguire dopo aver creato e popolato dipartimento e dipendente.

-- 1. Numero dipendenti, stipendio medio e anzianita media per reparto.
-- Le date di assunzione mancanti sono escluse automaticamente dalla media.
CREATE OR REPLACE VIEW vw_analisi_reparti AS
SELECT
    dep.id AS id_reparto,
    dep.nome AS reparto,
    COUNT(d.id) AS numero_dipendenti,
    ROUND(AVG(d.stipendio), 2) AS stipendio_medio,
    ROUND(AVG((CURRENT_DATE - d.data_assunzione) / 365.25), 2)
        AS anzianita_media_anni
FROM dipartimento AS dep
LEFT JOIN dipendente AS d
    ON d.id_dipartimento = dep.id
GROUP BY dep.id, dep.nome;

-- 2. Numero di assunzioni per anno.
CREATE OR REPLACE VIEW vw_assunzioni_anno AS
SELECT
    EXTRACT(YEAR FROM data_assunzione)::int AS anno,
    COUNT(*) AS numero_assunzioni
FROM dipendente
WHERE data_assunzione IS NOT NULL
GROUP BY EXTRACT(YEAR FROM data_assunzione);

-- 3. Dipendenti con reparto, sede e fascia stipendio.
-- Le soglie 2000 e 3000 sono esempi e si possono adattare ai dati.
CREATE OR REPLACE VIEW vw_dipendenti_analitica AS
SELECT
    d.id,
    d.nome,
    d.cognome,
    d.stipendio,
    dep.nome AS reparto,
    dep.sede,
    CASE
        WHEN d.stipendio < 2000 THEN 'Bassa'
        WHEN d.stipendio < 3000 THEN 'Media'
        ELSE 'Alta'
    END AS fascia_stipendio
FROM dipendente AS d
JOIN dipartimento AS dep
    ON dep.id = d.id_dipartimento;

-- Esercizio con subquery: dipendenti con stipendio superiore alla media.
SELECT
    nome,
    cognome,
    stipendio
FROM dipendente
WHERE stipendio > (
    SELECT AVG(stipendio)
    FROM dipendente
)
ORDER BY stipendio DESC;

-- Verifica delle viste create.
SELECT * FROM vw_analisi_reparti ORDER BY reparto;
SELECT * FROM vw_assunzioni_anno ORDER BY anno;
SELECT * FROM vw_dipendenti_analitica ORDER BY reparto, cognome, nome;
