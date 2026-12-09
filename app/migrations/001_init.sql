CREATE TABLE IF NOT EXISTS ships (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    ship_class TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('FMC', 'PMC', 'NMC')),
    readiness INTEGER NOT NULL CHECK (readiness BETWEEN 0 AND 100)
);
CREATE TABLE IF NOT EXISTS shortages (
    id SERIAL PRIMARY KEY,
    ship TEXT NOT NULL REFERENCES ships(name),
    part TEXT NOT NULL,
    system TEXT NOT NULL,
    days_open INTEGER NOT NULL
);
