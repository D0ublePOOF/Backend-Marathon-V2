const { coverage } = require('../db/index_stamp');
const { planPacket } = require('./recovery_packet');
const { plan } = require('./recovery_plan');
const { finish } = require('./recovery_finish');

function registerIndexRoutes(app, db, binary, formats) {
  app.post('/index/plan/:desk', (req, res) => {
    const profile = formats.get(req.params.desk);
    if (!profile) return res.status(404).json({ error: 'desk' });
    const packet = planPacket(profile, req.body ?? {});
    if (!packet) return res.status(422).json({ error: 'packet' });
    const [status, result] = plan(db, packet);
    return res.status(status).json(result);
  });
  app.post('/index/finish/:ticket', (req, res) => {
    const [status, result] = finish(db, binary, req.params.ticket);
    return res.status(status).json(result);
  });
  app.get('/index/state/:doc', (req, res) => {
    const result = coverage(db, req.params.doc);
    if (!result) return res.status(404).json({ error: 'doc' });
    return res.json({ ...result, retired: Boolean(result.retired) });
  });
}

module.exports = { registerIndexRoutes };
