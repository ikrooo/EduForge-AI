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

-- Analyse d'un support : faite une fois, reprise par chaque generation.
CREATE TABLE IF NOT EXISTS analyses (
    document_id TEXT PRIMARY KEY
        REFERENCES documents(document_id) ON DELETE CASCADE,
    payload_json TEXT NOT NULL,
    chunks_json TEXT NOT NULL,
    created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS objectives (
    document_id TEXT NOT NULL
        REFERENCES analyses(document_id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    objective TEXT NOT NULL,
    concept TEXT NOT NULL,
    bloom_level TEXT NOT NULL,
    source_id TEXT NOT NULL,
    PRIMARY KEY (document_id, position)
);

-- Taches longues, traitees une a la fois.
CREATE TABLE IF NOT EXISTS jobs (
    job_id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (
        kind IN ('analyse', 'generation', 'reformulation')
    ),
    user_id TEXT NOT NULL REFERENCES users(user_id),
    params_json TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN (
        'queued', 'running', 'succeeded', 'failed', 'cancelled',
        'interrupted'
    )),
    cancel_requested INTEGER NOT NULL DEFAULT 0
        CHECK (cancel_requested IN (0, 1)),
    result_json TEXT,
    error_code TEXT,
    error_message TEXT,
    created_at REAL NOT NULL,
    started_at REAL,
    finished_at REAL,
    runner_id TEXT
);

CREATE INDEX IF NOT EXISTS jobs_par_statut ON jobs (status, created_at);
CREATE INDEX IF NOT EXISTS jobs_par_utilisateur ON jobs (user_id, created_at);

CREATE TABLE IF NOT EXISTS job_events (
    job_id TEXT NOT NULL REFERENCES jobs(job_id) ON DELETE CASCADE,
    seq INTEGER NOT NULL,
    at REAL NOT NULL,
    step TEXT NOT NULL,
    message TEXT NOT NULL,
    PRIMARY KEY (job_id, seq)
);

CREATE TABLE IF NOT EXISTS critic_reviews (
    review_id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_id TEXT NOT NULL
        REFERENCES contents(content_id) ON DELETE CASCADE,
    job_id TEXT REFERENCES jobs(job_id),
    decision TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at REAL NOT NULL
);

-- Passation : reponses anonymes d'un groupe d'etudiants (etape 15).
CREATE TABLE IF NOT EXISTS sessions_passation (
    session_id TEXT PRIMARY KEY,
    titre TEXT NOT NULL,
    cree_par TEXT REFERENCES users(user_id),
    cree_le REAL NOT NULL,
    synthetique INTEGER NOT NULL CHECK (synthetique IN (0, 1)),
    import_json TEXT NOT NULL
);

-- participant : empreinte salee ; le sel n'est pas conserve.
CREATE TABLE IF NOT EXISTS reponses (
    session_id TEXT NOT NULL
        REFERENCES sessions_passation(session_id) ON DELETE CASCADE,
    participant TEXT NOT NULL,
    item TEXT NOT NULL,
    correct INTEGER CHECK (correct IN (0, 1)),
    PRIMARY KEY (session_id, participant, item)
);
