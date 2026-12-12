const {readFileSync} = require('node:fs');
const path = require('node:path');
const dir = path.join(__dirname, '../../../formats/ranking');

function load(formats) {
  const policies = new Map();
  for (const name of formats.keys()) {
    const profile = JSON.parse(readFileSync(path.join(dir, `${name}.json`), 'utf8'));
    const {inflection, stopWords, maxRows, excerpt, layout} = profile;
    if (!['stem', 'surface'].includes(inflection) || !['keep', 'discard'].includes(stopWords) ||
        !Number.isInteger(maxRows) || maxRows < 1 || maxRows > 25 ||
        !Number.isInteger(excerpt) || excerpt < 1 || excerpt > 240 || !['line', 'flow'].includes(layout)) {
      throw Error(`Invalid editorial policy for ${name}`);
    }
    policies.set(name, Object.freeze(profile));
  }
  return policies;
}
module.exports = {load};
