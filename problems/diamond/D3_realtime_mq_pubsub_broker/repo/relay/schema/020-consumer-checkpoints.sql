CREATE TABLE IF NOT EXISTS consumer_mark (
  lane TEXT NOT NULL, subscriber TEXT NOT NULL, mark TEXT NOT NULL, ordinal INTEGER NOT NULL, at INTEGER NOT NULL,
  summary TEXT NOT NULL, PRIMARY KEY(lane,subscriber,mark), UNIQUE(lane,subscriber,ordinal)
);

CREATE TABLE IF NOT EXISTS consumer_mark_item (
  lane TEXT NOT NULL, subscriber TEXT NOT NULL, mark TEXT NOT NULL, seq INTEGER NOT NULL,
  state TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY(lane,subscriber,mark,seq),
  FOREIGN KEY(lane,subscriber,mark) REFERENCES consumer_mark(lane,subscriber,mark)
);
CREATE INDEX IF NOT EXISTS consumer_mark_state ON consumer_mark_item(lane,subscriber,mark,state,seq);
