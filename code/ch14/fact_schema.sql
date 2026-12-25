-- SQLite Schema: Provenance-Backed Memory Store
CREATE TABLE fact (
    fact_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    category          TEXT NOT NULL,        -- e.g., 'tolerance', 'schema_rule', 'balance_sum'
    key               TEXT NOT NULL,        -- e.g., 'TOL', 'C16_OWNERS', 'ornek_area'
    value_json        TEXT NOT NULL,        -- e.g., '{"val": "0.0001", "type": "Decimal"}'

    -- Strict Provenance Attributes
    source_path       TEXT NOT NULL,        -- 'backend/src/rules/checks.py'
    source_sha256     TEXT NOT NULL,        -- 'a3f8b9...' (Hash of file when extracted)
    byte_offset_start INTEGER NOT NULL,     -- 420
    byte_offset_end   INTEGER NOT NULL,     -- 443
    locator           TEXT NOT NULL,        -- 'line 16: TOL = Decimal("0.0001")'
    taint             TEXT NOT NULL,        -- e.g., 'untrusted_document'
    verified_by       TEXT,                 -- 'verifier' or NULL; written by the broker, whose own record decides

    -- Validity & Lifecycle
    valid             INTEGER DEFAULT 1,    -- 1 = Valid, 0 = Stale / Invalidated
    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_fact_key ON fact(key);
CREATE INDEX idx_fact_source ON fact(source_path, valid);
