-- Relational source: product reference, read by the ETL.
-- It maps the spelling used in each CSV file to a clean name.
-- Kept in its own schema because it is a source, not part of the warehouse.

CREATE SCHEMA IF NOT EXISTS source;

CREATE TABLE IF NOT EXISTS source.products (
    raw_name     varchar(50) PRIMARY KEY,   -- name in the CSV, spaces trimmed
    product_name varchar(50) NOT NULL UNIQUE,
    category     varchar(20) NOT NULL,
    unit         varchar(10) NOT NULL DEFAULT 'kg'
);

INSERT INTO source.products (raw_name, product_name, category) VALUES
    ('piment piquant', 'Piment piquant',  'vegetable'),
    ('piment doux',    'Piment doux',     'vegetable'),
    ('oignon',         'Oignon',          'vegetable'),
    ('pomme de terre', 'Pomme de terre',  'vegetable'),
    ('pommes',         'Pomme',           'fruit'),
    ('thomson',        'Orange Thomson',  'fruit'),
    ('maltaise',       'Orange maltaise', 'fruit'),
    ('clémentine',     'Clémentine',      'fruit'),
    ('sardine',        'Sardine',         'fish'),
    ('saurel',         'Saurel',          'fish'),
    ('Nazali',         'Nazali',          'fish'),
    ('Gazel',          'Gazel',           'fish'),
    ('agneau',         'Agneau',          'meat'),
    ('escaloppe',      'Escalope',        'meat'),
    ('poulet (pac)',   'Poulet (PAC)',    'meat'),
    ('bœuf avec os',   'Bœuf avec os',    'meat'),
    ('bœuf sans os',   'Bœuf sans os',    'meat'),
    ('ovin reforme',   'Ovin de réforme', 'meat')
ON CONFLICT (raw_name) DO NOTHING;
