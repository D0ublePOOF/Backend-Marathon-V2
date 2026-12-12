const {InputError} = require('../validation');

const signal = Object.freeze({R:'red', Y:'amber', G:'green'});

function convert(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) throw new InputError();
  const indicator = data.flag;
  if (typeof indicator !== 'string' || !Object.hasOwn(signal, indicator)) throw new InputError();
  if (typeof data.notBefore !== 'string' || !/^\d{1,13}$/.test(data.notBefore)) throw new InputError();
  const release = Number(data.notBefore);
  return { lane:data.channel, key:data.ticket, topic:data.subject, body:data.document,
    color:signal[indicator], release };
}

module.exports = {convert};
