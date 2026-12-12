const aliases = require('../imports/handoff-aliases.json');

function translate(version, source) {
  const sheet = aliases[version];
  if (!sheet) throw new TypeError('handoff version');
  const data = {};
  for (const [key,alias] of Object.entries(sheet)) data[key] = source[alias] ?? source[key];
  if (data.items) {
    data.items = data.items.map(item => ({period:item.period ?? item.month,seal:item.seal ?? item.certificate}));
  }
  return data;
}
module.exports = {translate};
