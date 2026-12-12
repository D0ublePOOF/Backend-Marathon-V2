const phases = import('../vendor/luxon/luxon.js');

async function input(operation, version, data) {
  const { DateTime } = await phases;
  const body = {...data};
  if (version === 'v1') {
    body.tenant = data.account;
    body.schedule = data.book;
  }
  if (operation === 'save') {
    const start = DateTime.fromISO(body.start+'-01', {zone:'utc'});
    body.due = Array.from({length:body.count}, (_, index) => {
      const month = start.plus({months:index});
      return month.set({day:body.day,hour:body.hour}).toSeconds();
    });
  }
  return body;
}

function mountCalendar(app, channel) {
  app.post('/calendar/:version/:operation', async (req,res,next) => {
    try {
      const {operation,version} = req.params;
      if (!['show','save'].includes(operation)) return res.status(404).json({error:'operation'});
      const body = await input(operation, version, req.body);
      const [status,reply] = await channel.call('calendar_'+operation,body);
      res.status(status).json(reply);
    } catch (error) { next(error); }
  });
}
module.exports = { mountCalendar };
