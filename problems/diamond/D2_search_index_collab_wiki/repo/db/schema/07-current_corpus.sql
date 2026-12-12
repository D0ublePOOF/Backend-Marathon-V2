CREATE VIEW IF NOT EXISTS current_corpus AS
  SELECT d.id, d.rev, d.body
  FROM doc d JOIN index_stamp s ON s.doc=d.id AND s.revision=d.rev AND s.retired=d.retired
  WHERE d.retired=0;
