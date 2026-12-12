const { routes } = require('./requests');
const { register } = require('./outcome');
const { history, width } = require('./store');
const { selection } = require('./query');
const { compareRoute } = require('./comparison');

function mountTraffic(app, now, tariffs) {
  const store = history(), stationOf = routes(tariffs);
  app.use((req,res,next) => {
    const station = stationOf(req);
    if (station) {
      const row = store.current(now(),station);
      register(row,res);
      res.once('finish', () => { if (res.statusCode >= 400) row.failures++; });
    }
    next();
  });
  app.get('/gateway/traffic', (req,res) => {
    const options = selection(req.query,false);
    if (!options) return res.status(400).json({error:'INVALID_REPORT'});
    res.json({widthMs:width,station:options.station,rows:store.read(now(),options.station,options.count)});
  });
  compareRoute(app,store,now);
  return (station, units, codes) => register(store.current(now(), station), {
    statusCode: 207,
    locals: { delivery: { units, copies: codes.length, failed: codes.some(code => code >= 500) } },
  });
}
module.exports = { mountTraffic };
