function decision(actor, snapshot, result) {
  return { tenant: actor.tenant, user: actor.user, edition: snapshot.edition, actions: result.actions };
}
module.exports = { decision };

