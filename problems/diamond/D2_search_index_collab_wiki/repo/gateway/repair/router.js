const { readPlan } = require('./intake');
const { takePacket, finishPacket, pagePacket } = require('./requests');
const { plan } = require('./plan');
const { take } = require('./take');
const { rebuild } = require('./rebuild');
const { status } = require('./status');

function send(res, result) {
  if (!result) return res.status(422).json({ error: 'packet' });
  return res.status(result[0]).json(result[1]);
}

function attachRepair(app, db, binary, formats) {
  app.post('/repair/plan/:desk', (req, res) => {
    const profile = formats.get(req.params.desk);
    if (!profile) return send(res, [404, { error: 'desk' }]);
    const packet = readPlan(profile, req.body);
    return send(res, packet && plan(db, packet));
  });
  app.get('/repair/:ticket', (req, res) => {
    const packet = pagePacket(req.params.ticket, req.query);
    return send(res, packet && status(db, packet));
  });
  app.post('/repair/:ticket/take', (req, res) => {
    const packet = takePacket(req.params.ticket, req.body);
    return send(res, packet && take(db, packet));
  });
  app.post('/repair/:ticket/rebuild', (req, res) => {
    const packet = finishPacket(req.params.ticket, req.body);
    return send(res, packet && rebuild(db, binary, packet));
  });
}

module.exports = { attachRepair };
