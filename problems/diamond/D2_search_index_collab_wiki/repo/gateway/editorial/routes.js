const {readRank} = require('./ranking/input');
const {load} = require('./ranking/profiles');
const {rank} = require('./ranking/service');
const {readProof} = require('./proof/input');
const {compare} = require('./proof/service');

function send(res, packet, fn) {
  if (!packet) return res.status(422).json({error:'packet'});
  const [status, body] = fn(packet);
  return res.status(status).json(body);
}

function attachEditorial(app, db, formats) {
  const policies = load(formats);
  app.get('/editorial/rank', (req,res) => {
    const policy = policies.get(req.query.desk ?? 'desk');
    if (!policy) return res.status(422).json({error:'packet'});
    return send(res, readRank(req.query, policy), packet => rank(db,packet));
  });
  app.get('/editorial/proof/:doc', (req,res) => send(res, readProof(req.params.doc,req.query), packet => compare(db,packet)));
}
module.exports = {attachEditorial};
