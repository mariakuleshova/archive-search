CREATE TABLE IF NOT EXISTS archives (
    archive_id TEXT PRIMARY KEY,
    root_hash BYTEA NOT NULL,
    files JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT archive_id_not_empty
        CHECK (length(archive_id) > 0),

    CONSTRAINT root_hash_valid_length
        CHECK (octet_length(root_hash) = 32),

    CONSTRAINT files_is_array
        CHECK (jsonb_typeof(files) = 'array')
);

CREATE INDEX IF NOT EXISTS idx_archives_root_hash
    ON archives USING BTREE (root_hash);