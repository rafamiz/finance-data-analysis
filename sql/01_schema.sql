-- ===========================================================================
-- Reference schema for the CLEAN tables produced by the cleaning stage.
-- The pipeline writes these tables from pandas, so this file documents the
-- intended structure rather than being executed directly.
-- ===========================================================================

CREATE TABLE customers (
    customer_id   INTEGER PRIMARY KEY,
    first_name    TEXT    NOT NULL,
    age           INTEGER NOT NULL CHECK (age BETWEEN 18 AND 100),
    gender        TEXT    NOT NULL CHECK (gender IN ('M', 'F')),
    city          TEXT    NOT NULL,
    account_type  TEXT    NOT NULL,
    signup_date   TEXT    NOT NULL,          -- ISO-8601 date
    credit_score  INTEGER                    -- nullable; imputed in cleaning
);

CREATE TABLE transactions (
    transaction_id  INTEGER PRIMARY KEY,
    customer_id     INTEGER NOT NULL,
    txn_date        TEXT    NOT NULL,         -- ISO-8601 date
    amount          REAL    NOT NULL CHECK (amount > 0),
    category        TEXT    NOT NULL,
    merchant        TEXT    NOT NULL,
    channel         TEXT    NOT NULL CHECK (channel IN ('online','in_store','mobile','atm')),
    status          TEXT    NOT NULL CHECK (status IN ('completed','pending','failed')),
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
);

CREATE INDEX idx_txn_customer ON transactions (customer_id);
CREATE INDEX idx_txn_date     ON transactions (txn_date);
CREATE INDEX idx_txn_category ON transactions (category);
