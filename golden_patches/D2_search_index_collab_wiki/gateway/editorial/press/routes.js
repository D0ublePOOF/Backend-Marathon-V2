const { write } = require('../../../db/commit');
const { Refusal } = require('../contract');
const packets = require('./packets');
const { readEdition,register } = require('./archive');
const { deposit } = require('./compose');
const { sourceMap,where } = require('./ranges');
const { correct,readCorrection } = require('./corrections');

function attachPress(app,db,binary) {
  function route(method,path,action,changes = false) {
    app[method]('/press'+path,(req,res,next) => {
      try {
        const reply = changes ? write(db,() => action(req)) : action(req);
        res.status(reply[0]).json(reply[1]);
      } catch (error) {
        if (error instanceof Refusal) return res.status(error.status).json({error:error.message});
        next(error);
      }
    });
  }
  require('./impressions').attachImpressions(app,db,readEdition);
  route('post','/editions/:issue/concordance',r => [200,
    require('./concordance').indexProof(binary,readEdition(db,r.params.issue),r.body)]);
  route('post','/tapes',r => register(db,packets.tape(r.body)),true);
  route('post','/editions',r => deposit(db,packets.edition(r.body)),true);
  route('get','/editions/:issue',r => [200,readEdition(db,r.params.issue).receipt]);
  route('post','/editions/:issue/map',r => [200,sourceMap(readEdition(db,r.params.issue),r.body)]);
  route('post','/editions/:issue/where',r => [200,where(readEdition(db,r.params.issue),r.body)]);
  route('post','/editions/:issue/corrections',r => correct(db,r.params.issue,r.body),true);
  route('get','/editions/:issue/corrections/:ticket',r => [
    200,readCorrection(db,r.params.issue,r.params.ticket)
  ]);
}
module.exports = {attachPress};
