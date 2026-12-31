CREATE TABLE subjects (
    subject_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    condition  TEXT NOT NULL,
    age        INTEGER NOT NULL,
    sex        TEXT NOT NULL CHECK (sex IN ('M', 'F')),
    treatment  TEXT NOT NULL,
    response   TEXT CHECK (response IN ('yes', 'no'))  -- NULL for untreated subjects
);

CREATE TABLE samples (
    sample_id                 TEXT PRIMARY KEY,
    subject_id                TEXT NOT NULL REFERENCES subjects (subject_id),
    sample_type               TEXT NOT NULL,
    time_from_treatment_start INTEGER NOT NULL,
    UNIQUE (subject_id, sample_type, time_from_treatment_start)
);

CREATE TABLE cell_counts (
    sample_id  TEXT NOT NULL REFERENCES samples (sample_id),
    population TEXT NOT NULL,
    count      INTEGER NOT NULL CHECK (count >= 0),
    PRIMARY KEY (sample_id, population)
) WITHOUT ROWID;

CREATE INDEX idx_subjects_condition_treatment ON subjects (condition, treatment);

CREATE VIEW cell_frequencies AS
SELECT
    sample_id AS sample,
    SUM(count) OVER (PARTITION BY sample_id) AS total_count,
    population,
    count,
    100.0 * count / SUM(count) OVER (PARTITION BY sample_id) AS percentage
FROM cell_counts;
