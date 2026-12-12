function web(result) {
  return { user: result.user, tenant: result.tenant, edition: result.edition, actions: result.actions };
}
module.exports = { web };
