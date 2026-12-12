const { actionSet } = require('./action_set');
function web(result) {
  return { user: result.user, tenant: result.tenant, edition: result.edition, actions: actionSet(result.actions) };
}
module.exports = { web };
