const { selection } = require('./query');
const { period, differences } = require('./period');

function compareRoute(app, history, now) {
  app.get('/gateway/traffic/delta', (req,res) => {
    const options = selection(req.query,true);
    if (!options) return res.status(400).json({error:'INVALID_REPORT'});
    const { station, count } = options;
    const buckets = history.read(now(),station,2*count);
    const previous = period(buckets.slice(0,count));
    const current = period(buckets.slice(count));
    return res.json({ station, span:count, previous, current, delta:differences(previous,current) });
  });
}
module.exports = { compareRoute };
