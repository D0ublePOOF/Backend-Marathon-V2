const currentHits = `
  SELECT d.id, d.rev, d.body, t.start, t.stop
    FROM term AS t
    JOIN doc AS d ON d.id = t.doc
    JOIN index_stamp AS stamp ON stamp.doc = d.id
      AND stamp.revision = d.rev AND stamp.retired = d.retired
   WHERE t.word = :word
     AND d.retired = 0
     AND t.start >= 0
     AND t.stop > t.start
   ORDER BY d.id, t.start, t.stop
`;

function matching(db, word) {
  if (!word) return [];
  return db.prepare(currentHits).all({ word });
}

module.exports = { matching };
