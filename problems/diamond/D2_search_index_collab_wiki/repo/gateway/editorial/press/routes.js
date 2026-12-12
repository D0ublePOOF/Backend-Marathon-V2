const { registerPilot,readPilotEdition,registerCorrections } = require('./pilot');
function attachPress(app, db) {
  registerPilot(app, db);
  app.post('/press/editions/:issue/concordance',(req,res) => {
    const [status,reply] = require('./concordance').currentProof(db,req.params.issue,req.body);
    res.status(status).json(reply);
  });
  registerCorrections(app,db);
  require('./impressions').attachImpressions(app,db,readPilotEdition);
}
module.exports = {attachPress};
