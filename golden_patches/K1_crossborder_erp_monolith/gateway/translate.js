const {readFileSync} = require('node:fs');
const path = require('node:path');
const {clearance} = require('./clearance');
const {closeout} = require('./closeout');
const {recovery} = require('./recovery');
const {recount} = require('./recount');
const {handoff} = require('./handoff');
const {translateClaim} = require('./claimWire');
const {identifier} = require('./identifiers');
const catalog = name => JSON.parse(readFileSync(path.join(__dirname, '../catalog', name), 'utf8'));
const versions = new Map(['v1','v2','v3'].map(v => [v, catalog('wire/' + v + '.json')]));
const actions = catalog('commands.json');

function translate(version, action, input) {
  const aliases = versions.get(version);
  if (!aliases || !Object.hasOwn(actions, action)) throw Error('unrecognized operation');
  const payload = clearance(version, action, translateClaim(version, action, input));
  const finished = recovery(version, action, closeout(version, action, payload));
  const counted = recount(version, action, finished);
  const result = {...handoff(version, action, counted)};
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
  return result;
}

module.exports = {translate};
