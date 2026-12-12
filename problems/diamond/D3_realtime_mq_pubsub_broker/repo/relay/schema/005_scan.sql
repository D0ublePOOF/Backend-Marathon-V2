CREATE INDEX IF NOT EXISTS ix_pending ON queue(subscriber, state, seq);
CREATE INDEX IF NOT EXISTS ix_topic ON envelopes(lane, topic, seq);
