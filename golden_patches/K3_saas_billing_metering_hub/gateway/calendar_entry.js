const phases = import('../vendor/luxon/luxon.js');
const fields = require('../imports/calendar-aliases.json');

function translate(version, data) {
  if (!Object.hasOwn(fields,version) || !data || typeof data !== 'object' || Array.isArray(data)) {
    throw new TypeError('calendar sheet');
  }
  const body = {};
  for (const [key,alias] of Object.entries(fields[version])) {
    if (Object.hasOwn(data,alias) && Object.hasOwn(data,key) && data[alias] !== data[key]) {
      throw new TypeError('conflicting field');
    }
    if (Object.hasOwn(data,alias)) body[key] = data[alias];
    else if (Object.hasOwn(data,key)) body[key] = data[key];
  }
  for (const key of ['tenant','schedule']) {
    if (typeof body[key] !== 'string' || !body[key].length || Buffer.byteLength(body[key],'utf8') > 512) {
      throw new TypeError('calendar identity');
    }
  }
  return body;
}

function integer(value, min, max) {
  if (!Number.isSafeInteger(value) || value < min || value > max) throw new TypeError('calendar number');
  return value;
}

function revision(value) {
  if (typeof value !== 'string' || !/^(0|[1-9][0-9]{0,18})$/.test(value) || BigInt(value)>9223372036854775807n) {
    throw new TypeError('calendar revision');
  }
  return value;
}

async function expand(body) {
  const {DateTime, FixedOffsetZone} = await phases;
  const count = integer(body.count,1,72);
  const offset = integer(body.offset,-720,840);
  const day = integer(body.day,1,31);
  const hour = integer(body.hour,0,23);
  if (typeof body.start !== 'string' || !/^[0-9]{4}-(0[1-9]|1[0-2])$/.test(body.start)) throw new TypeError('calendar month');
  const zone = FixedOffsetZone.instance(offset);
  const first = DateTime.fromISO(body.start+'-01',{zone});
  if (!first.isValid || first.year < 1970 || first.plus({months:count-1}).year > 9999) throw new TypeError('calendar range');
  body.due = Array.from({length:count}, (_, index) => {
    const month = first.plus({months:index});
    return integer(month.set({day:Math.min(day,month.daysInMonth),hour}).toSeconds(),0,253402300799);
  });
  body.expect = revision(body.expect);
  return body;
}

function mountCalendar(app, channel) {
  app.post('/calendar/:version/:operation', async (req,res,next) => {
    try {
      const {operation,version} = req.params;
      if (!['show','save'].includes(operation)) return res.status(404).json({error:'operation'});
      const body = translate(version, req.body);
      if (operation === 'save') await expand(body);
      else if (body.target !== undefined) body.target = revision(body.target);
      const [status,reply] = await channel.call('calendar_'+operation,body);
      res.status(status).json(reply);
    } catch (error) { next(error); }
  });
}
module.exports = { mountCalendar };
