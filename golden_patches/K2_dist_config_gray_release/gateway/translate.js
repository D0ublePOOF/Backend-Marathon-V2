const {readFileSync} = require('node:fs');
const path = require('node:path');
const {identifier} = require('./identifiers');
const {readRoster} = require('./roster');
const catalog = name => JSON.parse(readFileSync(path.join(__dirname, '../catalog', name), 'utf8'));
const versions = new Map(['v1','v2','v3'].map(v => [v, catalog('wire/' + v + '.json')]));
const actions = catalog('commands.json');

function translate(version, action, input) {
  const aliases = versions.get(version);
  if (!aliases || !Object.hasOwn(actions, action)) throw Error('unrecognized operation');
  const result = {...input};
  for (const [old, current] of Object.entries(aliases)) {
    if (result[current] === undefined && result[old] !== undefined) result[current] = result[old];
    if (old !== current) delete result[old];
  }
  for (const field of actions[action].identifiers) {
    if (result[field] != null) result[field] = identifier(result[field], version);
  }
  for (const field of actions[action].required) {
    if (result[field] === undefined || result[field] === null) throw Error('missing ' + field);
  }
  if (action === 'sampleStage') result.roster = readRoster(result.roster, version);
  if (action.startsWith('schedule')) {
    for (const field of ['now', 'due', 'duration']) {
      const value = result[field];
      if (value === undefined) continue;
      if (typeof value === 'number' && Number.isSafeInteger(value) && value >= 0) {
        result[field] = String(value);
      }
    }
    if (typeof result.reason === 'string' && !result.reason.isWellFormed()) throw Error('invalid return note');
  }
  return result;
}

module.exports = {translate};
