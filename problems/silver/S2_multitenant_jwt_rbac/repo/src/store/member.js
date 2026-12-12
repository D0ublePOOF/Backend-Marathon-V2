function selectedMember(snapshot, actor) {
  return Object.hasOwn(snapshot.tenants, actor.tenant)
    ? snapshot.tenants[actor.tenant].members.find(m => m.user === actor.user)
    : null;
}
module.exports = { selectedMember };
