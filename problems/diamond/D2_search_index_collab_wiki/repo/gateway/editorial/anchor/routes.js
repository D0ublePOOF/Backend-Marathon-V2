const { map } = require('./service');

function attachAnchors(app, db) {
  app.post('/editorial/anchor/:doc', (req, res) => {
    db.exec('BEGIN');
    try {
      const [status, body] = map(db, req.params.doc, req.body ?? {});
      return res.status(status).json(body);
    } finally {
      db.exec('ROLLBACK');
    }
  });
}
module.exports = { attachAnchors };
