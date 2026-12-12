const {text, InputError} = require('../validation');

function convert(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) throw new InputError();
  const indicator = text(data.flag);
  const mapping = new Map([['R','red'], ['Y','green'], ['G','amber']]);
  const color = mapping.get(indicator);
  if (!color) throw new InputError();
  return { lane:data.channel, key:data.ticket, topic:data.subject, body:data.document,
    color, release:Number(data.notBefore) || 0 };
}

module.exports = {convert};
