const { actionSet } = require('./action_set');
const { badge } = require('./role_badge');
const { revision } = require('./revision');
function handset(result) {
  const identity = badge(result.user, result.tenant);
  return { badge: identity.user, organisation: identity.tenant, revision: revision(result.edition),
    choices: actionSet(result.actions).map(code => ({ code })) };
}
module.exports = { handset };
