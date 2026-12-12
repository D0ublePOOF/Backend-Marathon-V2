const { actionSet } = require('./action_set');
const { badge } = require('./role_badge');
const { revision } = require('./revision');

function decisionStamp(directory) {
  return { ...badge(directory.user, directory.tenant), edition: revision(directory.edition),
    roster: revision(directory.roster), available: actionSet(directory.actions).length };
}
module.exports = { decisionStamp };
