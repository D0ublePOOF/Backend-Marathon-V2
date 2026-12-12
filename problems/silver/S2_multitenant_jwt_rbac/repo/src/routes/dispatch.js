const { handset } = require('../presentation/handset');
const { web } = require('../presentation/web');
const { actionReply } = require('../presentation/action_reply');
const { decisionStamp } = require('../presentation/snapshot_stamp');

function endpoints(routes, load) {
  routes.get('/desk/v2', load, (req, res) => res.json(web(req.directory)));
  routes.get('/handset/v1', load, (req, res) => res.json(handset(req.directory)));
  routes.get('/desk/action/:code', load, (req, res) => {
    const reply = actionReply(req.directory, req.params.code);
    res.status(reply.status).json(reply.body);
  });
  routes.get('/desk/snapshot', load, (req, res) => res.json(decisionStamp(req.directory)));
}
module.exports = { endpoints };
