CREATE TABLE IF NOT EXISTS conversations (
    cid VARCHAR(36), 
    aid VARCHAR(36),
    UNIQUE(cid, aid)
);

CREATE TABLE IF NOT EXISTS messages (
    cid VARCHAR(36), 
    -- position is 0 or positive in messages from/to user
    -- position is negative in all internal messages
    position INTEGER,
    sender VARCHAR(64), 
    receiver VARCHAR(64),
    timestamp DATETIME,
    message TEXT,
    feedback DEFAULT NULL,
    feedback_tag DEFAULT NULL,
    feedback_detail DEFAULT NULL
);

CREATE INDEX idx_messages_cid ON messages(cid);
CREATE INDEX idx_messages_position ON messages(position);
CREATE INDEX idx_messages_timestamp ON messages(timestamp);

CREATE TABLE IF NOT EXISTS summaries (
    cid VARCHAR(36),
    timestamp DATETIME,
    message TEXT
);

CREATE INDEX idx_summaries_cid ON summaries(cid);
