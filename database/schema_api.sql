-- Tables propres a l'API. Le schema de la banque (schema.sql) ne change pas.

CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('auteur', 'enseignant', 'admin')),
    password_hash TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at REAL NOT NULL
);

-- Seule l'empreinte SHA-256 du jeton est conservee.
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(user_id),
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL
);

-- Cles propres a l'installation, creees au premier lancement.
CREATE TABLE IF NOT EXISTS cles (
    nom TEXT PRIMARY KEY,
    valeur TEXT NOT NULL
);

-- Identifiant tente, sous forme d'empreinte HMAC : un mot de passe
-- saisi par erreur dans le champ identifiant n'est pas conserve.
CREATE TABLE IF NOT EXISTS login_failures (
    username TEXT NOT NULL,
    at REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_login_failures
    ON login_failures (username, at);

CREATE TABLE IF NOT EXISTS audit_log (
    entry_id INTEGER PRIMARY KEY AUTOINCREMENT,
    at REAL NOT NULL,
    user_id TEXT,
    action TEXT NOT NULL,
    target TEXT,
    details_json TEXT NOT NULL DEFAULT '{}'
);

-- Texte extrait d'un support importe, par section (page ou diapositive).
CREATE TABLE IF NOT EXISTS document_extractions (
    document_id TEXT PRIMARY KEY REFERENCES documents(document_id),
    sections_json TEXT NOT NULL
);
