PRAGMA foreign_keys = ON;

CREATE TABLE sample (
    id TEXT PRIMARY KEY NOT NULL,
    school TEXT NOT NULL,
    program TEXT NOT NULL
);

CREATE TABLE mark (
    sample_id TEXT NOT NULL REFERENCES sample(id),
    session INTEGER NOT NULL CHECK (session IN (1, 2)),
    subject TEXT NOT NULL CHECK (subject IN ('reading', 'math')),
    score INTEGER CHECK (
        score IS NULL OR (typeof(score) = 'integer' AND score BETWEEN 0 AND 50)
    ),
    PRIMARY KEY (sample_id, session, subject)
);
