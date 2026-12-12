const { edition } = require('./edition');
function mountDirectory(app, rates, clock) {
  for (const [path, legacy] of [['/gateway/rates', false], ['/legacy/rate-book', true]]) {
    app.get(path, (req, res) => {
      const now = clock();
      const rows = rates.directory(req, legacy, now);
      res.set('Cache-Control', 'private, no-store');
      return res.json(req.query.layout === 'edition' ? edition(rows, now, legacy) : { rates: rows });
    });
  }
}
module.exports = { mountDirectory };
