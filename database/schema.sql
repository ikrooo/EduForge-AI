PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS documents (
    document_id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    format TEXT NOT NULL CHECK (format IN ('pdf', 'pptx')),
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS contents (
    content_id TEXT PRIMARY KEY,
    document_id TEXT,
    content_type TEXT NOT NULL CHECK (
        content_type IN (
            'qcm', 'theorique', 'pratique', 'fiche_revision'
        )
    ),
    concept TEXT NOT NULL,
    bloom_level TEXT NOT NULL,
    difficulty TEXT CHECK (
        difficulty IN ('Facile', 'Intermédiaire', 'Difficile')
        OR difficulty IS NULL
    ),
    source_id TEXT,
    payload_json TEXT NOT NULL,
    fingerprint TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'pending_review'
        CHECK (
            status IN (
                'pending_review',
                'approved',
                'rejected',
                'needs_revision'
            )
        ),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (document_id)
        REFERENCES documents(document_id)
        ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS variants (
    variant_id TEXT PRIMARY KEY,
    original_id TEXT,
    template_id TEXT,
    variant_type TEXT NOT NULL CHECK (
        variant_type IN (
            'option_shuffle', 'numeric', 'semantic'
        )
    ),
    payload_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending_review'
        CHECK (
            status IN (
                'pending_review',
                'approved',
                'rejected',
                'needs_revision'
            )
        ),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (original_id)
        REFERENCES contents(content_id)
        ON DELETE RESTRICT,
    CHECK (
        (
            variant_type = 'numeric'
            AND template_id IS NOT NULL
            AND original_id IS NULL
        )
        OR
        (
            variant_type IN ('option_shuffle', 'semantic')
            AND original_id IS NOT NULL
            AND template_id IS NULL
        )
    )
);

CREATE TABLE IF NOT EXISTS verification_reports (
    report_id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_id TEXT NOT NULL,
    method TEXT NOT NULL,
    status TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (content_id)
        REFERENCES contents(content_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS difficulty_reports (
    report_id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_id TEXT NOT NULL,
    score REAL NOT NULL CHECK (score BETWEEN 0 AND 100),
    estimated_difficulty TEXT NOT NULL CHECK (
        estimated_difficulty IN (
            'Facile', 'Intermédiaire', 'Difficile'
        )
    ),
    aligned INTEGER NOT NULL CHECK (aligned IN (0, 1)),
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (content_id)
        REFERENCES contents(content_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS review_history (
    review_id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_id TEXT,
    variant_id TEXT,
    previous_status TEXT NOT NULL,
    new_status TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    comment TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (content_id)
        REFERENCES contents(content_id)
        ON DELETE RESTRICT,
    FOREIGN KEY (variant_id)
        REFERENCES variants(variant_id)
        ON DELETE RESTRICT,
    CHECK (
        (content_id IS NOT NULL AND variant_id IS NULL)
        OR
        (content_id IS NULL AND variant_id IS NOT NULL)
    )
);

CREATE INDEX IF NOT EXISTS idx_contents_type
ON contents(content_type);

CREATE INDEX IF NOT EXISTS idx_contents_status
ON contents(status);

CREATE INDEX IF NOT EXISTS idx_contents_concept
ON contents(concept);

CREATE INDEX IF NOT EXISTS idx_contents_difficulty
ON contents(difficulty);

CREATE INDEX IF NOT EXISTS idx_variants_original
ON variants(original_id);

CREATE INDEX IF NOT EXISTS idx_verification_content
ON verification_reports(content_id);

CREATE INDEX IF NOT EXISTS idx_difficulty_content
ON difficulty_reports(content_id);

CREATE INDEX IF NOT EXISTS idx_review_content
ON review_history(content_id);

CREATE INDEX IF NOT EXISTS idx_review_variant
ON review_history(variant_id);
