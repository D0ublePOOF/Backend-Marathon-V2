function handset(result) {
  return { badge: result.user, organisation: result.tenant, revision: result.edition,
    choices: result.actions.map(code => ({ code })) };
}
module.exports = { handset };
