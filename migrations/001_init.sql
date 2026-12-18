-- -- Stores every accepted feed event. This table is append-only.
-- CREATE TABLE IF NOT EXISTS events (
--     id BIGSERIAL PRIMARY KEY,
--     company TEXT NOT NULL,
--     event_id TEXT NOT NULL,
--     document_id TEXT NOT NULL,
--     revision INTEGER NOT NULL CHECK (revision > 0),
--     payload JSONB NOT NULL,
--     outcome TEXT NOT NULL CHECK (outcome IN ('applied', 'stale', 'duplicate_revision')),
--     received_at TIMESTAMPTZ NOT NULL DEFAULT now(),
--     UNIQUE (company, event_id)
-- );

-- CREATE INDEX IF NOT EXISTS events_doc_rev_idx
--     ON events (company, document_id, revision);

-- -- Holds the latest known state for each document in each company.
-- -- A withdrawn row is retained as a marker so older revisions cannot restore it.
-- CREATE TABLE IF NOT EXISTS documents (
--     company TEXT NOT NULL,
--     document_id TEXT NOT NULL,
--     revision INTEGER NOT NULL CHECK (revision > 0),
--     withdrawn BOOLEAN NOT NULL DEFAULT FALSE,
--     supplier TEXT,
--     visibility TEXT CHECK (visibility IN ('operations', 'finance')),
--     excerpt TEXT,
--     PRIMARY KEY (company, document_id)
-- );


CREATE TABLE events (
    id BIGSERIAL PRIMARY KEY,
    company TEXT NOT NULL,
    event_id TEXT NOT NULL,
    document_id TEXT NOT NULL,
    revision INT NOT NULL CHECK (revision > 0),
    payload JSONB NOT NULL,
    outcome TEXT NOT NULL CHECK (
        outcome IN ('applied', 'stale', 'duplicate_revision')
    ),
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (company, event_id)
);

CREATE INDEX events_doc_rev_idx
ON events (company, document_id, revision);


CREATE TABLE documents (
    company TEXT NOT NULL,
    document_id TEXT NOT NULL,
    revision INT NOT NULL,
    withdrawn BOOLEAN NOT NULL DEFAULT FALSE,
    supplier TEXT,
    visibility TEXT CHECK (
        visibility IN ('operations', 'finance')
    ),
    excerpt TEXT,

    PRIMARY KEY (company, document_id)
);

CREATE TABLE api_keys (
    id BIGSERIAL PRIMARY KEY,
    key_hash TEXT NOT NULL UNIQUE,
    company TEXT NOT NULL,
    role TEXT NOT NULL CHECK (
        role IN ('feed', 'ops', 'finance')
    ),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);