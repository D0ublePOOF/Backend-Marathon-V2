const { domainCatalog } = require('../store/domain_catalog');
const { current } = require('../store/snapshot');
const { evaluate } = require('../bridge/rules');
const { selectedMember } = require('../store/member');
async function desk(config, cache, actor) {
  const issue = await current(config.directory);
  const snapshot = { ...issue, catalog: domainCatalog(issue, actor.tenant) };
  const member = selectedMember(snapshot, actor);
  if (!member) return null;
  const result = await evaluate(config, { member, catalog: snapshot.catalog });
  const live = result.actions;
  return { tenant: actor.tenant, user: actor.user, edition: snapshot.edition, roster: snapshot.roster,
    actions: cache.visible(actor, snapshot, live), live };
}
module.exports = { desk };
