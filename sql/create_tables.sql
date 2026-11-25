CREATE TABLE IF NOT EXISTS dipartimento (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    sede VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS dipendente (
    id BIGSERIAL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    cognome VARCHAR(100) NOT NULL,
    email VARCHAR(150) UNIQUE,
    data_assunzione DATE,
    stipendio NUMERIC(10, 2) NOT NULL,
    id_dipartimento BIGINT NOT NULL,
    CONSTRAINT fk_dipendente_dipartimento
        FOREIGN KEY (id_dipartimento)
        REFERENCES dipartimento(id)
);

INSERT INTO dipartimento (nome, sede)
SELECT nome, sede
FROM (VALUES
    ('Amministrazione', 'Milano'),
    ('Marketing', 'Roma'),
    ('IT', 'Milano'),
    ('Risorse Umane', 'Torino'),
    ('Finance', 'Milano')
) AS dati(nome, sede)
WHERE NOT EXISTS (
    SELECT 1
    FROM dipartimento dep
    WHERE dep.nome = dati.nome
      AND dep.sede = dati.sede
);

INSERT INTO dipendente
    (nome, cognome, email, data_assunzione, stipendio, id_dipartimento)
VALUES
    ('Marco', 'Rossi', 'marco.rossi@example.it', '2020-03-15', 2100.00,
     (SELECT id FROM dipartimento WHERE nome = 'Amministrazione')),
    ('Giulia', 'Bianchi', 'giulia.bianchi@example.it', '2021-06-01', 2350.00,
     (SELECT id FROM dipartimento WHERE nome = 'Marketing')),
    ('Luca', 'Ferretti', 'luca.ferretti@example.it', '2020-01-20', 2800.00,
     (SELECT id FROM dipartimento WHERE nome = 'IT')),
    ('Sara', 'Conti', 'sara.conti@example.it', '2019-09-10', 2250.00,
     (SELECT id FROM dipartimento WHERE nome = 'Risorse Umane')),
    ('Davide', 'Rinaldi', 'davide.rinaldi@example.it', '2020-11-05', 2600.00,
     (SELECT id FROM dipartimento WHERE nome = 'IT')),
    ('Elena', 'Romano', 'elena.romano@example.it', '2022-02-14', 2450.00,
     (SELECT id FROM dipartimento WHERE nome = 'Marketing'))
ON CONFLICT (email) DO NOTHING;
