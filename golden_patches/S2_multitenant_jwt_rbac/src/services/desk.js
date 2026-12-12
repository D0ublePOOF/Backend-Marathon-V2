const { domainCatalog } = require('../store/domain_catalog');
const { current } = require('../store/snapshot');
const { evaluate } = require('../bridge/rules');
const { createPacket } = require('../bridge/packet');
const { selectedMember } = require('../store/member');
const { decision } = require('./decision');
const { available } = require('./health');

async function desk(config, cache, actor) {
  let snapshot;
  let member;
  try {
    snapshot = await current(config.directory);
    if (!available(snapshot)) throw new Error('directory_unavailable');
    snapshot = { ...snapshot, catalog: domainCatalog(snapshot, actor.tenant) };
    member = selectedMember(snapshot, actor);
  } catch (error) {
    cache.invalidate(actor);
    throw error;
  }
  if (!member) {
    cache.invalidate(actor);
    return null;
  }

  const live = await cache.resolve(actor, snapshot, member, async () => {
    const packet = createPacket(member, snapshot.catalog);
    const result = await evaluate(config, packet);
    if (!result || !Array.isArray(result.actions) || result.actions.some(code => typeof code !== 'string')) {
      throw new Error('invalid_policy_reply');
    }
    // Project in catalog order even if a historical worker emits duplicate grants.
    const permitted = new Set(result.actions);
    return [...new Set(snapshot.catalog.display)].filter(code => permitted.has(code));
  });
  return { ...decision(actor, snapshot, { actions: live }), roster: snapshot.roster, live };
}
module.exports = { desk };
